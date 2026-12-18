"""Prints every table in the source `shop` schema with its columns and data types.
Run from the project root:  python dev_tools/check_source.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import db  # noqa: E402
from sqlalchemy import text  # noqa: E402

engine = db.source_engine()
with engine.connect() as conn:
    rows = conn.execute(text("""
        select c.relname, a.attname, format_type(a.atttypid, a.atttypmod)
        from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'shop' and c.relkind in ('r', 'p') and a.attnum > 0 and not a.attisdropped
        order by c.relname, a.attnum"""))
    current = None
    for table, col, typ in rows:
        if table != current:
            print(f"\n{table}")
            current = table
        print(f"   {col:<22} {typ}")
engine.dispose()
