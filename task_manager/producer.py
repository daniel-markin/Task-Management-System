import json
import os
import logging
import aio_pika

EXCHANGE_NAME = "task_events"
EXCHANGE_TYPE = aio_pika.ExchangeType.TOPIC 

RABBITMQ_URL = os.getenv(
    "RABBITMQ_URL",
    "amqp://some_user:password@rabbitmq:5672/",
)

_connection: aio_pika.RobustConnection | None = None
_channel: aio_pika.RobustChannel | None = None
_exchange: aio_pika.Exchange | None = None


async def _ensure_connection() -> None:
    global _connection, _channel, _exchange
    if _connection and not _connection.is_closed:
        return

    _connection = await aio_pika.connect_robust(RABBITMQ_URL)
    _channel = await _connection.channel()
    _exchange = await _channel.declare_exchange(
        EXCHANGE_NAME, type=EXCHANGE_TYPE, durable=True
    )
    logging.info("RabbitMQ connection established (exchange=%s)", EXCHANGE_NAME)


async def publish_task_event(
    task_id: int,
    task_type: str,
    user_login_hash: int,
    task_status: str,
    timestamp: str,
) -> None:

    await _ensure_connection()

    payload = {
        "task_id": str(task_id),
        "task_type": task_type,
        "user_login_hash": user_login_hash,
        "task_status": task_status,
        "timestamp": timestamp,
    }

    routing_key = f"{task_type}.{task_status}"
    message = aio_pika.Message(
        body=json.dumps(payload).encode(),
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        content_type="application/json",
    )
    await _exchange.publish(message, routing_key=routing_key)
    logging.info(
        "Published task event %s to %s (routing_key=%s)",
        payload,
        EXCHANGE_NAME,
        routing_key,
    )