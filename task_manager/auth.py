# task_manager/auth.py
import logging
import grpc
from proto.auth_gateway import auth_pb2, auth_pb2_grpc

logger = logging.getLogger(__name__)

class IncorrectTokenError(RuntimeError):
    pass


async def _call_auth_service(token: str, method_name: str) -> str:
    address = "auth-gateway:50051"

    try:
        async with grpc.aio.insecure_channel(address) as channel:
            stub = auth_pb2_grpc.AuthServiceStub(channel)

            if method_name == "GetUserID":
                resp = await stub.GetUserID(
                    auth_pb2.GetUserIDRequest(token=token)
                )
                return resp.id

            if method_name == "GetUserLogin":
                resp = await stub.GetUserLogin(
                    auth_pb2.GetUserLoginRequest(token=token)
                )
                return resp.login

            raise ValueError(f"Unsupported method {method_name}")

    except grpc.RpcError as exc:
        logger.warning(
            "AuthGateway %s failed – code: %s, details: %s",
            method_name,
            exc.code(),
            exc.details(),
        )
        raise IncorrectTokenError("authentication token is not valid") from exc

    except Exception:
        logger.exception("Unexpected error while calling AuthGateway %s", method_name)
        raise IncorrectTokenError("authentication service unavailable") from None


async def get_user_id(token: str) -> str:
    return await _call_auth_service(token, "GetUserID")


async def get_user_login(token: str) -> str:
    return await _call_auth_service(token, "GetUserLogin")


async def call_get_user_login_hash(login: str) -> str:
    address = "auth-gateway:50051"

    try:
        async with grpc.aio.insecure_channel(address) as channel:
            stub = auth_pb2_grpc.AuthServiceStub(channel)

            resp = await stub.GetUserLoginHash(
                auth_pb2.GetUserLoginHashRequest(login=login)
            )
            return resp.login_hash

    except grpc.RpcError as exc:
        logger.warning(
            "AuthGateway GetUserLoginHash failed – code: %s, details: %s",
            exc.code(),
            exc.details(),
        )
        raise RuntimeError("failed to obtain login hash") from exc

    except Exception:
        logger.exception("Unexpected error while calling AuthGateway GetUserLoginHash")
        raise RuntimeError("authentication service unavailable") from None