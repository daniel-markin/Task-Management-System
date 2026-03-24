import grpc
from grpc import aio
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from ..auth import get_user_id, IncorrectTokenError
import task_manager.db as db

class ReadPipelineHandler(task_manager_pb2_grpc.TaskManagerServicer):
    async def ReadPipeline(
        self,
        request: task_manager_pb2.ReadRequest,
        context: aio.ServicerContext,
    ) -> task_manager_pb2.ReadPipelineResponse:
        if not request.token:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("missing authentication token")
            return task_manager_pb2.ReadPipelineResponse()

        try:
            user_id = await get_user_id(request.token)
        except IncorrectTokenError as exc:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details(str(exc))
            return task_manager_pb2.ReadPipelineResponse()


        if db.pool is None:
            await db.init_pool()

        async with db.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT
                    id,
                    difficulty,
                    work_volume,
                    num_workers,
                    status,
                    created_at,
                    completed_at
                FROM pipeline
                WHERE user_id = $1
                ORDER BY created_at DESC
                """,
                user_id,
            )

        pipeline_rows = []
        for row in rows:
            pipeline_rows.append(
                task_manager_pb2.ReadPipelineResponse.Row(
                    id=str(row["id"]),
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
            )

        return task_manager_pb2.ReadPipelineResponse(rows=pipeline_rows)