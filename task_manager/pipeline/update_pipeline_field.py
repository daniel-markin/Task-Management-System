from grpc import aio
import datetime as dt
import asyncpg
import logging
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
import task_manager.db as db

class UpdatePipelineFieldHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def UpdatePipelineField(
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


        allowed_fields = {
            "difficulty":   "INTEGER",
            "work_volume":  "INTEGER",
            "num_workers":  "INTEGER",
            "status":       "pipeline_status",
            "created_at":   "TIMESTAMPTZ",
            "completed_at": "TIMESTAMPTZ",
        }

        field_type = allowed_fields.get(request.field)
        if field_type is None:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message=f"field '{request.field}' cannot be updated",
            )


        try:
            if field_type == "INTEGER":
                value = int(request.value)
            elif field_type == "TIMESTAMPTZ":
                raw = request.value
                if isinstance(raw, dt.datetime):
                    value = raw
                else:
                    try:
                        value = dt.datetime.fromisoformat(str(raw))
                    except ValueError as exc:
                        raise ValueError(
                            f"invalid datetime format for field '{request.field}': {raw}"
                        ) from exc
            else:
                value = request.value
        except (ValueError, TypeError) as exc:
            return task_manager_pb2.UpdateFieldResponse(
                success=False,
                message=f"invalid value for field '{request.field}': {exc}",
            )


        if db.pool is None:
            await db.init_pool()

        async with db.pool.acquire() as conn:
            try:
                await conn.execute(
                    f"""
                    UPDATE pipeline
                    SET {request.field} = $1
                    WHERE id = $2 AND user_id = $3
                    """,
                    value,
                    request.task_id,
                    user_id,
                )
            except asyncpg.PostgresError as exc:
                logging.error(
                    "Failed to update pipeline %s field %s: %s",
                    request.task_id,
                    request.field,
                    exc,
                )
                return task_manager_pb2.UpdateFieldResponse(
                    success=False,
                    message="database error while updating pipeline",
                )

        return task_manager_pb2.UpdateFieldResponse(
            success=True,
            message=f"field '{request.field}' updated successfully",
        )