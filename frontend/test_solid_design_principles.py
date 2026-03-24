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


def make_solid_row(idx: int = 1):
    return type(
        "Row",
        (),
        {
            "id": f"solid-{idx}",
            "difficulty": idx,
            "work_volume": idx * 10,
            "status": "RUNNING",
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": None,
        },
    )()


@pytest.fixture
def mock_grpc_stubs():
    create_resp = type(
        "CreateSOLIDDesignPrinciplesResponse",
        (),
        {"success": True, "message": "solid design principles created"},
    )()
    create_mock = AsyncMock(return_value=create_resp)

    read_resp = type(
        "ReadSOLIDDesignPrinciplesResponse",
        (),
        {"rows": [make_solid_row()]},
    )()
    read_mock = AsyncMock(return_value=read_resp)

    get_row_resp = type(
        "GetSOLIDDesignPrinciplesRowResponse",
        (),
        {
            "difficulty": 2,
            "work_volume": 20,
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
        {"success": True, "message": "solid design principles deleted"},
    )()
    delete_mock = AsyncMock(return_value=delete_resp)

    return {
        "CreateSOLIDDesignPrinciples": create_mock,
        "ReadSOLIDDesignPrinciples": read_mock,
        "GetSOLIDDesignPrinciplesRow": get_row_mock,
        "UpdateSOLIDDesignPrinciplesField": update_field_mock,
        "DeleteSOLIDDesignPrinciplesRow": delete_mock,
    }


@pytest.fixture(autouse=True)
def patch_grpc_stub(mock_grpc_stubs):
    with patch(
        "proto.task_manager.task_manager_pb2_grpc.TaskManagerStub"
    ) as StubMock:
        stub_instance = StubMock.return_value
        stub_instance.CreateSOLIDDesignPrinciples = mock_grpc_stubs[
            "CreateSOLIDDesignPrinciples"
        ]
        stub_instance.ReadSOLIDDesignPrinciples = mock_grpc_stubs[
            "ReadSOLIDDesignPrinciples"
        ]
        stub_instance.GetSOLIDDesignPrinciplesRow = mock_grpc_stubs[
            "GetSOLIDDesignPrinciplesRow"
        ]
        stub_instance.UpdateSOLIDDesignPrinciplesField = mock_grpc_stubs[
            "UpdateSOLIDDesignPrinciplesField"
        ]
        stub_instance.DeleteSOLIDDesignPrinciplesRow = mock_grpc_stubs[
            "DeleteSOLIDDesignPrinciplesRow"
        ]
        yield


@pytest.fixture(autouse=True)
def set_task_manager_url(app: FastAPI):
    app.state.TASK_MANAGER_URL = "grpc://dummy-task-manager:50051"
    yield


def auth_headers():
    return {"Cookie": "access_token=fake-jwt-token"}


@pytest.mark.asyncio
async def test_create_solid_design_principles_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {"task_name": "demo", "difficulty": 1, "work_volume": 10}
        resp = await client.post(
            "/task-manager/create/solid-design-principles",
            json=payload,
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["message"] == "solid design principles created"


@pytest.mark.asyncio
async def test_read_solid_design_principles_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/read/solid-design-principles",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "solid-1" in resp.text


@pytest.mark.asyncio
async def test_update_solid_design_principles_page_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/update/solid-design-principles",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "solid-1" in resp.text


@pytest.mark.asyncio
async def test_update_solid_design_principles_entity_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/update/solid-design-principles/solid-1",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "COMPLETED" in resp.text
    assert "solid-1" in resp.text


@pytest.mark.asyncio
async def test_update_solid_design_principles_entity_field_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {"value": "NEW_STATUS"}
        resp = await client.patch(
            "/task-manager/update/solid-design-principles/solid-1/status",
            json=payload,
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["message"] == "field updated"


@pytest.mark.asyncio
async def test_delete_solid_design_principles_page_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/task-manager/delete/solid-design-principles",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    assert "solid-1" in resp.text


@pytest.mark.asyncio
async def test_delete_solid_design_principles_entity_success(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.delete(
            "/task-manager/delete/solid-design-principles/solid-1",
            headers=auth_headers(),
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["message"] == "solid design principles deleted"