"""Read from the SOURCE database (read-only). Yields DataFrames in chunks so order_items never has to fit in memory."""
from datetime import datetime
from typing import Iterator, Optional

import pandas as pd
from sqlalchemy import text

import config


def extract_chunks(source_conn, table: str, pk: str, since: Optional[datetime]) -> Iterator[pd.DataFrame]:
    """since=None -> full table. Otherwise rows with updated_at >= since.

    We use >= (not >) on purpose: two rows can share the same updated_at, and a row could be committed
    in the source just after our last read. Re-reading the boundary rows is harmless because the load is an upsert.
    """
    sql = f"select * from {config.SOURCE_SCHEMA}.{table}"
    params = {}
    if since is not None:
        sql += " where updated_at >= :since"
        params["since"] = since
    sql += f" order by updated_at, {pk}"
    conn = source_conn.execution_options(stream_results=True)   # server-side cursor: fetch in batches
    yield from pd.read_sql(text(sql), conn, params=params, chunksize=config.CHUNK_SIZE, coerce_float=False)
