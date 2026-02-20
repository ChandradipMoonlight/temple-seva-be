"""Email notification worker"""
from celery import Task

from app.services.notification_service import notification_service
from app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="send_email")
def send_email_task(
    self: Task,
    temple_id: int,
    user_id: int,
    notification_type: str,
    title: str,
    message: str,
    recipient_email: str,
):
    """Send email notification"""
    try:
        # Send email
        notification_service.send_email(
            recipient_email=recipient_email,
            subject=title,
            body=message,
        )

        # Create notification record
        from app.database import get_sync_db
        from app.models.notification import Notification

        db = next(get_sync_db())
        notification = Notification(
            temple_id=temple_id,
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            is_read=False,
        )
        db.add(notification)
        db.commit()

        return {"status": "sent"}

    except Exception as e:
        raise Exception(f"Failed to send email: {str(e)}")
