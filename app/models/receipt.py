"""Receipt model"""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Float, Text
from sqlmodel import Column, Field, Relationship, SQLModel


class ReceiptStatus(str, Enum):
    """Receipt processing status"""

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    VALIDATED = "validated"


class Receipt(SQLModel, table=True):
    """Receipt metadata and OCR results model"""

    __tablename__ = "receipts"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    donation_id: Optional[int] = Field(default=None, foreign_key="donations.id", unique=True, index=True)
    image_url: str = Field(max_length=500)
    ocr_text: Optional[str] = Field(default=None, sa_column=Column(Text))
    ocr_confidence: Optional[float] = Field(default=None, sa_column=Column(Float))
    template_id: Optional[int] = Field(default=None, foreign_key="receipt_templates.id")
    status: str = Field(default=ReceiptStatus.UPLOADED.value, max_length=20, index=True)
    error_message: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    temple: "Temple" = Relationship(back_populates="receipts")
    donation: Optional["Donation"] = Relationship(back_populates="receipt")

    def __repr__(self):
        return f"<Receipt(id={self.id}, status='{self.status}')>"
