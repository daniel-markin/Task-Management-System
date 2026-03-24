from fastapi import APIRouter, Request, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse
import grpc.aio
import logging
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from pydantic import BaseModel
from .utils import templates

design_patterns_router = APIRouter()

class DesignPatternsCreate(BaseModel):
    task_name: str
    difficulty: int


@design_patterns_router.post("/task-manager/create/design-patterns")
async def create_design_patterns(request: Request, task: DesignPatternsCreate):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )

    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        tm_req = task_manager_pb2.CreateDesignPatternsRequest(
            token=token,
            difficulty=task.difficulty,
        )
        tm_resp = await stub.CreateDesignPatterns(tm_req)

    return {
        "status": "ok" if tm_resp.success else "error",
        "message": tm_resp.message,
    }


@design_patterns_router.get("/task-manager/read/design-patterns", response_class=HTMLResponse)
async def read_design_patterns(request: Request):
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
            read_resp: task_manager_pb2.ReadDesignPatternsResponse = await stub.ReadDesignPatterns(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadDesignPatterns failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read design_patterns from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "design_patterns_read.html",
        {
            "request": request,
            "design_patterns_rows": rows,
        },
    )

@design_patterns_router.get("/task-manager/update/design-patterns", response_class=HTMLResponse)
async def update_design_patterns(request: Request):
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
            read_resp: task_manager_pb2.ReadDesignPatternsResponse = await stub.ReadDesignPatterns(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadDesignPatterns failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read design-patterns from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "design_patterns_update.html",
        {
            "request": request,
            "design_patterns_rows": rows,
        },
    )


@design_patterns_router.get(
    "/task-manager/update/design-patterns/{design_patterns_id}",
    response_class=HTMLResponse,
)
async def update_design_patterns_entity(request: Request, design_patterns_id: str):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )
    
    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)

        try:
            grpc_req = task_manager_pb2.GetRowRequest(task_id=design_patterns_id, token=token)
            grpc_resp: task_manager_pb2.GetDesignPatternsRowResponse = await stub.GetDesignPatternsRow(
                grpc_req
            )
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.GetDesignPatternsRow failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to retrieve design_patterns row",
            ) from exc
        

    row_data = {
        "id": design_patterns_id,
        "difficulty": grpc_resp.difficulty,
        "status": grpc_resp.status,
        "created_at": grpc_resp.created_at,
        "completed_at": grpc_resp.completed_at,
    }

    return templates.TemplateResponse(
        "design_patterns_update_id.html",
        {
            "request": request,
            "task_id": design_patterns_id,
            "task_row": row_data,
        },
    )


@design_patterns_router.patch(
    "/task-manager/update/design-patterns/{design_patterns_id}/{field}",
    response_class=JSONResponse,
)
async def update_design_patterns_entity_field(
    request: Request,
    design_patterns_id: str,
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
            detail='Incorrect JSON payload – expected {"value": ...}',
        )


    grpc_req = task_manager_pb2.UpdateFieldRequest(
        token=token,
        task_id=design_patterns_id,
        field=field,
        value=str(new_value),
    )

    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        try:
            grpc_resp: task_manager_pb2.UpdateFieldResponse = (
                await stub.UpdateDesignPatternsField(grpc_req)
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


@design_patterns_router.get("/task-manager/delete/design-patterns", response_class=HTMLResponse)
async def delete_design_patterns(request: Request):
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
            read_resp: task_manager_pb2.ReadDesignPatternsResponse = await stub.ReadDesignPatterns(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadDesignPatterns failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read design-patterns from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "design_patterns_delete.html",
        {
            "request": request,
            "design_patterns_rows": rows,
        },
    )


@design_patterns_router.delete(
    "/task-manager/delete/design-patterns/{design_patterns_id}",
    response_class=JSONResponse,
)
async def delete_design_patterns_entity(
    request: Request,
    design_patterns_id: str,
):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )


    grpc_req = task_manager_pb2.DeleteRowRequest(
        token=token,
        task_id=design_patterns_id,
    )


    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        try:
            grpc_resp: task_manager_pb2.DeleteRowResponse = (
                await stub.DeleteDesignPatternsRow(grpc_req)
            )
        except grpc.RpcError as exc:
            if exc.code() == grpc.StatusCode.UNAUTHENTICATED:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired token",
                )
            if exc.code() == grpc.StatusCode.NOT_FOUND:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=exc.details() or "Design Patterns row not found",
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