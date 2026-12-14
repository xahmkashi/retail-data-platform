"""Connection helpers + a simple retry decorator."""
import functools
import time

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

import config
from logger import get_logger

log = get_logger()


def retry(attempts: int = 3, wait_seconds: float = 5):
    """Retry a function when the DATABASE CONNECTION fails (OperationalError).
    Only safe because our loads are idempotent (re-running gives the same result)."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except OperationalError as exc:
                    log.warning("%s failed (attempt %d/%d): %s", fn.__name__, attempt, attempts,
                                str(exc).splitlines()[0])
                    if attempt == attempts:
                        raise
                    time.sleep(wait_seconds * attempt)   # 5s, 10s, ...
        return wrapper
    return decorator


def source_engine():
    # pool_size=1: the source has limited connections shared by the whole class
    return create_engine(config.source_url(), pool_size=1, max_overflow=0, pool_pre_ping=True)


def warehouse_engine():
    return create_engine(config.warehouse_url(), pool_pre_ping=True)


@retry()
def check_connection(engine, label: str) -> None:
    with engine.connect() as conn:
        conn.execute(text("select 1"))
    log.info("Connection OK: %s", label)
