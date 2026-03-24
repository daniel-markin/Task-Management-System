from fastapi import APIRouter, Request, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse
import grpc.aio
import logging
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from pydantic import BaseModel
from .utils import templates

pipeline_router = APIRouter()

class PipelineCreate(BaseModel):
    task_name: str
    difficulty: int
    work_volume: int
    workers: int


@pipeline_router.post("/task-manager/create/pipeline")
async def create_pipeline(request: Request, task: PipelineCreate):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )

    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        tm_req = task_manager_pb2.CreatePipelineRequest(
            token=token,
            difficulty=task.difficulty,
            work_volume=task.work_volume,
            workers=task.workers,
        )
        tm_resp = await stub.CreatePipeline(tm_req)

    return {
        "status": "ok" if tm_resp.success else "error",
        "message": tm_resp.message,
    }


@pipeline_router.get("/task-manager/read/pipeline", response_class=HTMLResponse)
async def read_pipelines(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )
    
    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        read_req = task_manager_pb2.ReadRequest(token=token)

        try:
            read_resp: task_manager_pb2.ReadPipelineResponse = await stub.ReadPipeline(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadPipeline failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read pipeline from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "work_volume": row.work_volume,
            "num_workers": row.num_workers,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "pipeline_read.html",
        {
            "request": request,
            "pipeline_rows": rows,
        },
    )


@pipeline_router.get("/task-manager/update/pipeline", response_class=HTMLResponse)
async def update_pipelines(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )
    
    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        read_req = task_manager_pb2.ReadRequest(token=token)

        try:
            read_resp: task_manager_pb2.ReadPipelineResponse = await stub.ReadPipeline(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadPipeline failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read pipeline from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "work_volume": row.work_volume,
            "num_workers": row.num_workers,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "pipeline_update.html",
        {
            "request": request,
            "pipeline_rows": rows,
        },
    )


@pipeline_router.get(
    "/task-manager/update/pipeline/{pipeline_id}",
    response_class=HTMLResponse,
)
async def update_pipeline(request: Request, pipeline_id: str):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )
    
    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)

        try:
            grpc_req = task_manager_pb2.GetRowRequest(task_id=pipeline_id, token=token)
            grpc_resp: task_manager_pb2.GetPipelineRowResponse = await stub.GetPipelineRow(
                grpc_req
            )
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.GetPipelineRow failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to retrieve pipeline row",
            ) from exc
        

    row_data = {
        "id": pipeline_id,
        "difficulty": grpc_resp.difficulty,
        "work_volume": grpc_resp.work_volume,
        "num_workers": grpc_resp.num_workers,
        "status": grpc_resp.status,
        "created_at": grpc_resp.created_at,
        "completed_at": grpc_resp.completed_at,
    }

    return templates.TemplateResponse(
        "pipeline_update_id.html",
        {
            "request": request,
            "task_id": pipeline_id,
            "task_row": row_data,
        },
    )


@pipeline_router.patch(
    "/task-manager/update/pipeline/{pipeline_id}/{field}",
    response_class=JSONResponse,
)
async def update_pipeline_field(
    request: Request,
    pipeline_id: str,
    field: str,
):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )

    try:
        payload = await request.json()
        new_value = payload["value"]
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Invalid JSON payload – expected {"value": ...}',
        )

    grpc_req = task_manager_pb2.UpdateFieldRequest(
        token=token,
        task_id=pipeline_id,
        field=field,
        value=str(new_value),
    )


    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        try:
            grpc_resp: task_manager_pb2.UpdateFieldResponse = (
                await stub.UpdatePipelineField(grpc_req)
            )
        except grpc.RpcError as exc:
            if exc.code() == grpc.StatusCode.UNAUTHENTICATED:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token is not valid",
                )
            if exc.code() == grpc.StatusCode.INVALID_ARGUMENT:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=exc.details(),
                )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Task‑manager service error",
            ) from exc

    return JSONResponse(
        {
            "success": grpc_resp.success,
            "message": grpc_resp.message,
        },
        status_code=(
            status.HTTP_200_OK if grpc_resp.success else status.HTTP_400_BAD_REQUEST
        ),
    )


@pipeline_router.get("/task-manager/delete/pipeline", response_class=HTMLResponse)
async def delete_pipelines(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )
    
    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        read_req = task_manager_pb2.ReadRequest(token=token)

        try:
            read_resp: task_manager_pb2.ReadPipelineResponse = await stub.ReadPipeline(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadPipeline failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read pipeline from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "work_volume": row.work_volume,
            "num_workers": row.num_workers,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "pipeline_delete.html",
        {
            "request": request,
            "pipeline_rows": rows,
        },
    )


@pipeline_router.delete(
    "/task-manager/delete/pipeline/{pipeline_id}",
    response_class=JSONResponse,
)
async def delete_pipeline(
    request: Request,
    pipeline_id: str,
):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )


    grpc_req = task_manager_pb2.DeleteRowRequest(
        token=token,
        task_id=pipeline_id,
    )

    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        try:
            grpc_resp: task_manager_pb2.DeleteRowResponse = (
                await stub.DeletePipelineRow(grpc_req)
            )
        except grpc.RpcError as exc:
            if exc.code() == grpc.StatusCode.UNAUTHENTICATED:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token is incorrect or expired",
                )
            if exc.code() == grpc.StatusCode.NOT_FOUND:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=exc.details() or "Pipeline not found",
                )

            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=exc.details() or "Task‑manager service error",
            ) from exc


    return JSONResponse(
        {
            "success": grpc_resp.success,
            "message": grpc_resp.message,
        },
        status_code=status.HTTP_200_OK if grpc_resp.success else status.HTTP_400_BAD_REQUEST,
    )