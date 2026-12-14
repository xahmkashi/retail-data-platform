"""Pipeline entry point.

  python src/main.py                 # normal run (full for small tables, incremental for the rest)
  python src/main.py --full-refresh  # ignore watermarks, reload everything
  python src/main.py --tables orders payments
  python src/main.py --init          # only create schemas/tables from sql/warehouse_ddl.sql
"""
import argparse
import sys
import time
import uuid
from datetime import datetime, timezone

from sqlalchemy import text

import config
import db
import extract
import load
from logger import get_logger

log = get_logger()


def init_warehouse(wh_engine) -> None:
    sql = config.DDL_FILE.read_text()
    with wh_engine.begin() as conn:
        conn.execute(text(sql))
    log.info("Warehouse schemas and tables are ready.")


@db.retry(attempts=3, wait_seconds=5)
def sync_table(src_engine, wh_engine, table: str, pk: str, load_type: str, full_refresh: bool) -> tuple[int, int]:
    """Extract + load ONE table in ONE warehouse transaction: it either fully succeeds or leaves nothing behind."""
    rows_read = rows_loaded = 0
    max_updated = None
    with src_engine.connect() as src, wh_engine.begin() as wh:      # context managers close connections
        is_full = full_refresh or load_type == "full"
        since = None if is_full else load.get_watermark(wh, table)
        mode = "FULL" if is_full else (f"INCREMENTAL since {since}" if since else "INCREMENTAL (first run = everything)")
        log.info("[%s] start %s", table, mode)
        if is_full:
            load.truncate(wh, table)                                  # truncate + reload, same transaction
        for chunk in extract.extract_chunks(src, table, pk, None if is_full else since):
            rows_read += len(chunk)
            rows_loaded += load.upsert_chunk(wh, table, pk, chunk)
            chunk_max = chunk["updated_at"].max()
            max_updated = chunk_max if max_updated is None or chunk_max > max_updated else max_updated
            log.info("[%s] chunk loaded (%d rows so far)", table, rows_loaded)
        if max_updated is not None and load_type == "incremental":
            load.set_watermark(wh, table, max_updated.to_pydatetime())  # moves ONLY if everything above succeeded
    return rows_read, rows_loaded


def run(tables: list[str], full_refresh: bool) -> int:
    run_id = uuid.uuid4().hex[:8]
    log.info("===== run %s started =====", run_id)
    t0 = time.time()
    src_engine, wh_engine = db.source_engine(), db.warehouse_engine()
    failures = 0
    try:
        db.check_connection(src_engine, "source")
        db.check_connection(wh_engine, "warehouse")
        init_warehouse(wh_engine)
        for table in tables:
            pk, load_type = config.TABLES[table]
            started = datetime.now(timezone.utc)
            try:
                read, loaded = sync_table(src_engine, wh_engine, table, pk, load_type, full_refresh)
                load.log_run(wh_engine, run_id, table, load_type, started, read, loaded, "success")
                log.info("[%s] done: read=%d loaded=%d", table, read, loaded)
            except Exception as exc:  # noqa: BLE001 - we want to log ANY failure and continue with other tables
                failures += 1
                log.error("[%s] FAILED: %s", table, str(exc).splitlines()[0])
                load.log_run(wh_engine, run_id, table, load_type, started, None, None, "failed", str(exc)[:500])
    except Exception as exc:  # noqa: BLE001 - connection / init failure: nothing could run
        log.error("Run aborted: %s", str(exc).splitlines()[0])
        return 1
    finally:
        src_engine.dispose()
        wh_engine.dispose()
    log.info("===== run %s finished in %.1fs, %d table(s) failed =====", run_id, time.time() - t0, failures)
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full-refresh", action="store_true")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--tables", nargs="+", choices=list(config.TABLES))
    args = ap.parse_args()
    if args.init:
        init_warehouse(db.warehouse_engine())
        return 0
    return run(args.tables or list(config.TABLES), args.full_refresh)


if __name__ == "__main__":
    sys.exit(main())
