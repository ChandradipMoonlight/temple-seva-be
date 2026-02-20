"""Donor API endpoints"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.donor import Donor
from app.models.user import User
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/donors", tags=["donors"])


class DonorCreate(BaseModel):
    """Donor creation schema"""

    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None


class DonorResponse(BaseModel):
    """Donor response schema"""

    id: int
    organization_id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


@router.post("", response_model=DonorResponse, status_code=status.HTTP_201_CREATED)
async def create_donor(
    donor_data: DonorCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new donor"""
    donor = Donor(
        temple_id=current_user.temple_id,
        **donor_data.model_dump(),
    )
    db.add(donor)
    await db.commit()
    await db.refresh(donor)
    return donor


@router.get("", response_model=List[DonorResponse])
async def list_donors(
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List donors with search"""
    query = select(Donor).where(Donor.temple_id == current_user.temple_id)

    if search:
        query = query.where(Donor.name.ilike(f"%{search}%"))

    query = query.order_by(Donor.name).limit(limit).offset(offset)

    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{donor_id}", response_model=DonorResponse)
async def get_donor(
    donor_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get donor details with donation history"""
    result = await db.execute(
        select(Donor).where(
            Donor.id == donor_id,
            Donor.temple_id == current_user.temple_id,
        )
    )
    donor = result.scalar_one_or_none()
    if not donor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Donor not found")
    return donor
