"""Notification model"""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Text
from sqlmodel import Column, Field, Relationship, SQLModel


class NotificationType(str, Enum):
    """Notification types"""

    REPORT_READY = "report_ready"
    RECONCILIATION_MISMATCH = "reconciliation_mismatch"
    LARGE_DONATION = "large_donation"
    DAILY_SUMMARY = "daily_summary"
    WEEKLY_SUMMARY = "weekly_summary"
    SYSTEM = "system"


class Notification(SQLModel, table=True):
    """Notification model"""

    __tablename__ = "notifications"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)  # None = all users
    type: str = Field(max_length=50, index=True)
    title: str = Field(max_length=255)
    message: str = Field(sa_column=Column(Text))
    is_read: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    # Relationships
    temple: "Temple" = Relationship(back_populates="notifications")
    user: Optional["User"] = Relationship(back_populates="notifications")

    def __repr__(self):
        return f"<Notification(id={self.id}, type='{self.type}', is_read={self.is_read})>"
