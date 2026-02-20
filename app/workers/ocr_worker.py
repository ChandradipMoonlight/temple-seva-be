"""OCR processing worker"""
import json

from celery import Task
from sqlalchemy.orm import Session

from app.database import get_sync_db
from app.models.receipt import Receipt, ReceiptStatus
from app.models.task import TaskStatus
from app.services.ocr_service import ocr_service
from app.services.receipt_parser import receipt_parser
from app.services.task_service import task_service
from app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="process_ocr")
def process_ocr_task(self: Task, task_id: int, receipt_id: int, image_url: str):
    """Process OCR for a receipt"""
    db = next(get_sync_db())

    try:
        # Update task status
        task_service.update_task_status(
            db, task_id, TaskStatus.PROCESSING.value, progress=10.0
        )

        # Get receipt
        receipt = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not receipt:
            raise ValueError(f"Receipt {receipt_id} not found")

        receipt.status = ReceiptStatus.PROCESSING.value
        db.commit()

        # Download image
        from app.services.storage_service import storage_service
        import asyncio

        image_content = asyncio.run(storage_service.download_file(image_url.split("/")[-1]))

        # Update progress
        task_service.update_task_status(db, task_id, TaskStatus.PROCESSING.value, progress=30.0)

        # Perform OCR
        ocr_text, confidence = asyncio.run(ocr_service.extract_text(image_content))

        # Update progress
        task_service.update_task_status(db, task_id, TaskStatus.PROCESSING.value, progress=60.0)

        # Parse receipt data
        parsed_data = receipt_parser.parse(ocr_text)

        # Update receipt
        receipt.ocr_text = ocr_text
        receipt.ocr_confidence = confidence
        receipt.status = ReceiptStatus.COMPLETED.value
        db.commit()

        # Update task
        task_service.update_task_status(
            db,
            task_id,
            TaskStatus.COMPLETED.value,
            progress=100.0,
            result_data={"parsed_data": parsed_data, "confidence": confidence},
        )

        return {"status": "completed", "parsed_data": parsed_data}

    except Exception as e:
        # Update task with error
        task_service.update_task_status(
            db, task_id, TaskStatus.FAILED.value, error_message=str(e)
        )
        if receipt:
            receipt.status = ReceiptStatus.FAILED.value
            receipt.error_message = str(e)
            db.commit()
        raise
