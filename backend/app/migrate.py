"""Brings a local SQLite database file up to date with the Alembic migrations at start-up, so
new tables and columns appear after pulling changes. Production (PostgreSQL) runs
`alembic upgrade head` before the API starts instead (see the Dockerfile and render.yaml)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

BACKEND = Path(__file__).resolve().parent.parent


def upgrade_sqlite(engine, url: str) -> None:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    tables = set(inspect(engine).get_table_names())
    if "users" in tables and "alembic_version" not in tables:
        # Made by an older version with create_all, which matches the first migration.
        command.stamp(cfg, "0001")
    command.upgrade(cfg, "head")
