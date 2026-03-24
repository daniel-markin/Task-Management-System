import grpc
from grpc import aio
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
import task_manager.db as db

class DeletePipelineRowHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def DeletePipelineRow(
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


        if db.pool is None:
            await db.init_pool()

        async with db.pool.acquire() as conn:
            result = await conn.execute(
                """
                DELETE FROM pipeline
                WHERE id = $1 AND user_id = $2
                """,
                request.task_id,
                user_id,
            )

            deleted_cnt = int(result.split()[-1])

        if deleted_cnt == 0:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(
                f"pipeline with id {request.task_id} not found for this user"
            )
            return task_manager_pb2.DeleteRowResponse(
                success=False,
                message="pipeline not found",
            )

        return task_manager_pb2.DeleteRowResponse(
            success=True,
            message=f"pipeline {request.task_id} deleted",
        )