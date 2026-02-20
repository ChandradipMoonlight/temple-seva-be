"""Excel generation worker"""
from typing import Optional

from celery import Task
from sqlalchemy.orm import Session

from app.database import get_sync_db
from app.models.task import TaskStatus
from app.services.excel_generator import excel_generator
from app.services.task_service import task_service
from app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="generate_excel")
def generate_excel_task(
    self: Task,
    task_id: int,
    temple_id: int,
    start_date: str,
    end_date: str,
    report_type: str = "income_tax",
    volunteer_id: Optional[int] = None,
):
    """Generate Excel report"""
    db = next(get_sync_db())

    try:
        # Update task status
        task_service.update_task_status(
            db, task_id, TaskStatus.PROCESSING.value, progress=10.0
        )

        # Generate Excel (with volunteer filter if applicable)
        if report_type == "volunteer_report" and volunteer_id:
            # Generate volunteer-specific report
            excel_file = excel_generator.generate_volunteer_report(
                db, temple_id, volunteer_id, start_date, end_date
            )
        else:
            excel_file = excel_generator.generate_report(
                db, temple_id, start_date, end_date, report_type
            )

        # Update progress
        task_service.update_task_status(db, task_id, TaskStatus.PROCESSING.value, progress=80.0)

        # Upload to storage
        from app.services.storage_service import storage_service
        import asyncio
        from datetime import datetime

        file_path = f"reports/{temple_id}/{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        file_url = asyncio.run(storage_service.upload_file(excel_file, file_path, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))

        # Update task
        task_service.update_task_status(
            db,
            task_id,
            TaskStatus.COMPLETED.value,
            progress=100.0,
            result_data={"file_url": file_url, "file_path": file_path},
        )

        return {"status": "completed", "file_url": file_url}

    except Exception as e:
        # Update task with error
        task_service.update_task_status(
            db, task_id, TaskStatus.FAILED.value, error_message=str(e)
        )
        raise
