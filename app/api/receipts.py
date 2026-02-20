"""Receipt API endpoints"""
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.receipt import Receipt, ReceiptStatus
from app.models.task import TaskType
from app.models.user import User
from app.schemas.receipt import ReceiptResponse, ReceiptValidation
from app.services.auth_service import get_current_user
from app.services.queue_publisher import queue_publisher
from app.services.storage_service import storage_service
from app.services.task_service import task_service
from app.utils.image_processor import preprocess_image, resize_image_if_needed, validate_image

router = APIRouter(prefix="/receipts", tags=["receipts"])


@router.post("/upload", response_model=ReceiptResponse, status_code=status.HTTP_201_CREATED)
async def upload_receipt(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a single receipt image"""
    # Validate file
    file_content = await file.read()
    if not validate_image(file_content):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file",
        )

    # Preprocess image
    file_content = preprocess_image(file_content)
    file_content = resize_image_if_needed(file_content)

    # Generate unique filename
    file_extension = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"{current_user.temple_id}/{uuid.uuid4()}.{file_extension}"

    # Upload to storage
    image_url = await storage_service.upload_file(file_content, filename, file.content_type)

    # Create receipt record
    receipt = Receipt(
        temple_id=current_user.temple_id,
        image_url=image_url,
        status=ReceiptStatus.UPLOADED.value,
    )
    db.add(receipt)
    await db.commit()
    await db.refresh(receipt)

    # Create task and queue OCR processing
    task = await task_service.create_task(
        db=db,
        temple_id=current_user.temple_id,
        task_type=TaskType.OCR.value,
        initial_data={"receipt_id": receipt.id, "image_url": image_url},
    )

    # Publish to queue
    await queue_publisher.publish_task(
        task_type="ocr",
        task_data={
            "task_id": task.id,
            "receipt_id": receipt.id,
            "image_url": image_url,
        },
    )

    return receipt


@router.post("/upload/bulk", response_model=List[ReceiptResponse], status_code=status.HTTP_201_CREATED)
async def upload_bulk_receipts(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload multiple receipt images"""
    receipts = []
    receipt_ids = []

    for file in files:
        file_content = await file.read()
        if not validate_image(file_content):
            continue

        file_content = preprocess_image(file_content)
        file_content = resize_image_if_needed(file_content)

        file_extension = file.filename.split(".")[-1] if "." in file.filename else "jpg"
        filename = f"{current_user.temple_id}/{uuid.uuid4()}.{file_extension}"

        image_url = await storage_service.upload_file(file_content, filename, file.content_type)

        receipt = Receipt(
            temple_id=current_user.temple_id,
            image_url=image_url,
            status=ReceiptStatus.UPLOADED.value,
        )
        db.add(receipt)
        receipts.append(receipt)
        receipt_ids.append(receipt.id)

    await db.commit()

    # Create bulk task
    task = await task_service.create_task(
        db=db,
        temple_id=current_user.temple_id,
        task_type=TaskType.BULK_PROCESSING.value,
        initial_data={"receipt_ids": receipt_ids},
    )

    # Queue bulk processing
    for receipt in receipts:
        await db.refresh(receipt)
        await queue_publisher.publish_task(
            task_type="ocr",
            task_data={
                "task_id": task.id,
                "receipt_id": receipt.id,
                "image_url": receipt.image_url,
            },
        )

    return receipts


@router.get("/{receipt_id}", response_model=ReceiptResponse)
async def get_receipt(
    receipt_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get receipt details"""
    result = await db.execute(
        select(Receipt).where(
            Receipt.id == receipt_id,
            Receipt.temple_id == current_user.temple_id,
        )
    )
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")
    return receipt


@router.put("/{receipt_id}/validate", response_model=ReceiptResponse)
async def validate_receipt(
    receipt_id: int,
    validation_data: ReceiptValidation,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Validate/correct OCR extracted data"""
    result = await db.execute(
        select(Receipt).where(
            Receipt.id == receipt_id,
            Receipt.temple_id == current_user.temple_id,
        )
    )
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")

    # Create or update donation record
    from app.models.donation import Donation
    from app.models.donor import Donor
    from app.services.categorization import categorization_engine

    # Find or create donor
    donor_result = await db.execute(
        select(Donor).where(
            Donor.temple_id == current_user.temple_id,
            Donor.name.ilike(f"%{validation_data.donor_name}%"),
        )
    )
    donor = donor_result.scalar_one_or_none()
    if not donor:
        donor = Donor(
            temple_id=current_user.temple_id,
            name=validation_data.donor_name,
            pan=validation_data.pan,
            aadhaar=validation_data.aadhaar,
            address=validation_data.address,
        )
        db.add(donor)
        await db.commit()
        await db.refresh(donor)

    # Create donation
    donation = Donation(
        temple_id=current_user.temple_id,
        receipt_no=validation_data.receipt_no,
        date=validation_data.date,
        donor_id=donor.id,
        amount=validation_data.amount,
        purpose=validation_data.purpose,
        pan=validation_data.pan,
        aadhaar=validation_data.aadhaar,
        address=validation_data.address,
        created_by=current_user.id,
    )

    # Auto-categorize
    donation.category = await categorization_engine.categorize_donation(
        db, donation, current_user.temple_id
    )

    db.add(donation)
    await db.commit()
    await db.refresh(donation)

    # Link receipt to donation
    receipt.donation_id = donation.id
    receipt.status = ReceiptStatus.VALIDATED.value
    await db.commit()
    await db.refresh(receipt)

    return receipt


@router.get("", response_model=List[ReceiptResponse])
async def list_receipts(
    status_filter: str = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List receipts with filters"""
    query = select(Receipt).where(Receipt.temple_id == current_user.temple_id)

    if status_filter:
        query = query.where(Receipt.status == status_filter)

    query = query.order_by(Receipt.created_at.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    return list(result.scalars().all())
