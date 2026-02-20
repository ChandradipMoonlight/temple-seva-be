"""User model"""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Column, DateTime
from sqlmodel import Field, Relationship, SQLModel


class UserRole(str, Enum):
    """User roles"""

    ADMIN = "admin"
    STAFF = "staff"
    VOLUNTEER = "volunteer"


class User(SQLModel, table=True):
    """User model for authentication and authorization"""

    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    email: str = Field(max_length=255, unique=True, index=True)
    password_hash: str = Field(max_length=255)
    role: str = Field(default=UserRole.STAFF.value, max_length=20)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, default=datetime.utcnow))
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column=Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow))

    # Relationships
    temple: "Temple" = Relationship(back_populates="users")
    created_donations: list["Donation"] = Relationship(
        back_populates="created_by_user",
        sa_relationship_kwargs={"foreign_keys": "[Donation.created_by]"}
    )
    audit_logs: list["AuditLog"] = Relationship(back_populates="user")
    notifications: list["Notification"] = Relationship(back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}')>"
