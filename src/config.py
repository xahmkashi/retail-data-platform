"""Loads settings from environment variables (.env file). Never hard-code credentials."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _need(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise RuntimeError(f"Missing environment variable {name}. Check your .env file (see .env.example).")
    return value


def source_url() -> str:
    return "postgresql+psycopg2://{u}:{p}@{h}:{port}/{d}".format(
        u=_url_quote(_need("SOURCE_DB_USER")), p=_url_quote(_need("SOURCE_DB_PASSWORD")),
        h=_need("SOURCE_DB_HOST"), port=_need("SOURCE_DB_PORT"), d=_need("SOURCE_DB_NAME"))


def warehouse_url() -> str:
    return "postgresql+psycopg2://{u}:{p}@{h}:{port}/{d}".format(
        u=_url_quote(_need("WAREHOUSE_DB_USER")), p=_url_quote(_need("WAREHOUSE_DB_PASSWORD")),
        h=_need("WAREHOUSE_DB_HOST"), port=_need("WAREHOUSE_DB_PORT"), d=_need("WAREHOUSE_DB_NAME"))


def _url_quote(s: str) -> str:
    from urllib.parse import quote_plus
    return quote_plus(s)  # passwords with @ or / would otherwise break the URL


CHUNK_SIZE = int(os.getenv("EXTRACT_CHUNK_SIZE", "5000"))
SOURCE_SCHEMA = "shop"
STAGING_SCHEMA = "staging"
LOG_DIR = ROOT / "logs"
DDL_FILE = ROOT / "sql" / "warehouse_ddl.sql"
STAGING_DDL_COPY = ROOT / "sql" / "staging_tables_generated.sql"

# table -> (primary key, load type). Full = small lookup tables. Incremental = use updated_at.
TABLES = {
    "categories": ("category_id", "full"),
    "products": ("product_id", "full"),
    "customers": ("customer_id", "incremental"),
    "addresses": ("address_id", "incremental"),
    "orders": ("order_id", "incremental"),
    "order_items": ("order_item_id", "incremental"),
    "payments": ("payment_id", "incremental"),
}
