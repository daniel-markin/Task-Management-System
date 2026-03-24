import logging
from utils.setup_logging import setup_logging
setup_logging()

import asyncio
from grpc import aio
from proto.task_manager import task_manager_pb2_grpc
from .db import init_pool
from .server import TaskManagerServicer

async def serve(host: str = "0.0.0.0", port: int = 50051) -> None:
    await init_pool()

    server = aio.server()
    task_manager_pb2_grpc.add_TaskManagerServicer_to_server(TaskManagerServicer(), server)

    server.add_insecure_port(f"{host}:{port}")
    await server.start()
    logging.info("gRPC async server listening on %s:%d", host, port)

    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        logging.info("Shutting down async server...")
        await server.stop(0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(serve())