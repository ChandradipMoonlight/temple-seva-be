"""Message queue connection management (RabbitMQ/Kafka)"""
from typing import Optional

from aio_pika import Channel, Connection, Exchange, connect_robust
from aio_pika.abc import AbstractConnection

from app.config import get_settings

settings = get_settings()

rabbitmq_connection: Optional[AbstractConnection] = None
rabbitmq_channel: Optional[Channel] = None
rabbitmq_exchange: Optional[Exchange] = None


async def get_rabbitmq_connection() -> AbstractConnection:
    """Get RabbitMQ connection"""
    global rabbitmq_connection
    if rabbitmq_connection is None or rabbitmq_connection.is_closed:
        rabbitmq_connection = await connect_robust(settings.RABBITMQ_URL)
    return rabbitmq_connection


async def get_rabbitmq_channel() -> Channel:
    """Get RabbitMQ channel"""
    global rabbitmq_channel
    if rabbitmq_channel is None or rabbitmq_channel.is_closed:
        connection = await get_rabbitmq_connection()
        rabbitmq_channel = await connection.channel()
    return rabbitmq_channel


async def get_rabbitmq_exchange() -> Exchange:
    """Get RabbitMQ exchange"""
    global rabbitmq_exchange
    if rabbitmq_exchange is None:
        channel = await get_rabbitmq_channel()
        rabbitmq_exchange = await channel.declare_exchange(
            settings.RABBITMQ_EXCHANGE,
            type="direct",
            durable=True,
        )
    return rabbitmq_exchange


async def close_rabbitmq():
    """Close RabbitMQ connection"""
    global rabbitmq_connection, rabbitmq_channel, rabbitmq_exchange
    if rabbitmq_channel:
        await rabbitmq_channel.close()
        rabbitmq_channel = None
    if rabbitmq_connection:
        await rabbitmq_connection.close()
        rabbitmq_connection = None
    rabbitmq_exchange = None
