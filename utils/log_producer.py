import asyncio
import json
import logging
import socket
from datetime import datetime, timezone
from typing import AsyncGenerator

from aiokafka import AIOKafkaProducer

_producer: AIOKafkaProducer | None = None


async def get_producer(broker_url: str) -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        _producer = AIOKafkaProducer(
            bootstrap_servers=broker_url,
            value_serializer=lambda v: json.dumps(v).encode(),
        )
        await _producer.start()
    return _producer


def build_log_record(
    service: str,
    container: str,
    level: str,
    message: str,
) -> dict:

    return {
        "service": service,
        "container": container,
        "level": level,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "message": message,
    }


async def tail_file(path: str) -> AsyncGenerator[str, None]:
    with open(path, "r") as f:
        f.seek(0, 2)
        while True:
            line = f.readline()
            if not line:
                await asyncio.sleep(0.2)
                continue
            yield line.rstrip("\n")


async def run_producer(
    *,
    broker_url: str,
    topic: str,
    service_name: str,
    container_name: str,
    log_path: str = "/logs/container.log",
) -> None:

    producer = await get_producer(broker_url)

    async for raw in tail_file(log_path):
        payload = build_log_record(
            service=service_name,
            container=container_name,
            level="INFO",
            message=raw,
        )
        try:
            await producer.send_and_wait(topic, payload)
            logging.debug("Log sent → %s", topic)
        except Exception:
            logging.exception("Failed to send log to Kafka")