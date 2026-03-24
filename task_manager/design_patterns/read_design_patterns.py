import grpc
from grpc import aio
import logging
from sqlalchemy import select, desc
from sqlalchemy.exc import SQLAlchemyError

from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
from ..orm_db import get_session
from .models import DesignPatterns


class ReadDesignPatternsHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def ReadDesignPatterns(
        self,
        request: task_manager_pb2.ReadRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.ReadDesignPatternsResponse:

        if not request.token:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("missing authentication token")
            return task_manager_pb2.ReadDesignPatternsResponse()

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError as exc:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details(str(exc))
            return task_manager_pb2.ReadDesignPatternsResponse()


        async with get_session() as session:
            try:
                stmt = (
                    select(
                        DesignPatterns.id,
                        DesignPatterns.difficulty,
                        DesignPatterns.status,
                        DesignPatterns.created_at,
                        DesignPatterns.completed_at,
                    )
                    .where(DesignPatterns.user_id == user_id)
                    .order_by(desc(DesignPatterns.created_at))
                )
                result = await session.execute(stmt)
                rows = result.all()
            except SQLAlchemyError as exc:
                logging.error(
                    "DB error reading design_patterns for user %s: %s",
                    user_id,
                    exc,
                )
                context.set_code(grpc.StatusCode.INTERNAL)
                context.set_details("database error")
                return task_manager_pb2.ReadDesignPatternsResponse()

        pb_rows = []
        for dp_id, difficulty, status, created_at, completed_at in rows:
            pb_rows.append(
                task_manager_pb2.ReadDesignPatternsResponse.Row(
                    id=str(dp_id),
                    difficulty=difficulty,
                    status=status,
                    created_at=created_at.isoformat(),
                    completed_at=(
                        completed_at.isoformat() if completed_at is not None else ""
                    ),
                )
            )

        return task_manager_pb2.ReadDesignPatternsResponse(rows=pb_rows)