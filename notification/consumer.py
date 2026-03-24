from utils.setup_logging import setup_logging
setup_logging()

import os
import logging
import json
import asyncio
import aio_pika
from celery import Celery
import redis


EXCHANGE_NAME = "task_events"
EXCHANGE_TYPE = aio_pika.ExchangeType.TOPIC
ROUTING_KEY = "#"

RABBITMQ_URL = os.getenv(
    "RABBITMQ_URL",
    "amqp://some_user:password@rabbitmq:5672/",
)


CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    "amqp://some_user:password@rabbitmq:5672/",
)
CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    "redis://redis:6379/0",
)

celery_app = Celery(
    "notification",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
)


REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB   = int(os.getenv("REDIS_DB", "0"))

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB)


@celery_app.task(name="notification.process_notification")
def process_notification(payload: dict) -> None:
    try:
        notification = {
            "type": payload.get("task_type"),
            "task_id": payload.get("task_id"),
            "user_login_hash": payload.get("user_login_hash"),
            "task_status": payload.get("task_status"),
            "timestamp": payload.get("timestamp"),
        }

        channel = f"user:{notification['user_login_hash']}:ws"
        redis_client.publish(channel, json.dumps(notification))

        logging.info("Celery processed & published notification: %s", notification)

    except Exception as exc:
        logging.exception("Error in process_notification task")
        raise exc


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


async def _consume() -> None:
    await _ensure_connection()

    queue = await _channel.declare_queue("", exclusive=True)
    await queue.bind(_exchange, routing_key=ROUTING_KEY)

    logging.info(
        "Consumer bound to exchange=%s, routing_key=%s",
        EXCHANGE_NAME,
        ROUTING_KEY,
    )

    async with queue.iterator() as it:
        async for message in it:
            async with message.process():
                try:
                    payload = json.loads(message.body)
                    process_notification.delay(payload)
                    logging.info("Enqueued notification task for payload: %s", payload)
                except json.JSONDecodeError:
                    logging.error("Invalid JSON payload: %s", message.body)
                except Exception:
                    logging.exception("Unexpected error while handling RabbitMQ message")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    asyncio.run(_consume())