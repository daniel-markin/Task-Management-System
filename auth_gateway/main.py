import os
import asyncio
import logging
from datetime import datetime, timezone, timedelta
import asyncpg
import grpc
from jose import JWTError, jwt
from passlib.context import CryptContext
from proto.auth_gateway import auth_pb2, auth_pb2_grpc
from .hashing import hash_login

from utils.setup_logging import setup_logging
setup_logging()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise grpc.RpcError(grpc.StatusCode.UNAUTHENTICATED, "Invalid token") from exc


def _decode_and_validate_token(
    token: str,
    context: grpc.ServicerContext,
) -> tuple[str, dict]:
    try:
        payload = decode_access_token(token)        
    except grpc.RpcError as exc:                     
        context.abort(exc.code(), exc.details())
    except Exception:                               
        logging.exception("Unexpected error while decoding token")
        context.abort(grpc.StatusCode.UNAUTHENTICATED, "Token is not valid")

    login = payload.get("sub")
    if not login:
        context.abort(
            grpc.StatusCode.UNAUTHENTICATED,
            "Token does not contain a login",
        )
    return login, payload


async def _get_user(db_pool: asyncpg.pool.Pool, login: str) -> dict | None:
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT name, login, password FROM users WHERE login = $1",
            login,
        )
        if row:
            return {
                "name": row["name"],
                "login": row["login"],
                "hashed": row["password"],
            }
    return None


async def _create_user(
    db_pool: asyncpg.pool.Pool,
    name: str,
    login: str,
    password: str,
) -> dict:
    hashed = get_password_hash(password)
    async with db_pool.acquire() as conn:
        try:
            await conn.execute(
                """
                INSERT INTO users (name, login, password)
                VALUES ($1, $2, $3)
                """,
                name,
                login,
                hashed,
            )
        except asyncpg.UniqueViolationError:
            raise grpc.RpcError(
                grpc.StatusCode.ALREADY_EXISTS, "Login already exists"
            )
    return {"name": name, "login": login, "hashed": hashed}


async def _get_user_id_str(db_pool: asyncpg.pool.Pool, login: str) -> str | None:
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id FROM users WHERE login = $1", login
        )
        if row:
            return str(row["id"])
    return None


class AuthService(auth_pb2_grpc.AuthServiceServicer):
    def __init__(self, db_pool: asyncpg.pool.Pool):
        self.db_pool = db_pool

    async def SignUp(
        self,
        request: auth_pb2.SignUpRequest,
        context: grpc.ServicerContext,
    ) -> auth_pb2.TokenResponse:
        user = await _create_user(
            self.db_pool, request.name, request.login, request.password
        )
        token = create_access_token({"sub": user["login"]})
        return auth_pb2.TokenResponse(access_token=token, token_type="bearer")

    async def SignIn(
        self,
        request: auth_pb2.SignInRequest,
        context: grpc.ServicerContext,
    ) -> auth_pb2.TokenResponse:
        user = await _get_user(self.db_pool, request.login)
        if not user or not verify_password(request.password, user["hashed"]):
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED, "Invalid credentials"
            )
        token = create_access_token({"sub": user["login"]})
        return auth_pb2.TokenResponse(access_token=token, token_type="bearer")

    async def Check(
        self,
        request: auth_pb2.CheckRequest,
        context: grpc.ServicerContext,
    ) -> auth_pb2.CheckResponse:

        try:
            decode_access_token(request.token)
            return auth_pb2.CheckResponse(valid=True)
        except grpc.RpcError:
            return auth_pb2.CheckResponse(valid=False)
        except Exception:
            return auth_pb2.CheckResponse(valid=False)

    async def GetUserID(
        self,
        request: auth_pb2.GetUserIDRequest,
        context: grpc.ServicerContext,
    ) -> auth_pb2.GetUserIDResponse:
        login, _ = _decode_and_validate_token(request.token, context)

        user_id_str = await _get_user_id_str(self.db_pool, login)
        if user_id_str is None:
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "User not found",
            )
        return auth_pb2.GetUserIDResponse(id=user_id_str)

    async def GetUserLogin(
        self,
        request: auth_pb2.GetUserLoginRequest,
        context: grpc.ServicerContext,
    ) -> auth_pb2.GetUserLoginResponse:
        login, _ = _decode_and_validate_token(request.token, context)
        return auth_pb2.GetUserLoginResponse(login=login)

    async def GetUserLoginHash(
        self,
        request: auth_pb2.GetUserLoginHashRequest,
        context: grpc.ServicerContext,
    ) -> auth_pb2.GetUserLoginHashResponse:
        if not request.login:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Login must be provided",
            )
        try:
            login_hash = await hash_login(request.login)
        except Exception:
            logging.exception("Failed to hash login")
            context.abort(
                grpc.StatusCode.INTERNAL,
                "Unable to compute login hash",
            )
        return auth_pb2.GetUserLoginHashResponse(login_hash=login_hash)


async def serve() -> None:
    db_pool = await asyncpg.create_pool(dsn=os.getenv("DATABASE_URL"))
    async with db_pool.acquire() as conn:
        await conn.execute("SELECT 1")
    logging.info("PostgreSQL connection pool ready")

    server = grpc.aio.server()
    auth_pb2_grpc.add_AuthServiceServicer_to_server(
        AuthService(db_pool), server
    )

    grpc_port = os.getenv("GRPC_PORT", "50051")
    server.add_insecure_port(f"[::]:{grpc_port}")

    await server.start()
    logging.info("gRPC server listening on %s", grpc_port)

    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())