"""Donation API endpoints"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.donation import Donation
from app.models.user import User
from app.schemas.donation import DonationCreate, DonationResponse, DonationUpdate
from app.services.auth_service import get_current_user
from app.services.categorization import categorization_engine

router = APIRouter(prefix="/donations", tags=["donations"])


@router.post("", response_model=DonationResponse, status_code=status.HTTP_201_CREATED)
async def create_donation(
    donation_data: DonationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new donation record"""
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


@router.get("", response_model=List[DonationResponse])
async def list_donations(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    donor_id: Optional[int] = Query(None),
    category_id: Optional[int] = Query(None),
    payment_mode: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List donations with filters and search"""
    query = select(Donation).where(Donation.temple_id == current_user.temple_id)
    
    # Volunteers can only see their own donations
    if current_user.role == UserRole.VOLUNTEER.value:
        query = query.where(Donation.created_by == current_user.id)

    if start_date:
        query = query.where(Donation.date >= start_date)
    if end_date:
        query = query.where(Donation.date <= end_date)
    if donor_id:
        query = query.where(Donation.donor_id == donor_id)
    if category_id:
        query = query.where(Donation.category_id == category_id)
    if payment_mode:
        query = query.where(Donation.payment_mode == payment_mode)
    if search:
        query = query.where(
            (Donation.receipt_no.ilike(f"%{search}%"))
            | (Donation.purpose.ilike(f"%{search}%"))
        )

    query = query.order_by(Donation.date.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{donation_id}", response_model=DonationResponse)
async def get_donation(
    donation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get donation details"""
    result = await db.execute(
        select(Donation).where(
            Donation.id == donation_id,
            Donation.temple_id == current_user.temple_id,
        )
    )
    donation = result.scalar_one_or_none()
    if not donation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Donation not found")
    return donation


@router.put("/{donation_id}", response_model=DonationResponse)
async def update_donation(
    donation_id: int,
    donation_data: DonationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update donation record"""
    result = await db.execute(
        select(Donation).where(
            Donation.id == donation_id,
            Donation.temple_id == current_user.temple_id,
        )
    )
    donation = result.scalar_one_or_none()
    if not donation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Donation not found")

    # Update fields
    for field, value in donation_data.model_dump(exclude_unset=True).items():
        setattr(donation, field, value)

    await db.commit()
    await db.refresh(donation)
    return donation


@router.delete("/{donation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_donation(
    donation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete donation record"""
    result = await db.execute(
        select(Donation).where(
            Donation.id == donation_id,
            Donation.temple_id == current_user.temple_id,
        )
    )
    donation = result.scalar_one_or_none()
    if not donation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Donation not found")

    await db.delete(donation)
    await db.commit()
    return None
