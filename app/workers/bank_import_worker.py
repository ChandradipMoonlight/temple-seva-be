"""Bank import processing worker"""
from celery import Task

from app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="process_bank_import")
def process_bank_import_task(self: Task, task_id: int, temple_id: int, csv_data: str):
    """Process bank CSV import"""
    from app.database import get_sync_db
    from app.models.task import TaskStatus
    from app.services.bank_parser import bank_parser
    from app.services.task_service import task_service

    db = next(get_sync_db())

    try:
        # Update task status
        task_service.update_task_status(
            db, task_id, TaskStatus.PROCESSING.value, progress=10.0
        )

        # Parse CSV
        transactions = bank_parser.parse_csv(csv_data)

        # Update progress
        task_service.update_task_status(db, task_id, TaskStatus.PROCESSING.value, progress=50.0)

        # Save transactions
        from app.models.bank_transaction import BankTransaction

        for transaction_data in transactions:
            transaction = BankTransaction(
                temple_id=temple_id,
                **transaction_data,
            )
            db.add(transaction)

        db.commit()

        # Update task
        task_service.update_task_status(
            db,
            task_id,
            TaskStatus.COMPLETED.value,
            progress=100.0,
            result_data={"transactions_count": len(transactions)},
        )

        return {"status": "completed", "transactions_count": len(transactions)}

    except Exception as e:
        task_service.update_task_status(
            db, task_id, TaskStatus.FAILED.value, error_message=str(e)
        )
        raise
