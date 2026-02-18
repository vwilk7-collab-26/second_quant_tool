"""SQLite-based project and run storage."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from quant_tool.config.constants import DB_PATH
from quant_tool.storage.models import Project, Run


@contextmanager
def _get_conn(db_path: str = DB_PATH) -> Generator[sqlite3.Connection, None, None]:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str = DB_PATH) -> None:
    """Create tables if they do not exist."""
    with _get_conn(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                project_id   TEXT PRIMARY KEY,
                name         TEXT NOT NULL,
                created_at   TEXT NOT NULL,
                status       TEXT NOT NULL DEFAULT '검토중',
                strategy_type TEXT
            );
            CREATE TABLE IF NOT EXISTS runs (
                run_id          TEXT PRIMARY KEY,
                project_id      TEXT NOT NULL,
                created_at      TEXT NOT NULL,
                config_snapshot TEXT,
                result_summary  TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(project_id)
            );
        """)


def create_project(
    name: str, strategy_type: str = "chart_pattern", db_path: str = DB_PATH
) -> Project:
    project = Project(
        project_id=str(uuid.uuid4()),
        name=name,
        created_at=datetime.now(UTC).isoformat(),
        status="검토중",
        strategy_type=strategy_type,
    )
    with _get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO projects (project_id, name, created_at, status, strategy_type) VALUES (?,?,?,?,?)",
            (
                project.project_id,
                project.name,
                project.created_at,
                project.status,
                project.strategy_type,
            ),
        )
    return project


def get_project(project_id: str, db_path: str = DB_PATH) -> Project | None:
    with _get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id=?", (project_id,)).fetchone()
    if row is None:
        return None
    return Project(**dict(row))


def list_projects(db_path: str = DB_PATH) -> list[Project]:
    with _get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return [Project(**dict(r)) for r in rows]


def update_project_status(project_id: str, status: str, db_path: str = DB_PATH) -> None:
    with _get_conn(db_path) as conn:
        conn.execute("UPDATE projects SET status=? WHERE project_id=?", (status, project_id))


def delete_projects(project_ids: list[str], db_path: str = DB_PATH) -> None:
    with _get_conn(db_path) as conn:
        conn.executemany("DELETE FROM projects WHERE project_id=?", [(pid,) for pid in project_ids])
        conn.executemany("DELETE FROM runs WHERE project_id=?", [(pid,) for pid in project_ids])


def save_run(
    project_id: str,
    config_snapshot: dict,
    result_summary: dict,
    db_path: str = DB_PATH,
) -> Run:
    run = Run(
        run_id=str(uuid.uuid4()),
        project_id=project_id,
        created_at=datetime.now(UTC).isoformat(),
        config_snapshot=json.dumps(config_snapshot),
        result_summary=json.dumps(result_summary),
    )
    with _get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO runs (run_id, project_id, created_at, config_snapshot, result_summary) VALUES (?,?,?,?,?)",
            (run.run_id, run.project_id, run.created_at, run.config_snapshot, run.result_summary),
        )
    return run


def get_latest_run(project_id: str, db_path: str = DB_PATH) -> Run | None:
    with _get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM runs WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
            (project_id,),
        ).fetchone()
    if row is None:
        return None
    return Run(**dict(row))
