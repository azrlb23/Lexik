from __future__ import annotations

import re
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.core.database import Base
from app.models import (  # noqa: F401
    audit,
    audit_log,
    chat,
    corpus,
    document,
    invoice,
    password_reset,
    session,
    user,
    wallet,
)


def _ddl_tables() -> set[str]:
    ddl_path = Path(__file__).resolve().parents[2] / "db" / "init" / "02_schema_ddl.sql"
    text = ddl_path.read_text(encoding="utf-8")
    return set(re.findall(r"CREATE TABLE IF NOT EXISTS\s+([a-z_]+)", text))


def test_sqlalchemy_and_ddl_tables_match():
    orm_tables = set(Base.metadata.tables.keys())
    ddl_tables = _ddl_tables()
    assert orm_tables == ddl_tables, f"Mismatch ORM vs DDL: {orm_tables ^ ddl_tables}"


def test_alembic_head_is_single_and_current():
    alembic_ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads[0].startswith("0011_")
