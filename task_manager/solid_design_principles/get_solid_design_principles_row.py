import grpc
from grpc import aio
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
import logging
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
from ..orm_db import get_session
from .models import SOLIDDesignPrinciples


class GetSOLIDDesignPrinciplesRowHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def GetSOLIDDesignPrinciplesRow(
        self,
        request: task_manager_pb2.GetRowRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse:

        if not request.token:
            return task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse()

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError:
            return task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse()

        async with get_session() as session:
            try:
                stmt = (
                    select(
                        SOLIDDesignPrinciples.difficulty,
                        SOLIDDesignPrinciples.work_volume,
                        SOLIDDesignPrinciples.status,
                        SOLIDDesignPrinciples.created_at,
                        SOLIDDesignPrinciples.completed_at,
                    )
                    .where(
                        SOLIDDesignPrinciples.id == request.task_id,
                        SOLIDDesignPrinciples.user_id == user_id,
                    )
                )
                result = await session.execute(stmt)
                row = result.first()
            except SQLAlchemyError as exc:
                logging.error(
                    "DB error fetching solid_design_principles row %s for user %s: %s",
                    request.task_id,
                    user_id,
                    exc,
                )
                context.set_code(grpc.StatusCode.INTERNAL)
                context.set_details("database error")
                return task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse()

        if row is None:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(
                f"solid_design_principles row with id {request.task_id} not found"
            )
            return task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse()

        difficulty, work_volume, status, created_at, completed_at = row
        return task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse(
            difficulty=difficulty,
            work_volume=work_volume,
            status=status,
            created_at=created_at.isoformat(),
            completed_at=(
                completed_at.isoformat() if completed_at is not None else ""
            ),
        )