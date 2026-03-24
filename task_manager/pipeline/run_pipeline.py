import asyncio
import random
import logging
import os
from datetime import datetime, timezone
import motor.motor_asyncio


logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("pipeline")


mongo_uri = os.getenv("MONGO_URI")
if not mongo_uri:
    raise RuntimeError("MONGO_URI environment variable is not set")

mongo_client = motor.motor_asyncio.AsyncIOMotorClient(mongo_uri)
log_collection = mongo_client.get_default_database()["pipeline_logs"]


import logging
from datetime import datetime, timezone

async def write_log_to_mongo(pipeline_id: int, record: logging.LogRecord) -> None:
    doc = {
        "pipeline_id": pipeline_id,
        "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
        "level": record.levelname,
        "logger": record.name,
        "message": record.getMessage(),
    }

    await log_collection.insert_one(doc)



class MongoHandler(logging.Handler):
    def __init__(self, pipeline_id: int):
        super().__init__()
        self.pipeline_id = pipeline_id

    async def emit(self, record: logging.LogRecord) -> None:
        try:
            await write_log_to_mongo(self.pipeline_id, record)
        except Exception:
            self.handleError(record)


async def producer(
    out_q: asyncio.Queue,
    work_volume: int,
    difficulty: int,
    num_workers: int,
) -> None:
    try:
        log.info(
            "Producer started – %d items, difficulty=%s, workers=%d",
            work_volume,
            difficulty,
            num_workers,
        )
        for i in range(work_volume):
            await out_q.put(i)
            log.debug("Producer put item %d → out_q size=%d", i, out_q.qsize())
            await asyncio.sleep(difficulty)
            log.debug("Producer waited for %s sec (difficulty)", difficulty)

        for _ in range(num_workers):
            await out_q.put(None)
            log.debug("Producer sent sentinel → out_q size=%d", out_q.qsize())
        log.info("Producer finished")
    except Exception as exc:
        log.error("Producer encountered an error: %s", exc, exc_info=True)
        for _ in range(num_workers):
            await out_q.put(None)


async def worker(
    name: str,
    in_q: asyncio.Queue,
    out_q: asyncio.Queue,
    difficulty: int,
) -> None:
    try:
        log.info("%s started (difficulty=%s)", name, difficulty)
        while True:
            item = await in_q.get()
            log.debug("%s got %s from in_q → in_q size=%d", name, item, in_q.qsize())

            if item is None:
                await out_q.put(None)
                log.debug("%s forwarded sentinel → out_q size=%d", name, out_q.qsize())
                in_q.task_done()
                break

            proc_time = random.uniform(2 * difficulty, 5 * difficulty)
            await asyncio.sleep(proc_time)
            log.debug("%s processed %s in %.2f sec", name, item, proc_time)

            result = f"{name} processed {item}"
            await out_q.put(result)
            log.debug(
                "%s put result \"%s\" → out_q size=%d", name, result, out_q.qsize()
            )
            in_q.task_done()
        log.info("%s finished", name)
    except Exception as exc:
        log.error("%s encountered an error: %s", name, exc, exc_info=True)
        await out_q.put(None)
        in_q.task_done()


async def consumer(in_q: asyncio.Queue, num_workers: int) -> None:
    try:
        log.info("Consumer started – expecting %d workers", num_workers)
        finished_workers = 0
        while True:
            result = await in_q.get()
            log.debug("Consumer received %s → in_q size=%d", result, in_q.qsize())

            if result is None:
                finished_workers += 1
                log.info(
                    "Consumer got sentinel (%d/%d)", finished_workers, num_workers
                )
                if finished_workers == num_workers:
                    in_q.task_done()
                    break
            else:
                log.info("Consumer printed result: %s", result)
                in_q.task_done()
        log.info("Consumer finished")
    except Exception as exc:
        log.error("Consumer encountered an error: %s", exc, exc_info=True)


async def run_pipeline(
    id: int,
    num_workers: int,
    work_volume: int,
    difficulty: int,
) -> None:
    mongo_handler = MongoHandler(pipeline_id=id)
    mongo_handler.setLevel(logging.DEBUG)
    log.addHandler(mongo_handler)

    log.info(
        "Run pipeline – workers=%d, items=%d, difficulty=%s",
        num_workers,
        work_volume,
        difficulty,
    )
    prod_to_work_q = asyncio.Queue()
    work_to_cons_q = asyncio.Queue()

    prod_task = asyncio.create_task(
        producer(prod_to_work_q, work_volume, difficulty, num_workers)
    )
    log.debug("Producer task created")

    worker_tasks = [
        asyncio.create_task(
            worker(f"worker-{i+1}", prod_to_work_q, work_to_cons_q, difficulty)
        )
        for i in range(num_workers)
    ]
    log.debug("%d worker tasks created", len(worker_tasks))

    cons_task = asyncio.create_task(consumer(work_to_cons_q, num_workers))
    log.debug("Consumer task created")

    await asyncio.gather(prod_task, *worker_tasks, cons_task)
    log.info("Pipeline completed")

    log.removeHandler(mongo_handler)