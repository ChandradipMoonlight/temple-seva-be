"""Donor model"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Text
from sqlmodel import Column, Field, Relationship, SQLModel


class Donor(SQLModel, table=True):
    """Donor profile model"""

    __tablename__ = "donors"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    name: str = Field(max_length=255, index=True)
    email: Optional[str] = Field(default=None, max_length=255, index=True)
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, sa_column=Column(Text))
    pan: Optional[str] = Field(default=None, max_length=10, index=True)
    aadhaar: Optional[str] = Field(default=None, max_length=12, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    temple: "Temple" = Relationship(back_populates="donors")
    donations: list["Donation"] = Relationship(back_populates="donor")

    def __repr__(self):
        return f"<Donor(id={self.id}, name='{self.name}')>"
