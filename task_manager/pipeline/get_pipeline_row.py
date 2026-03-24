import grpc
from grpc import aio
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
import task_manager.db as db

class GetPipelineRowHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def GetPipelineRow(
        self,
        request: task_manager_pb2.GetRowRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.GetPipelineRowResponse:

        if not request.token:
            return task_manager_pb2.GetPipelineRowResponse()

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError as exc:
            return task_manager_pb2.GetPipelineRowResponse()
        

        if db.pool is None:
            await db.init_pool()


        async with db.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT
                    difficulty,
                    work_volume,
                    num_workers,
                    status,
                    created_at,
                    completed_at
                FROM pipeline
                WHERE id = $1 AND user_id = $2
                """,
                request.task_id,  
                user_id,
            )


        if row is None:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"pipeline with id {request.id} not found")
            return task_manager_pb2.GetPipelineRowResponse()


        return task_manager_pb2.GetPipelineRowResponse(
            difficulty=row["difficulty"],
            work_volume=row["work_volume"],
            num_workers=row["num_workers"],
            status=row["status"],
            created_at=row["created_at"].isoformat(),
            completed_at=(
                row["completed_at"].isoformat()
                if row["completed_at"] is not None
                else ""
            ),
        )