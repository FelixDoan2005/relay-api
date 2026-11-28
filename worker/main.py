import logging
import time
from pathlib import Path

from app.db import grab_next_job, init_db, update_job_status
from worker.handlers import handle_job

logger = logging.getLogger(__name__)


def process_next_job(path: str | Path = "relay.db") -> bool:
    job = grab_next_job(path)
    if job is None:
        return False
    try:
        handle_job(job["payload"])
        update_job_status(job["id"], "completed", path)
    except Exception:
        logger.exception("Job %s failed", job["id"])
        update_job_status(job["id"], "failed", path)
    return True


def run() -> None:
    while True:
        if not process_next_job():
            time.sleep(1)


if __name__ == "__main__":
    init_db()
    run()
