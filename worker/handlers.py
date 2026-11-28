import time
from typing import Any


def handle_job(payload: dict[str, Any]) -> None:
    time.sleep(payload.get("seconds", 0))
    if payload.get("fail"):
        raise ValueError("Job failed")
