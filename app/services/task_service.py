"""Task queue management and status service"""
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task, TaskStatus, TaskType


class TaskService:
    """Service for managing background tasks"""

    async def create_task(
        self,
        db: AsyncSession,
        temple_id: int,
        task_type: str,
        initial_data: Optional[Dict[str, Any]] = None,
    ) -> Task:
        """Create a new task record"""
        task = Task(
            temple_id=temple_id,
            task_type=task_type,
            status=TaskStatus.PENDING.value,
            progress=0.0,
            result_data=initial_data,
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)
        return task

    async def get_task(self, db: AsyncSession, task_id: int) -> Optional[Task]:
        """Get task by ID"""
        result = await db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    async def update_task_status(
        self,
        db: AsyncSession,
        task_id: int,
        status: str,
        progress: Optional[float] = None,
        error_message: Optional[str] = None,
        result_data: Optional[Dict[str, Any]] = None,
    ) -> Task:
        """Update task status"""
        task = await self.get_task(db, task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        task.status = status
        if progress is not None:
            task.progress = progress
        if error_message:
            task.error_message = error_message
        if result_data:
            task.result_data = result_data
        if status == TaskStatus.COMPLETED.value or status == TaskStatus.FAILED.value:
            task.completed_at = datetime.utcnow()

        task.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(task)
        return task

    async def list_tasks(
        self,
        db: AsyncSession,
        temple_id: int,
        task_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Task]:
        """List tasks with filters"""
        query = select(Task).where(Task.temple_id == temple_id)

        if task_type:
            query = query.where(Task.task_type == task_type)
        if status:
            query = query.where(Task.status == status)

        query = query.order_by(Task.created_at.desc()).limit(limit).offset(offset)

        result = await db.execute(query)
        return list(result.scalars().all())


# Global instance
task_service = TaskService()
