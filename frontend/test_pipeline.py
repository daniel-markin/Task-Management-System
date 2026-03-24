from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport


@pytest.fixture
def app() -> FastAPI:
    from frontend.main import app as fastapi_app
    return fastapi_app


@pytest.fixture(autouse=True)
def mock_auth_stub():
    from frontend import main as main_mod

    fake_resp = MagicMock()
    fake_resp.valid = True

    check_mock = AsyncMock(return_value=fake_resp)

    stub = MagicMock()
    stub.Check = check_mock

    main_mod.auth_stub = stub
    yield


def make_pipeline_row(idx: int = 1):
    return type(
        "Row",
        (),
        {
            "id": f"pipeline-{idx}",
            "difficulty": idx,
            "work_volume": idx * 10,
            "num_workers": idx,
            "status": "RUNNING",
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": None,
        },
    )()


@pytest.fixture
def mock_grpc_stubs():
    create_resp = type(
        "CreatePipelineResponse",
        (),
        {"success": True, "message": "pipeline created"},
    )()
    create_mock = AsyncMock(return_value=create_resp)

    read_resp = type(
        "ReadPipelineResponse",
        (),
        {"rows": [make_pipeline_row()]},
    )()
    read_mock = AsyncMock(return_value=read_resp)

    get_row_resp = type(
        "GetPipelineRowResponse",
        (),
        {
            "difficulty": 2,
            "work_volume": 20,
            "num_workers": 2,
            "status": "COMPLETED",
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
        },
    )()
    get_row_mock = AsyncMock(return_value=get_row_resp)

    update_field_resp = type(
        "UpdateFieldResponse",
        (),
        {"success": True, "message": "field updated"},
    )()
    update_field_mock = AsyncMock(return_value=update_field_resp)

    delete_resp = type(
        "DeleteRowResponse",
        (),
        {"success": True, "message": "pipeline deleted"},
    )()
    delete_mock = AsyncMock(return_value=delete_resp)

    return {
        "CreatePipeline": create_mock,
        "ReadPipeline": read_mock,
        "GetPipelineRow": get_row_mock,
        "UpdatePipelineField": update_field_mock,
        "DeletePipelineRow": delete_mock,
    }


@pytest.fixture(autouse=True)
def patch_grpc_stub(mock_grpc_stubs):
    with patch(
        "proto.task_manager.task_manager_pb2_grpc.TaskManagerStub"
    ) as StubMock:
        stub_instance = StubMock.return_value
        stub_instance.CreatePipeline = mock_grpc_stubs["CreatePipeline"]
        stub_instance.ReadPipeline = mock_grpc_stubs["ReadPipeline"]
        stub_instance.GetPipelineRow = mock_grpc_stubs["GetPipelineRow"]
        stub_instance.UpdatePipelineField = mock_grpc_stubs["UpdatePipelineField"]
        stub_instance.DeletePipelineRow = mock_grpc_stubs["DeletePipelineRow"]
        yield


@pytest.fixture(autouse=True)
def set_task_manager_url(app: FastAPI):
    app.state.TASK_MANAGER_URL = "grpc://dummy-task-manager:50051"
    yield


def auth_headers():
    return {"Cookie": "access_token=fake-jwt-token"}


@pytest.mark.asyncio
async def test_create_pipeline_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "task_name": "demo",
            "difficulty": 1,
            "work_volume": 10,
            "workers": 2,
        }
        resp = await client.post(
            "/task-manager/create/pipeline",
            json=payload,
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["message"] == "pipeline created"


@pytest.mark.asyncio
async def test_read_pipelines_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/read/pipeline",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "pipeline-1" in resp.text


@pytest.mark.asyncio
async def test_update_pipelines_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/update/pipeline",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "pipeline-1" in resp.text


@pytest.mark.asyncio
async def test_update_pipeline_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/update/pipeline/pipeline-1",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "COMPLETED" in resp.text
    assert "pipeline-1" in resp.text


@pytest.mark.asyncio
async def test_update_pipeline_field_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {"value": "NEW_STATUS"}
        resp = await client.patch(
            "/task-manager/update/pipeline/pipeline-1/status",
            json=payload,
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["message"] == "field updated"


@pytest.mark.asyncio
async def test_delete_pipelines_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/delete/pipeline",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "pipeline-1" in resp.text


@pytest.mark.asyncio
async def test_delete_pipeline_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.delete(
            "/task-manager/delete/pipeline/pipeline-1",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["message"] == "pipeline deleted"