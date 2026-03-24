from grpc import aio
from typing import Optional
from datetime import datetime
import logging
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select, update, func

from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, get_user_login, call_get_user_login_hash
from .models import DesignPatterns, TaskStatus
from ..orm_db import get_session
from ..producer import publish_task_event
from .run_design_patterns import run_design_patterns


async def insert_design_patterns(
    difficulty: int,
    user_id: str,
) -> UUID:
    async with get_session() as session:
        new_row = DesignPatterns(
            difficulty=difficulty,
            status=TaskStatus.Created,
            user_id=UUID(user_id),
        )
        session.add(new_row)
        await session.commit()
        await session.refresh(new_row)
        return new_row.id


async def get_design_patterns_created_at(
    design_patterns_id: int,
) -> Optional[datetime]:
    async with get_session() as session:
        try:
            stmt = (
                select(DesignPatterns.created_at)
                .where(DesignPatterns.id == design_patterns_id)
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        except SQLAlchemyError as exc:
            logging.error(
                "Error fetching created_at for design_patterns_id %s: %s",
                design_patterns_id,
                exc,
            )
            raise



async def get_design_patterns_completed_at(
    design_patterns_id: int,
) -> Optional[datetime]:
    async with get_session() as session:
        try:
            stmt = (
                select(DesignPatterns.completed_at)
                .where(DesignPatterns.id == design_patterns_id)
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        except SQLAlchemyError as exc:
            logging.error(
                "Error fetching completed_at for design_patterns_id %s: %s",
                design_patterns_id,
                exc,
            )
            raise


async def set_design_patterns_finished(design_patterns_id: int) -> None:
    async with get_session() as session:
        try:
            stmt = (
                update(DesignPatterns)
                .where(DesignPatterns.id == design_patterns_id)
                .values(
                    status=TaskStatus.Completed,
                    completed_at=func.now(),
                )
            )
            await session.execute(stmt)
            await session.commit()
        except SQLAlchemyError as exc:
            logging.error(
                "Error setting design_patterns %s to finished: %s",
                design_patterns_id,
                exc,
            )
            await session.rollback()
            raise


class CreateDesignPatternsHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def CreateDesignPatterns(
        self,
        request: task_manager_pb2.CreateDesignPatternsRequest,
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
            design_patterns_id = await insert_design_patterns(
                difficulty=request.difficulty,
                user_id=user_id,
            )
        except Exception:
            logging.exception("Failed to insert design_patterns")
            return task_manager_pb2.CreateResponse(
                success=False,
                message="internal error while creating design_patterns",
            )

        created_at = await get_design_patterns_created_at(
            design_patterns_id=design_patterns_id,
        )
        if created_at is None:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="created_at not found",
            )
        await publish_task_event(
            task_id=design_patterns_id,
            task_type="Design Patterns",
            user_login_hash=login_hash,
            task_status="Created",
            timestamp=created_at.isoformat(),
        )

        await run_design_patterns(difficulty=request.difficulty)
        await set_design_patterns_finished(design_patterns_id=design_patterns_id)

        completed_at = await get_design_patterns_completed_at(
            design_patterns_id=design_patterns_id,
        )
        if completed_at is None:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="completed_at not found",
            )
        await publish_task_event(
            task_id=design_patterns_id,
            task_type="Design Patterns",
            user_login_hash=login_hash,
            task_status="Completed",
            timestamp=completed_at.isoformat(),
        )

        return task_manager_pb2.CreateResponse(
            success=True,
            message=(
                f"design_patterns executed (difficulty={request.difficulty})"
            ),
        )