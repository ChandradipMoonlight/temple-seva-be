"""Donation model"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Numeric, Text
from sqlmodel import Column, Field, Relationship, SQLModel


class PaymentMode(str, Enum):
    """Payment modes"""

    CASH = "cash"
    UPI = "upi"
    BANK = "bank"
    CHEQUE = "cheque"


class Donation(SQLModel, table=True):
    """Donation record model"""

    __tablename__ = "donations"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    receipt_no: str = Field(max_length=50, index=True)
    date: datetime = Field(index=True)
    donor_id: Optional[int] = Field(default=None, foreign_key="donors.id", index=True)
    amount: Decimal = Field(sa_column=Column(Numeric(15, 2)), index=True)
    category_id: Optional[int] = Field(default=None, foreign_key="categories.id", index=True)
    payment_mode: str = Field(default=PaymentMode.CASH.value, max_length=20, index=True)
    utr: Optional[str] = Field(default=None, max_length=50, index=True)  # UPI Transaction Reference
    pan: Optional[str] = Field(default=None, max_length=10, index=True)
    aadhaar: Optional[str] = Field(default=None, max_length=12, index=True)
    address: Optional[str] = Field(default=None, sa_column=Column(Text))
    purpose: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_by: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    temple: "Temple" = Relationship(back_populates="donations")
    donor: Optional["Donor"] = Relationship(back_populates="donations")
    category: Optional["Category"] = Relationship(back_populates="donations")
    created_by_user: "User" = Relationship(
        back_populates="created_donations",
        sa_relationship_kwargs={"foreign_keys": "[Donation.created_by]"}
    )
    receipt: Optional["Receipt"] = Relationship(back_populates="donation", sa_relationship_kwargs={"uselist": False})

    def __repr__(self):
        return f"<Donation(id={self.id}, receipt_no='{self.receipt_no}', amount={self.amount})>"
