"""Temple model for multi-tenant support"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Column, DateTime
from sqlmodel import Field, Relationship, SQLModel


class Temple(SQLModel, table=True):
    """Temple model for multi-tenant architecture"""

    __tablename__ = "temples"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    name: str = Field(max_length=255, index=True)
    code: str = Field(max_length=50, unique=True, index=True)  # Unique temple code
    settings: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, default=datetime.utcnow))
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow))

    # Relationships
    users: list["User"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    donations: list["Donation"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    receipts: list["Receipt"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    donors: list["Donor"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    categories: list["Category"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    bank_transactions: list["BankTransaction"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    audit_logs: list["AuditLog"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    notifications: list["Notification"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    financial_years: list["FinancialYear"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    tasks: list["Task"] = Relationship(back_populates="temple", sa_relationship_kwargs={"cascade": "all, delete-orphan"})

    def __repr__(self):
        return f"<Temple(id={self.id}, name='{self.name}', code='{self.code}')>"
