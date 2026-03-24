import os
import logging
import asyncio
from datetime import datetime, timezone, timedelta
import grpc
import redis.asyncio as redis
from fastapi import FastAPI, Request, HTTPException, status, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from .utils import templates, STATIC_DIR
from proto.auth_gateway import auth_pb2, auth_pb2_grpc
from .pipeline import pipeline_router
from .design_patterns import design_patterns_router
from .solid_design_principles  import solid_design_principles_router

import sys
print(sys.path)

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
AUTH_GATEWAY_URL = os.getenv("AUTH_GATEWAY_URL", "auth-gateway:50051")
TASK_MANAGER_URL = os.getenv("TASK_MANAGER_URL", "task-manager:50051")


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


grpc_channel: grpc.aio.Channel | None = None
redis_client: redis.Redis | None = None
auth_stub: auth_pb2_grpc.AuthServiceStub | None = None


def set_jwt_cookie(
    response: Response,
    token: str,
    *,
    cookie_name: str = "access_token",
    max_age: int = 3600,
    httponly: bool = True,
    secure: bool = False,
    samesite: str = "strict",
) -> None:
    expires = datetime.now(timezone.utc) + timedelta(seconds=max_age)
    response.set_cookie(
        key=cookie_name,
        value=token,
        max_age=max_age,
        expires=expires,
        path="/",
        httponly=httponly,
        secure=secure,
        samesite=samesite,
    )


async def get_user_login(token: str) -> str:
    async with grpc.aio.insecure_channel(AUTH_GATEWAY_URL) as channel:
        stub = auth_pb2_grpc.AuthServiceStub(channel)
        try:
            resp = await stub.GetUserLogin(
                auth_pb2.GetUserLoginRequest(token=token)
            )
            return resp.login
        except grpc.RpcError as exc:
            logging.warning(
                "AuthGateway GetUserLogin failed – %s: %s",
                exc.code(),
                exc.details(),
            )
            raise RuntimeError("authentication token is not valid") from exc
        except Exception:
            logging.exception("Unexpected error while calling AuthGateway")
            raise RuntimeError("authentication service unavailable") from None


