from grpc import aio
import logging
import asyncpg
from typing import Optional
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, get_user_login, call_get_user_login_hash
import task_manager.db as db
from ..producer import publish_task_event
from .run_pipeline import run_pipeline

async def insert_pipeline(
    difficulty: int,
    work_volume: int,
    workers: int,
    user_id: str,
) -> int:

    if db.pool is None:
        await db.init_pool()

    async with db.pool.acquire() as conn:
        pipeline_row = await conn.fetchrow(
            """
            INSERT INTO pipeline (
                difficulty,
                work_volume,
                num_workers,
                status,
                user_id
            )
            VALUES ($1, $2, $3, 'Created', $4)
            RETURNING id
            """,
            difficulty,
            work_volume,
            workers,
            user_id,
        )
        return pipeline_row["id"]



async def set_pipeline_finished(pipeline_id: int) -> None:
    if db.pool is None:
        await db.init_pool()

    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE pipeline
            SET
                status = 'Completed',
                completed_at = now()
            WHERE id = $1
            """,
            pipeline_id,
        )


async def get_pipeline_created_at(pipeline_id: int) -> Optional[asyncpg.Record]:
    if db.pool is None:
        await db.init_pool()

    async with db.pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                """
                SELECT created_at
                FROM pipeline
                WHERE id = $1
                """,
                pipeline_id,
            )
            return row["created_at"] if row else None
        except asyncpg.PostgresError as exc:
            logging.error(
                "Error fetching created_at for pipeline_id %s: %s",
                pipeline_id,
                exc,
            )
            raise

async def get_pipeline_completed_at(pipeline_id: int) -> Optional[asyncpg.Record]:
    if db.pool is None:
        await db.init_pool()

    async with db.pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                """
                SELECT completed_at
                FROM pipeline
                WHERE id = $1
                """,
                pipeline_id,
            )
            return row["completed_at"] if row else None
        except asyncpg.PostgresError as exc:
            logging.error(
                "Error fetching completed_at for pipeline_id %s: %s",
                pipeline_id,
                exc,
            )
            raise
        
class CreatePipelineHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def CreatePipeline(
        self,
        request: task_manager_pb2.CreatePipelineRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.CreateResponse:
        
        if not request.token:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="missing authentication token",
            )

        try:
            user_id = await get_user_id(request.token)
            login   = await get_user_login(request.token)
        except RuntimeError as exc:
            return task_manager_pb2.CreateResponse(
                success=False,
                message=str(exc),
            )

        try:
            login_hash = await call_get_user_login_hash(login)
        except RuntimeError as exc:
            return task_manager_pb2.CreateResponse(
                success=False,
                message=str(exc),
            )

        try:
            pipeline_id = await insert_pipeline(
                difficulty=request.difficulty,
                work_volume=request.work_volume,
                workers=request.workers,
                user_id=user_id,
            )
        except Exception as exc:
            logging.exception("Failed to insert pipeline")
            return task_manager_pb2.CreateResponse(
                success=False,
                message="internal error while creating pipeline",
            )

        created_at = await get_pipeline_created_at(pipeline_id)
        if created_at is None:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="created_at not found",
            )
        created_ts = created_at.isoformat()

        task_type = "Fan‑out / Fan‑in Pipeline"
        await publish_task_event(
            task_id=pipeline_id,
            task_type=task_type,
            user_login_hash=login_hash,
            task_status="Created",
            timestamp=created_ts,
        )

        await run_pipeline(
            id=pipeline_id,
            num_workers=request.workers,
            work_volume=request.work_volume,
            difficulty=request.difficulty,
        )

        await set_pipeline_finished(pipeline_id)

        completed_at = await get_pipeline_completed_at(pipeline_id)
        if completed_at is None:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="completed_at not found",
            )
        completed_ts = completed_at.isoformat()

        await publish_task_event(
            task_id=pipeline_id,
            task_type=task_type,
            user_login_hash=login_hash,
            task_status="Completed",
            timestamp=completed_ts,
        )

        return task_manager_pb2.CreateResponse(
            success=True,
            message=(
                f"pipeline executed (difficulty={request.difficulty}, "
                f"work_volume={request.work_volume}, workers={request.workers})"
            ),
        )