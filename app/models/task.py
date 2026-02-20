"""Task model for background task tracking"""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Float, JSON, Text
from sqlmodel import Column, Field, Relationship, SQLModel


class TaskType(str, Enum):
    """Task types"""

    OCR = "ocr"
    EXCEL_GENERATION = "excel_generation"
    BULK_PROCESSING = "bulk_processing"
    EMAIL = "email"
    BANK_IMPORT = "bank_import"


class TaskStatus(str, Enum):
    """Task status"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Task(SQLModel, table=True):
    """Background task status tracking model"""

    __tablename__ = "tasks"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    temple_id: int = Field(foreign_key="temples.id", index=True)
    task_type: str = Field(max_length=50, index=True)
    status: str = Field(default=TaskStatus.PENDING.value, max_length=20, index=True)
    progress: float = Field(default=0.0, sa_column=Column(Float))  # 0.0 to 100.0
    result_data: Optional[dict] = Field(default=None, sa_column=Column(JSON))  # Task result/output
    error_message: Optional[str] = Field(default=None, sa_column=Column(Text))
    retry_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(default=None)

    # Relationships
    temple: "Temple" = Relationship(back_populates="tasks")

    def __repr__(self):
        return f"<Task(id={self.id}, type='{self.task_type}', status='{self.status}')>"
