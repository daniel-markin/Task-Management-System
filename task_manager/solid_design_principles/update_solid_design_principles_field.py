import logging
import datetime as dt
import grpc
from grpc import aio
from sqlalchemy import update, select, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.types import Enum as SAEnum
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
from ..orm_db import get_session
from .models import SOLIDDesignPrinciples, TaskStatus


class UpdateSOLIDDesignPrinciplesFieldHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def UpdateSOLIDDesignPrinciplesField(
        self,
        request: task_manager_pb2.UpdateFieldRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.UpdateFieldResponse:

        if not request.token:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message="missing authentication token",
            )

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError as exc:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message=str(exc),
            )

        if not request.task_id:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message="task_id is required",
            )
        if not request.field:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message="field name is required",
            )

        allowed_columns = {
            "difficulty":   SOLIDDesignPrinciples.difficulty,
            "work_volume": SOLIDDesignPrinciples.work_volume,
            "status":       SOLIDDesignPrinciples.status,
            "created_at":   SOLIDDesignPrinciples.created_at,
            "completed_at": SOLIDDesignPrinciples.completed_at,
        }

        column = allowed_columns.get(request.field)
        if column is None:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message=f"field '{request.field}' cannot be updated",
            )

        try:
            if isinstance(column.type, dt.datetime.__class__) or column.type.python_type is dt.datetime:
                raw = request.value
                if isinstance(raw, dt.datetime):
                    value = raw
                else:
                    value = dt.datetime.fromisoformat(str(raw))
            elif column.type.python_type is int:
                value = int(request.value)
            elif column.type.python_type is str:
                value = str(request.value)
            elif isinstance(column.type, SAEnum) or column.type.python_type is TaskStatus:
                value = request.value
            else:
                value = request.value
        except (ValueError, TypeError) as exc:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message=f"incorrect value for field '{request.field}': {exc}",
            )

        async with get_session() as session:
            try:
                stmt = (
                    update(SOLIDDesignPrinciples)
                    .where(
                        SOLIDDesignPrinciples.id == request.task_id,
                        SOLIDDesignPrinciples.user_id == user_id,
                    )
                    .values({column: value})
                )
                result = await session.execute(stmt)
                await session.commit()

                if result.rowcount == 0:
                    context.set_code(grpc.StatusCode.NOT_FOUND)
                    context.set_details(
                        f"solid_design_principles row {request.task_id} not found for this user"
                    )
                    return task_manager_pb2.UpdateFieldResponse(
                        success=False,
                        message="row not found or not owned by user",
                    )
            except SQLAlchemyError as exc:
                await session.rollback()
                logging.error(
                    "Failed to update solid_design_principles %s field %s: %s",
                    request.task_id,
                    request.field,
                    exc,
                )
                return task_manager_pb2.UpdateFieldResponse(
                    success=False,
                    message="database error while updating solid_design_principles",
                )

        return task_manager_pb2.UpdateFieldResponse(
            success=True,
            message=f"field '{request.field}' updated successfully",
        )