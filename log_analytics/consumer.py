import os
import json
import logging
import asyncio

from aiokafka import AIOKafkaConsumer
from clickhouse_driver import Client as ClickHouseClient

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "kafka:9092")
TOPICS = [
    "task_manager_logs",
    "notification_logs",
    "auth_logs",
]
CLICKHOUSE_HOST = os.getenv("CLICKHOUSE_HOST", "clickhouse")
CLICKHOUSE_DB = os.getenv("CLICKHOUSE_DB", "logs")
CLICKHOUSE_TABLE = os.getenv("CLICKHOUSE_TABLE", "docker_logs")


from datetime import datetime, timezone

def _parse_message(raw: bytes) -> dict | None:
    try:
        data = json.loads(raw)

        for k in ("service", "container", "level", "timestamp", "host", "message"):
            if k not in data:
                return None

        try:
            ts = data["timestamp"]
            if ts.endswith("Z"):
                ts = ts[:-1] + "+00:00"
            data["timestamp"] = datetime.fromisoformat(ts).astimezone(timezone.utc)
        except Exception:
            return None

        return data
    except json.JSONDecodeError:
        return None


async def consume_and_store():
    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_BROKER,
        group_id="log_analytics",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        value_deserializer=lambda v: v,
    )
    await consumer.start()
    clickhouse = ClickHouseClient(host=CLICKHOUSE_HOST, database=CLICKHOUSE_DB)

    try:
        async for msg in consumer:
            record = _parse_message(msg.value)
            if not record:
                logging.warning("Skipping malformed message from %s", msg.topic)
                continue

            row = (
                record["timestamp"],
                record["service"],
                record["container"],
                record["level"],
                record["host"],
                record["message"],
            )
            try:
                clickhouse.execute(
                    f"INSERT INTO {CLICKHOUSE_TABLE} VALUES", [row]
                )
                await consumer.commit()
                logging.debug("Stored log from %s", record["service"])
            except Exception:
                logging.exception("Failed to write to ClickHouse")
    finally:
        await consumer.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(consume_and_store())