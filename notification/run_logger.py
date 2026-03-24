import os
import asyncio
import logging

from utils.log_producer import run_producer

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    asyncio.run(
        run_producer(
            broker_url=os.getenv("KAFKA_BROKER", "kafka:9092"),
            topic="notification_logs",
            service_name="notification",
            container_name=os.getenv("CONTAINER_NAME", "notification"),
        )
    )