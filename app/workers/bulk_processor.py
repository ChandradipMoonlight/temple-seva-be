"""Bulk operations worker"""
from celery import Task

from app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="process_bulk")
def process_bulk_task(self: Task, task_id: int, operation_type: str, data: dict):
    """Process bulk operations"""
    from app.database import get_sync_db
    from app.models.task import TaskStatus
    from app.services.task_service import task_service

    db = next(get_sync_db())

    try:
        # Update task status
        task_service.update_task_status(
            db, task_id, TaskStatus.PROCESSING.value, progress=10.0
        )

        # Process based on operation type
        if operation_type == "bulk_upload_receipts":
            # Process bulk receipt uploads
            receipt_ids = data.get("receipt_ids", [])
            total = len(receipt_ids)

            for idx, receipt_id in enumerate(receipt_ids):
                # Process each receipt (can be parallelized)
                progress = 10 + (idx / total) * 80
                task_service.update_task_status(
                    db, task_id, TaskStatus.PROCESSING.value, progress=progress
                )

        # Update task
        task_service.update_task_status(
            db, task_id, TaskStatus.COMPLETED.value, progress=100.0
        )

        return {"status": "completed"}

    except Exception as e:
        task_service.update_task_status(
            db, task_id, TaskStatus.FAILED.value, error_message=str(e)
        )
        raise
