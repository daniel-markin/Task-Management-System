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



def make_design_patterns_row(idx: int = 1):
    return type(
        "Row",
        (),
        {
            "id": f"dp-{idx}",
            "difficulty": idx,
            "status": "RUNNING",
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": None,
        },
    )()


@pytest.fixture
def mock_grpc_stubs():
    create_resp = type(
        "CreateDesignPatternsResponse",
        (),
        {"success": True, "message": "design‑patterns created"},
    )()
    create_mock = AsyncMock(return_value=create_resp)

    read_resp = type(
        "ReadDesignPatternsResponse",
        (),
        {"rows": [make_design_patterns_row()]},
    )()
    read_mock = AsyncMock(return_value=read_resp)

    get_row_resp = type(
        "GetDesignPatternsRowResponse",
        (),
        {
            "difficulty": 2,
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
        {"success": True, "message": "design‑patterns deleted"},
    )()
    delete_mock = AsyncMock(return_value=delete_resp)

    return {
        "CreateDesignPatterns": create_mock,
        "ReadDesignPatterns": read_mock,
        "GetDesignPatternsRow": get_row_mock,
        "UpdateDesignPatternsField": update_field_mock,
        "DeleteDesignPatternsRow": delete_mock,
    }


@pytest.fixture(autouse=True)
def patch_grpc_stub(mock_grpc_stubs):
    with patch(
        "proto.task_manager.task_manager_pb2_grpc.TaskManagerStub"
    ) as StubMock:
        stub_instance = StubMock.return_value
        stub_instance.CreateDesignPatterns = mock_grpc_stubs["CreateDesignPatterns"]
        stub_instance.ReadDesignPatterns = mock_grpc_stubs["ReadDesignPatterns"]
        stub_instance.GetDesignPatternsRow = mock_grpc_stubs["GetDesignPatternsRow"]
        stub_instance.UpdateDesignPatternsField = mock_grpc_stubs[
            "UpdateDesignPatternsField"
        ]
        stub_instance.DeleteDesignPatternsRow = mock_grpc_stubs["DeleteDesignPatternsRow"]
        yield


@pytest.fixture(autouse=True)
def set_task_manager_url(app: FastAPI):
    app.state.TASK_MANAGER_URL = "grpc://dummy-task-manager:50051"
    yield


def auth_headers():
    """Cookie header containing a fake JWT."""
    return {"Cookie": "access_token=fake-jwt-token"}



@pytest.mark.asyncio
async def test_create_design_patterns_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {"task_name": "demo", "difficulty": 1}
        resp = await client.post(
            "/task-manager/create/design-patterns",
            json=payload,
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["message"] == "design‑patterns created"


@pytest.mark.asyncio
async def test_read_design_patterns_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/read/design-patterns",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "dp-1" in resp.text


@pytest.mark.asyncio
async def test_update_design_patterns_page_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/update/design-patterns",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "dp-1" in resp.text


@pytest.mark.asyncio
async def test_update_design_patterns_entity_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/update/design-patterns/dp-1",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "COMPLETED" in resp.text
    assert "dp-1" in resp.text


@pytest.mark.asyncio
async def test_update_design_patterns_entity_field_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {"value": "NEW_STATUS"}
        resp = await client.patch(
            "/task-manager/update/design-patterns/dp-1/status",
            json=payload,
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["message"] == "field updated"


@pytest.mark.asyncio
async def test_delete_design_patterns_page_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/delete/design-patterns",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "dp-1" in resp.text


@pytest.mark.asyncio
async def test_delete_design_patterns_entity_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.delete(
            "/task-manager/delete/design-patterns/dp-1",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["message"] == "design‑patterns deleted"