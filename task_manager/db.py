import asyncpg
import os
from typing import Optional
import logging

DATABASE_DSN = os.getenv(
    "DATABASE_DSN",
    "postgresql://some_user:password@task-manager-db:5432/task_manager_db",
)

pool: Optional[asyncpg.Pool] = None


async def init_pool() -> None:
    global pool
    if pool is None:
        pool = await asyncpg.create_pool(DATABASE_DSN, min_size=1, max_size=10)
        logging.info("PostgreSQL connection pool initialized")