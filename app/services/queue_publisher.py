"""Message queue publisher service"""
import json
from typing import Any, Dict

from aio_pika import Message
from aio_pika.abc import AbstractExchange

from app.config import get_settings
from app.message_queue import get_rabbitmq_exchange

settings = get_settings()


class QueuePublisher:
    """Publish tasks to message queue"""

    async def publish_task(
        self, task_type: str, task_data: Dict[str, Any], routing_key: str = None
    ) -> bool:
        """Publish task to queue"""
        if settings.MESSAGE_QUEUE_TYPE != "rabbitmq":
            raise ValueError("Only RabbitMQ is currently supported")

        exchange = await get_rabbitmq_exchange()
        routing_key = routing_key or self._get_routing_key(task_type)

        message = Message(
            body=json.dumps(task_data).encode(),
            content_type="application/json",
            delivery_mode=2,  # Make message persistent
        )

        await exchange.publish(message, routing_key=routing_key)
        return True

    def _get_routing_key(self, task_type: str) -> str:
        """Get routing key for task type"""
        routing_keys = {
            "ocr": settings.RABBITMQ_QUEUE_OCR,
            "excel_generation": settings.RABBITMQ_QUEUE_EXCEL,
            "bulk_processing": settings.RABBITMQ_QUEUE_BULK,
            "email": settings.RABBITMQ_QUEUE_EMAIL,
            "bank_import": settings.RABBITMQ_QUEUE_BANK,
        }
        return routing_keys.get(task_type, task_type)


# Global instance
queue_publisher = QueuePublisher()
