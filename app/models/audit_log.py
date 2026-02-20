"""Audit log model"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Text
from sqlmodel import Column, Field, Relationship, SQLModel


class AuditLog(SQLModel, table=True):
    """Audit trail model for tracking all changes"""

    __tablename__ = "audit_logs"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    action: str = Field(max_length=50, index=True)  # create, update, delete, login, etc.
    entity_type: str = Field(max_length=50, index=True)  # donation, receipt, user, etc.
    entity_id: Optional[int] = Field(default=None, index=True)
    old_values: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    new_values: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    ip_address: Optional[str] = Field(default=None, max_length=45)
    user_agent: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    # Relationships
    temple: "Temple" = Relationship(back_populates="audit_logs")
    user: Optional["User"] = Relationship(back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog(id={self.id}, action='{self.action}', entity_type='{self.entity_type}')>"
