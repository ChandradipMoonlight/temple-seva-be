"""Financial year model"""
from datetime import datetime
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


class FinancialYear(SQLModel, table=True):
    """Financial year configuration model"""

    __tablename__ = "financial_years"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    year: str = Field(max_length=9, index=True)  # e.g., "2024-2025"
    start_date: datetime
    end_date: datetime
    is_locked: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    temple: "Temple" = Relationship(back_populates="financial_years")

    def __repr__(self):
        return f"<FinancialYear(id={self.id}, year='{self.year}', is_locked={self.is_locked})>"
