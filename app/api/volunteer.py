"""Volunteer portal API endpoints"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.donation import Donation
from app.models.user import User, UserRole
from app.schemas.donation import DonationCreate, DonationResponse
from app.services.auth_service import get_current_user
from app.services.categorization import categorization_engine
from app.services.permissions import Permission, require_permission

router = APIRouter(prefix="/volunteer", tags=["volunteer"])


@router.post("/donations", response_model=DonationResponse, status_code=status.HTTP_201_CREATED)
async def create_donation_for_donor(
    donation_data: DonationCreate,
    current_user: User = Depends(require_permission(Permission.CREATE_DONATION)),
    db: AsyncSession = Depends(get_db),
):
    """Volunteer can create donation for a donor"""
    if current_user.role != UserRole.VOLUNTEER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only volunteers can use this endpoint",
        )

    donation = Donation(
        temple_id=current_user.temple_id,
        receipt_no=donation_data.receipt_no,
        date=donation_data.date,
        donor_id=donation_data.donor_id,
        amount=donation_data.amount,
        category_id=donation_data.category_id,
        payment_mode=donation_data.payment_mode,
        utr=donation_data.utr,
        pan=donation_data.pan,
        aadhaar=donation_data.aadhaar,
        address=donation_data.address,
        purpose=donation_data.purpose,
        created_by=current_user.id,
    )

    # Auto-categorize if no category provided
    if not donation.category_id:
        donation.category = await categorization_engine.categorize_donation(
            db, donation, current_user.temple_id
        )

    db.add(donation)
    await db.commit()
    await db.refresh(donation)
    return donation


@router.get("/donations/my", response_model=List[DonationResponse])
async def get_my_donations(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_permission(Permission.VIEW_OWN_DONATIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Get donations created by this volunteer"""
    if current_user.role != UserRole.VOLUNTEER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only volunteers can use this endpoint",
        )

    query = select(Donation).where(
        Donation.temple_id == current_user.temple_id,
        Donation.created_by == current_user.id,
    )

    if start_date:
        query = query.where(Donation.date >= start_date)
    if end_date:
        query = query.where(Donation.date <= end_date)

    query = query.order_by(Donation.date.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/donations/stats")
async def get_my_donation_stats(
    current_user: User = Depends(require_permission(Permission.VIEW_OWN_DONATIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Get volunteer's donation statistics"""
    if current_user.role != UserRole.VOLUNTEER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only volunteers can use this endpoint",
        )

    # Total donations count
    count_query = select(func.count(Donation.id)).where(
        Donation.temple_id == current_user.temple_id,
        Donation.created_by == current_user.id,
    )
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # Total amount
    amount_query = select(func.sum(Donation.amount)).where(
        Donation.temple_id == current_user.temple_id,
        Donation.created_by == current_user.id,
    )
    amount_result = await db.execute(amount_query)
    total_amount = float(amount_result.scalar() or 0)

    # This month
    today = datetime.utcnow().date()
    month_start = datetime(today.year, today.month, 1)

    month_count_query = select(func.count(Donation.id)).where(
        Donation.temple_id == current_user.temple_id,
        Donation.created_by == current_user.id,
        Donation.date >= month_start,
    )
    month_count_result = await db.execute(month_count_query)
    month_count = month_count_result.scalar() or 0

    month_amount_query = select(func.sum(Donation.amount)).where(
        Donation.temple_id == current_user.temple_id,
        Donation.created_by == current_user.id,
        Donation.date >= month_start,
    )
    month_amount_result = await db.execute(month_amount_query)
    month_amount = float(month_amount_result.scalar() or 0)

    return {
        "total_donations": total_count,
        "total_amount": total_amount,
        "month_donations": month_count,
        "month_amount": month_amount,
    }


@router.post("/reports/my")
async def generate_my_report(
    start_date: str = Query(...),
    end_date: str = Query(...),
    current_user: User = Depends(require_permission(Permission.DOWNLOAD_OWN_REPORT)),
    db: AsyncSession = Depends(get_db),
):
    """Generate volunteer's own donation report"""
    if current_user.role != UserRole.VOLUNTEER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only volunteers can use this endpoint",
        )

    from app.services.excel_generator import excel_generator
    from app.services.storage_service import storage_service
    from app.models.task import TaskType
    from app.services.task_service import task_service
    from app.services.queue_publisher import queue_publisher

    # Create task
    task = await task_service.create_task(
        db=db,
        temple_id=current_user.temple_id,
        task_type=TaskType.EXCEL_GENERATION.value,
        initial_data={
            "start_date": start_date,
            "end_date": end_date,
            "report_type": "volunteer_report",
            "volunteer_id": current_user.id,
        },
    )

    # Queue Excel generation (filtered by volunteer)
    await queue_publisher.publish_task(
        task_type="excel_generation",
        task_data={
            "task_id": task.id,
            "temple_id": current_user.temple_id,
            "start_date": start_date,
            "end_date": end_date,
            "report_type": "volunteer_report",
            "volunteer_id": current_user.id,
        },
    )

    return {"task_id": task.id, "status": "queued", "message": "Report generation started"}


@router.get("/profile", response_model=User)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get volunteer's own profile"""
    return current_user


@router.put("/profile")
async def update_my_profile(
    email: Optional[str] = None,
    current_user: User = Depends(require_permission(Permission.UPDATE_OWN_PROFILE)),
    db: AsyncSession = Depends(get_db),
):
    """Update volunteer's own profile (basic info only)"""
    if current_user.role != UserRole.VOLUNTEER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only volunteers can use this endpoint",
        )

    # Volunteers can only update email (and password via separate endpoint)
    if email:
        # Check if email already exists
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.email == email, User.id != current_user.id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use",
            )
        current_user.email = email

    await db.commit()
    await db.refresh(current_user)
    return current_user
