import grpc
from grpc import aio
import logging
from sqlalchemy import select, desc
from sqlalchemy.exc import SQLAlchemyError

from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
from ..orm_db import get_session
from .models import SOLIDDesignPrinciples


class ReadSOLIDDesignPrinciplesHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def ReadSOLIDDesignPrinciples(
        self,
        request: task_manager_pb2.ReadRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.ReadSOLIDDesignPrinciplesResponse:

        if not request.token:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("missing authentication token")
            return task_manager_pb2.ReadSOLIDDesignPrinciplesResponse()

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError as exc:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details(str(exc))
            return task_manager_pb2.ReadSOLIDDesignPrinciplesResponse()

        async with get_session() as session:
            try:
                stmt = (
                    select(
                        SOLIDDesignPrinciples.id,
                        SOLIDDesignPrinciples.difficulty,
                        SOLIDDesignPrinciples.work_volume,
                        SOLIDDesignPrinciples.status,
                        SOLIDDesignPrinciples.created_at,
                        SOLIDDesignPrinciples.completed_at,
                    )
                    .where(SOLIDDesignPrinciples.user_id == user_id)
                    .order_by(desc(SOLIDDesignPrinciples.created_at))
                )
                result = await session.execute(stmt)
                rows = result.all()
            except SQLAlchemyError as exc:
                logging.error(
                    "DB error reading solid_design_principles for user %s: %s",
                    user_id,
                    exc,
                )
                context.set_code(grpc.StatusCode.INTERNAL)
                context.set_details("database error")
                return task_manager_pb2.ReadSOLIDDesignPrinciplesResponse()

        pb_rows = []
        for dp_id, difficulty, work_volume, status, created_at, completed_at in rows:
            pb_rows.append(
                task_manager_pb2.ReadSOLIDDesignPrinciplesResponse.Row(
                    id=str(dp_id),
                    difficulty=difficulty,
                    work_volume=work_volume,
                    status=status,
                    created_at=created_at.isoformat(),
                    completed_at=(
                        completed_at.isoformat() if completed_at is not None else ""
                    ),
                )
            )

        return task_manager_pb2.ReadSOLIDDesignPrinciplesResponse(rows=pb_rows)