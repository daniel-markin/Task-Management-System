import asyncio
import logging
import os
import hmac
import hashlib

logger = logging.getLogger(__name__)
_HMAC_KEY = os.getenv("HMAC_SECRET_KEY", "fallback-secret-key").encode("utf-8")


def _hmac_hash_sync(login: str | bytes) -> str:
    if isinstance(login, bytes):
        login = login.decode("utf-8")
    return hmac.new(_HMAC_KEY, login.encode("utf-8"), hashlib.sha256).hexdigest()


def _hmac_verify_sync(login: str | bytes, expected_hash: str) -> bool:
    try:
        actual = _hmac_hash_sync(login)
        return hmac.compare_digest(actual, expected_hash)
    except Exception:
        logger.exception("Unexpected error in HMAC verification")
        return False


async def hash_login(login: str | bytes) -> str:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _hmac_hash_sync, login)


async def verify_login(login: str | bytes, expected_hash: str) -> bool:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _hmac_verify_sync, login, expected_hash)