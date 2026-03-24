from grpc import aio
from typing import Optional
from datetime import datetime
import logging
from uuid import UUID
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select, update, func
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, get_user_login, call_get_user_login_hash
from .models import SOLIDDesignPrinciples, TaskStatus
from ..orm_db import get_session
from ..producer import publish_task_event
from .run import run_solid_design_principles

async def insert_solid_design_principles(
    difficulty: int,
    work_volume: int, 
    user_id: str,
) -> UUID:
    async with get_session() as session:
        new_row = SOLIDDesignPrinciples(
            difficulty=difficulty,
            work_volume=work_volume,
            status=TaskStatus.Created,
            user_id=UUID(user_id),
        )
        session.add(new_row)
        await session.commit()
        await session.refresh(new_row)
        return new_row.id
    

async def get_solid_design_principles_created_at(
    solid_design_principles_id: int,
) -> Optional[datetime]:
    async with get_session() as session:
        try:
            stmt = (
                select(SOLIDDesignPrinciples.created_at)
                .where(SOLIDDesignPrinciples.id == solid_design_principles_id)
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        except SQLAlchemyError as exc:
            logging.error(
                "Error fetching created_at for solid_design_principles_id %s: %s",
                solid_design_principles_id,
                exc,
            )
            raise


async def get_solid_design_principles_completed_at(
    solid_design_principles_id: int,
) -> Optional[datetime]:
    async with get_session() as session:
        try:
            stmt = (
                select(SOLIDDesignPrinciples.completed_at)
                .where(SOLIDDesignPrinciples.id == solid_design_principles_id)
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        except SQLAlchemyError as exc:
            logging.error(
                "Error fetching completed_at for solid_design_principles_id %s: %s",
                solid_design_principles_id,
                exc,
            )
            raise


async def set_solid_design_principles_finished(solid_design_principles_id: int) -> None:
    async with get_session() as session:
        try:
            stmt = (
                update(SOLIDDesignPrinciples)
                .where(SOLIDDesignPrinciples.id == solid_design_principles_id)
                .values(
                    status=TaskStatus.Completed,
                    completed_at=func.now(),
                )
            )
            await session.execute(stmt)
            await session.commit()
        except SQLAlchemyError as exc:
            logging.error(
                "Error setting solid_design_principles %s to finished: %s",
                solid_design_principles_id,
                exc,
            )
            await session.rollback()
            raise


class CreateSOLIDDesignPrinciplesHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def CreateSOLIDDesignPrinciples(
        self,
        request: task_manager_pb2.CreateSOLIDDesignPrinciplesRequest,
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
            solid_design_principles_id = await insert_solid_design_principles(
                difficulty=request.difficulty,
                work_volume=request.work_volume,
                user_id=user_id,
            )
        except Exception:
            logging.exception("Failed to insert solid_design_principles")
            return task_manager_pb2.CreateResponse(
                success=False,
                message="internal error while creating solid_design_principles",
            )

        created_at = await get_solid_design_principles_created_at(
            solid_design_principles_id=solid_design_principles_id,
        )
        if created_at is None:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="created_at not found",
            )
        await publish_task_event(
            task_id=solid_design_principles_id,
            task_type="SOLID Design Principles",
            user_login_hash=login_hash,
            task_status="Created",
            timestamp=created_at.isoformat(),
        )

        await run_solid_design_principles(difficulty=request.difficulty, work_volume=request.work_volume)
        
        await set_solid_design_principles_finished(solid_design_principles_id=solid_design_principles_id)

        completed_at = await get_solid_design_principles_completed_at(
            solid_design_principles_id=solid_design_principles_id,
        )
        if completed_at is None:
            return task_manager_pb2.CreateResponse(
                success=False,
                message="completed_at not found",
            )
        await publish_task_event(
            task_id=solid_design_principles_id,
            task_type="SOLID Design Principles",
            user_login_hash=login_hash,
            task_status="Completed",
            timestamp=completed_at.isoformat(),
        )

        return task_manager_pb2.CreateResponse(
            success=True,
            message=(
                f"solid_design_principles executed (difficulty={request.difficulty})"
            ),
        )