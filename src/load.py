"""Write to the WAREHOUSE staging schema. Loads are idempotent (INSERT ... ON CONFLICT DO UPDATE)."""
import pandas as pd
from psycopg2.extras import execute_values
from sqlalchemy import text

import config


def _clean(df: pd.DataFrame) -> list[tuple]:
    """Turn a DataFrame into plain Python tuples (NaN/NaT -> None) that psycopg2 can adapt."""
    df = df.astype(object).where(df.notna(), None)
    return [tuple(r) for r in df.itertuples(index=False, name=None)]


def upsert_chunk(wh_conn, table: str, pk: str, df: pd.DataFrame) -> int:
    cols = list(df.columns)
    col_list = ", ".join(cols)
    updates = ", ".join(f"{c} = excluded.{c}" for c in cols if c != pk)
    sql = (f"insert into {config.STAGING_SCHEMA}.{table} ({col_list}) values %s "
           f"on conflict ({pk}) do update set {updates}, _loaded_at = now()")
    raw = wh_conn.connection.driver_connection      # psycopg2 connection (same transaction as wh_conn)
    with raw.cursor() as cur:
        execute_values(cur, sql, _clean(df), page_size=1000)
    return len(df)


def truncate(wh_conn, table: str) -> None:
    wh_conn.execute(text(f"truncate table {config.STAGING_SCHEMA}.{table}"))


def get_watermark(wh_conn, table: str):
    return wh_conn.execute(text("select last_updated_at from etl.watermark where table_name = :t"),
                           {"t": table}).scalar()


def set_watermark(wh_conn, table: str, value) -> None:
    wh_conn.execute(text("""
        insert into etl.watermark (table_name, last_updated_at, last_run_at) values (:t, :v, now())
        on conflict (table_name) do update set last_updated_at = excluded.last_updated_at, last_run_at = now()"""),
                    {"t": table, "v": value})


def log_run(wh_engine, run_id, table, load_type, started, rows_read, rows_loaded, status, error=None) -> None:
    """Written in its OWN transaction so a failed load still leaves a record."""
    with wh_engine.begin() as conn:
        conn.execute(text("""insert into etl.pipeline_run_log
            (run_id, table_name, load_type, started_at, finished_at, rows_read, rows_loaded, status, error_message)
            values (:r,:t,:lt,:s, now(), :rr, :rl, :st, :e)"""),
                     dict(r=run_id, t=table, lt=load_type, s=started, rr=rows_read, rl=rows_loaded, st=status, e=error))
