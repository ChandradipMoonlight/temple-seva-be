"""Celery app configuration"""
from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "templeseva",
    broker=settings.RABBITMQ_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.workers.ocr_worker",
        "app.workers.excel_worker",
        "app.workers.bulk_processor",
        "app.workers.email_worker",
        "app.workers.bank_import_worker",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)
