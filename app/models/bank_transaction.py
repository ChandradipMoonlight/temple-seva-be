"""Bank transaction model"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Numeric, Text
from sqlmodel import Column, Field, Relationship, SQLModel


class TransactionStatus(str, Enum):
    """Transaction matching status"""

    PENDING = "pending"
    MATCHED = "matched"
    UNMATCHED = "unmatched"
    IGNORED = "ignored"


class BankTransaction(SQLModel, table=True):
    """Bank transaction import model"""

    __tablename__ = "bank_transactions"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    date: datetime = Field(index=True)
    amount: Decimal = Field(sa_column=Column(Numeric(15, 2)), index=True)
    utr: Optional[str] = Field(default=None, max_length=50, index=True)
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    bank_name: Optional[str] = Field(default=None, max_length=100, index=True)
    matched_donation_id: Optional[int] = Field(default=None, foreign_key="donations.id", index=True)
    status: str = Field(default=TransactionStatus.PENDING.value, max_length=20, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    temple: "Temple" = Relationship(back_populates="bank_transactions")
    matched_donation: Optional["Donation"] = Relationship(
        sa_relationship_kwargs={"foreign_keys": "[BankTransaction.matched_donation_id]"}
    )

    def __repr__(self):
        return f"<BankTransaction(id={self.id}, utr='{self.utr}', amount={self.amount})>"
