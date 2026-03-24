import grpc
from grpc import aio
import logging
from sqlalchemy import delete
from sqlalchemy.exc import SQLAlchemyError

from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
from ..orm_db import get_session
from .models import SOLIDDesignPrinciples


class DeleteSOLIDDesignPrinciplesRowHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def DeleteSOLIDDesignPrinciplesRow(
        self,
        request: task_manager_pb2.DeleteRowRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.DeleteRowResponse:

        if not request.token:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("missing authentication token")
            return task_manager_pb2.DeleteRowResponse(
                success=False,
                message="authentication required",
            )

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError as exc:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details(str(exc))
            return task_manager_pb2.DeleteRowResponse(
                success=False,
                message="invalid authentication token",
            )

        async with get_session() as session:
            try:
                stmt = (
                    delete(SOLIDDesignPrinciples)
                    .where(
                        SOLIDDesignPrinciples.id == request.task_id,
                        SOLIDDesignPrinciples.user_id == user_id,
                    )
                    .returning(SOLIDDesignPrinciples.id)
                )
                result = await session.execute(stmt)
                deleted_ids = result.scalars().all()
                await session.commit()
            except SQLAlchemyError as exc:
                await session.rollback()
                logging.error(
                    "Error deleting solid_design_principles %s for user %s: %s",
                    request.task_id,
                    user_id,
                    exc,
                )
                context.set_code(grpc.StatusCode.INTERNAL)
                context.set_details("database error")
                return task_manager_pb2.DeleteRowResponse(
                    success=False,
                    message="internal server error",
                )

        if not deleted_ids:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(
                f"solid_design_principles row with id {request.task_id} not found for this user"
            )
            return task_manager_pb2.DeleteRowResponse(
                success=False,
                message="solid_design_principles row not found",
            )

        return task_manager_pb2.DeleteRowResponse(
            success=True,
            message=f"solid_design_principles row {request.task_id} deleted",
        )