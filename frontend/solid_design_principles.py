from fastapi import APIRouter, Request, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse
import grpc.aio
import logging
from proto.task_manager import task_manager_pb2, task_manager_pb2_grpc
from pydantic import BaseModel
from .utils import templates

solid_design_principles_router = APIRouter()

class SOLIDDesignPrinciplesCreate(BaseModel):
    task_name: str
    difficulty: int
    work_volume: int


@solid_design_principles_router.post("/task-manager/create/solid-design-principles")
async def create_solid_design_principles(request: Request, task: SOLIDDesignPrinciplesCreate):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )

    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        tm_req = task_manager_pb2.CreateSOLIDDesignPrinciplesRequest(
            token=token,
            difficulty=task.difficulty,
            work_volume=task.work_volume,
        )
        tm_resp = await stub.CreateSOLIDDesignPrinciples(tm_req)

    return {
        "status": "ok" if tm_resp.success else "error",
        "message": tm_resp.message,
    }

@solid_design_principles_router.get("/task-manager/read/solid-design-principles", response_class=HTMLResponse)
async def read_solid_design_principles(request: Request):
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
            read_resp: task_manager_pb2.ReadSOLIDDesignPrinciplesResponse = await stub.ReadSOLIDDesignPrinciples(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadSOLIDDesignPrinciples failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read solid_design_principles from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "work_volume": row.work_volume,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "solid_design_principles_read.html",
        {
            "request": request,
            "solid_design_principles_rows": rows,
        },
    )


@solid_design_principles_router.get("/task-manager/update/solid-design-principles", response_class=HTMLResponse)
async def update_solid_design_principles(request: Request):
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
            read_resp: task_manager_pb2.ReadSOLIDDesignPrinciplesResponse = await stub.ReadSOLIDDesignPrinciples(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadSOLIDDesignPrinciples failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read solid_design_principles from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "work_volume": row.work_volume,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "solid_design_principles_update.html",
        {
            "request": request,
            "solid_design_principles_rows": rows,
        },
    )


@solid_design_principles_router.get(
    "/task-manager/update/solid-design-principles/{solid_design_principles_id}",
    response_class=HTMLResponse,
)
async def update_solid_design_principles_entity(request: Request, solid_design_principles_id: str):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )
    
    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)

        try:
            grpc_req = task_manager_pb2.GetRowRequest(task_id=solid_design_principles_id, token=token)
            grpc_resp: task_manager_pb2.GetSOLIDDesignPrinciplesRowResponse = await stub.GetSOLIDDesignPrinciplesRow(
                grpc_req
            )
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.GetSOLIDDesignPrinciplesRow failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to retrieve solid_design_principles row",
            ) from exc
        

    row_data = {
        "id": solid_design_principles_id,
        "difficulty": grpc_resp.difficulty,
        "work_volume": grpc_resp.work_volume,
        "status": grpc_resp.status,
        "created_at": grpc_resp.created_at,
        "completed_at": grpc_resp.completed_at,
    }

    return templates.TemplateResponse(
        "solid_design_principles_update_id.html",
        {
            "request": request,
            "task_id": solid_design_principles_id,
            "task_row": row_data,
        },
    )


@solid_design_principles_router.patch(
    "/task-manager/update/solid-design-principles/{solid_design_principles_id}/{field}",
    response_class=JSONResponse,
)
async def update_solid_design_principles_entity_field(
    request: Request,
    solid_design_principles_id: str,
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
        task_id=solid_design_principles_id,
        field=field,
        value=str(new_value),
    )


    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        try:
            grpc_resp: task_manager_pb2.UpdateFieldResponse = (
                await stub.UpdateSOLIDDesignPrinciplesField(grpc_req)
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


@solid_design_principles_router.get("/task-manager/delete/solid-design-principles", response_class=HTMLResponse)
async def delete_solid_design_principles(request: Request):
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
            read_resp: task_manager_pb2.ReadSOLIDDesignPrinciplesResponse = await stub.ReadSOLIDDesignPrinciples(read_req)
        except grpc.RpcError as exc:
            logging.warning(
                "TaskManager.ReadSOLIDDesignPrinciples failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to read solid_design_principles from task‑manager",
            ) from exc
        

    rows = [
        {
            "id": row.id,
            "difficulty": row.difficulty,
            "work_volume": row.work_volume,
            "status": row.status,
            "created_at": row.created_at,
            "completed_at": row.completed_at,
        }
        for row in read_resp.rows
    ]
    
    return templates.TemplateResponse(
        "solid_design_principles_delete.html",
        {
            "request": request,
            "solid_design_principles_rows": rows,
        },
    )


@solid_design_principles_router.delete(
    "/task-manager/delete/solid-design-principles/{solid_design_principles_id}",
    response_class=JSONResponse,
)
async def delete_solid_design_principles_entity(
    request: Request,
    solid_design_principles_id: str,
):

    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token",
        )


    grpc_req = task_manager_pb2.DeleteRowRequest(
        token=token,
        task_id=solid_design_principles_id,
    )

    async with grpc.aio.insecure_channel(request.app.state.TASK_MANAGER_URL) as channel:
        stub = task_manager_pb2_grpc.TaskManagerStub(channel)
        try:
            grpc_resp: task_manager_pb2.DeleteRowResponse = (
                await stub.DeleteSOLIDDesignPrinciplesRow(grpc_req)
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
                    detail=exc.details() or "SOLID Design Principles not found",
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