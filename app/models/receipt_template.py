"""Receipt template model (for future use)"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Text
from sqlmodel import Column, Field, Relationship, SQLModel


class ReceiptTemplate(SQLModel, table=True):
    """Receipt template model for OCR parsing rules"""

    __tablename__ = "receipt_templates"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    name: str = Field(max_length=100)
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    parsing_rules: Optional[dict] = Field(default=None, sa_column=Column(JSON))  # Field positions, regex patterns, etc.
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    temple: "Temple" = Relationship()
    receipts: list["Receipt"] = Relationship(back_populates="template")

    def __repr__(self):
        return f"<ReceiptTemplate(id={self.id}, name='{self.name}')>"