async def lifespan(app: FastAPI):
    global grpc_channel, redis_client, auth_stub

    grpc_channel = grpc.aio.insecure_channel(TASK_MANAGER_URL)
    await grpc_channel.channel_ready()
    logging.info("gRPC channel to task‑manager ready")

    try:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.ping()
        logging.info("Redis connection established")
    except Exception as e:
        logging.error("Redis connection failed: %s", e)
        raise

    auth_stub = auth_pb2_grpc.AuthServiceStub(
        grpc.aio.insecure_channel(AUTH_GATEWAY_URL)
    )
    logging.info("Auth stub ready")

    app.state.TASK_MANAGER_URL = TASK_MANAGER_URL
    yield

    if grpc_channel:
        await grpc_channel.close()
        logging.info("gRPC channel closed")
    if redis_client:
        await redis_client.close()
        logging.info("Redis connection closed")


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(pipeline_router)
app.include_router(design_patterns_router)
app.include_router(solid_design_principles_router)


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    public_paths = ("/sign-up", "/sign-in", "/static", "/ws", "/health")
    if any(request.url.path.startswith(p) for p in public_paths):
        return await call_next(request)

    token = request.cookies.get("access_token")
    if not token:
        return JSONResponse(
            {"detail": "Unauthenticated – please sign in"},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        resp = await auth_stub.Check(auth_pb2.CheckRequest(token=token))
        if not resp.valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is not valid",
            )
    except grpc.RpcError:
        return JSONResponse(
            {"detail": "Authentication service unavailable"},
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        logging.exception("Unexpected error in auth middleware")
        return JSONResponse(
            {"detail": "Internal authentication error"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return await call_next(request)


@app.get("/sign-up", response_class=HTMLResponse)
async def get_sign_up(request: Request):
    return templates.TemplateResponse("sign_up.html", {"request": request})


@app.post("/sign-up")
async def post_sign_up(
    name: str = Form(),
    login: str = Form(),
    password: str = Form(),
):
    try:
        resp = await auth_stub.SignUp(
            auth_pb2.SignUpRequest(name=name, login=login, password=password)
        )
    except grpc.RpcError as e:
        raise HTTPException(status_code=400, detail=e.details())

    response = JSONResponse(
        {"access_token": resp.access_token, "token_type": resp.token_type}
    )
    set_jwt_cookie(response, resp.access_token, secure=False)
    return response


@app.get("/sign-in", response_class=HTMLResponse)
async def get_sign_in(request: Request):
    return templates.TemplateResponse("sign_in.html", {"request": request})


@app.post("/sign-in")
async def post_sign_in(
    login: str = Form(),
    password: str = Form(),
):
    try:
        resp = await auth_stub.SignIn(
            auth_pb2.SignInRequest(login=login, password=password)
        )
    except grpc.RpcError as e:
        raise HTTPException(status_code=401, detail=e.details())

    response = JSONResponse(
        {"access_token": resp.access_token, "token_type": resp.token_type}
    )
    set_jwt_cookie(response, resp.access_token, secure=False)
    return response


@app.get("/health")
async def health():
    try:
        await grpc_channel.channel_ready()
        return {"status": "ok"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/task-manager", response_class=HTMLResponse)
async def get_task_manager(request: Request):
    return templates.TemplateResponse("task_manager.html", {"request": request})


@app.get("/task-manager/create", response_class=HTMLResponse)
async def get_task_manager_create(request: Request):
    return templates.TemplateResponse("task_manager_create.html", {"request": request})


@app.get("/task-manager/read", response_class=HTMLResponse)
async def get_task_manager_create(request: Request):
    return templates.TemplateResponse("task_manager_read.html", {"request": request})


@app.get("/task-manager/update", response_class=HTMLResponse)
async def get_task_manager_update(request: Request):
    return templates.TemplateResponse("task_manager_update.html", {"request": request})


@app.get("/task-manager/delete", response_class=HTMLResponse)
async def get_task_manager_delete(request: Request):
    return templates.TemplateResponse("task_manager_delete.html", {"request": request})


async def _call_get_user_login_hash(login: str) -> str:
    address = AUTH_GATEWAY_URL

    try:
        async with grpc.aio.insecure_channel(address) as channel:
            stub = auth_pb2_grpc.AuthServiceStub(channel)

            resp = await stub.GetUserLoginHash(
                auth_pb2.GetUserLoginHashRequest(login=login)
            )
            return resp.login_hash

    except grpc.RpcError as exc:
        logging.warning(
            "AuthGateway GetUserLoginHash failed – %s: %s",
            exc.code(),
            exc.details(),
        )
        raise RuntimeError("failed to obtain login hash") from exc

    except Exception:
        logging.exception("Unexpected error while calling AuthGateway GetUserLoginHash")
        raise RuntimeError("authentication service unavailable") from None


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()

    token = ws.cookies.get("access_token")
    if not token:
        await ws.close(code=1008, reason="Missing access token")
        return

    try:
        login = await get_user_login(token)
    except Exception as exc:
        await ws.close(code=1008, reason=str(exc))
        return

    try:
        login_hash = await _call_get_user_login_hash(login)
        logging.info(
            "Получен login='%s', Argon2‑hash (from AuthGateway)='%s'",
            login,
            login_hash,
        )
    except RuntimeError as exc:
        logging.exception("Failed to obtain login hash")
        await ws.close(code=1011, reason=str(exc))
        return


    if redis_client is None:
        await ws.close(code=1011, reason="Redis client not ready")
        logging.error("WebSocket aborted – redis_client is None")
        return

    channel_name = f"user:{login_hash}:ws"
    try:
        pubsub = redis_client.pubsub()
        await pubsub.subscribe(channel_name)
        logging.info(
            "WebSocket subscribed to %s (login=%s)", channel_name, login
        )
    except Exception as e:
        logging.error("Redis subscription failed: %s", e)
        await ws.close(code=1011, reason="Redis subscription error")
        return

    try:
        while True:
            msg = await pubsub.get_message(
                ignore_subscribe_messages=True, timeout=1.0
            )
            if msg:
                await ws.send_text(msg["data"])

            try:
                await asyncio.wait_for(ws.receive_text(), timeout=0.1)
            except asyncio.TimeoutError:
                pass
    except WebSocketDisconnect:
        logging.info("WebSocket disconnected for %s", login)
    finally:
        await pubsub.unsubscribe(channel_name)
        await pubsub.close()