"""Bank import API endpoints"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import TaskType
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services.bank_parser import bank_parser
from app.services.queue_publisher import queue_publisher
from app.services.task_service import task_service

router = APIRouter(prefix="/bank", tags=["bank"])


@router.post("/import")
async def import_bank_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Import bank CSV file"""
    # Read CSV content
    csv_content = (await file.read()).decode("utf-8")

    # Detect bank
    bank_name = bank_parser.detect_bank(csv_content)

    # Create task
    task = await task_service.create_task(
        db=db,
        temple_id=current_user.temple_id,
        task_type=TaskType.BANK_IMPORT.value,
        initial_data={"bank_name": bank_name, "file_name": file.filename},
    )

    # Queue bank import processing
    await queue_publisher.publish_task(
        task_type="bank_import",
        task_data={
            "task_id": task.id,
            "temple_id": current_user.temple_id,
            "csv_data": csv_content,
        },
    )

    return {"task_id": task.id, "status": "queued", "bank_detected": bank_name}
