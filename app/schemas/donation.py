"""Donation schemas"""
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel
from app.models.donation import Donation


class DonationBase(BaseModel):
    """Base donation schema"""

    receipt_no: str
    date: datetime
    amount: Decimal
    payment_mode: str = "cash"
    purpose: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None
    address: Optional[str] = None
    utr: Optional[str] = None


class DonationCreate(DonationBase):
    """Donation creation schema"""

    donor_id: Optional[int] = None
    category_id: Optional[int] = None


class DonationUpdate(BaseModel):
    """Donation update schema"""

    receipt_no: Optional[str] = None
    date: Optional[datetime] = None
    donor_id: Optional[int] = None
    amount: Optional[Decimal] = None
    category_id: Optional[int] = None
    payment_mode: Optional[str] = None
    purpose: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None
    address: Optional[str] = None
    utr: Optional[str] = None


# Use SQLModel Donation directly as response schema
DonationResponse = Donation
