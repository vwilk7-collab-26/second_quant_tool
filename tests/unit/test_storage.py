"""Unit tests for SQLite storage module."""

from __future__ import annotations

import pytest

from quant_tool.storage.db import (
    create_project,
    delete_projects,
    get_latest_run,
    get_project,
    init_db,
    list_projects,
    save_run,
    update_project_status,
)


@pytest.fixture
def tmp_db(tmp_path) -> str:
    db_path = str(tmp_path / "test.db")
    init_db(db_path)
    return db_path


def test_create_and_get_project(tmp_db):
    proj = create_project("Test Project", db_path=tmp_db)
    assert proj.project_id is not None
    assert proj.name == "Test Project"
    assert proj.status == "검토중"

    fetched = get_project(proj.project_id, db_path=tmp_db)
    assert fetched is not None
    assert fetched.name == "Test Project"


def test_get_project_not_found(tmp_db):
    result = get_project("nonexistent-id", db_path=tmp_db)
    assert result is None


def test_list_projects_empty(tmp_db):
    assert list_projects(db_path=tmp_db) == []


def test_list_projects_multiple(tmp_db):
    for i in range(3):
        create_project(f"Project {i}", db_path=tmp_db)
    projects = list_projects(db_path=tmp_db)
    assert len(projects) == 3


def test_update_project_status(tmp_db):
    proj = create_project("Status Test", db_path=tmp_db)
    update_project_status(proj.project_id, "종료됨", db_path=tmp_db)
    fetched = get_project(proj.project_id, db_path=tmp_db)
    assert fetched.status == "종료됨"


def test_delete_projects(tmp_db):
    proj = create_project("To Delete", db_path=tmp_db)
    delete_projects([proj.project_id], db_path=tmp_db)
    assert get_project(proj.project_id, db_path=tmp_db) is None


def test_save_and_get_latest_run(tmp_db):
    proj = create_project("Run Test", db_path=tmp_db)

    config = {"symbol": "BTC/USDT", "timeframe": "1h"}
    result = {"top1": {"roi": 15.5, "mdd": 5.2, "score": 88.0}}
    run = save_run(proj.project_id, config, result, db_path=tmp_db)

    assert run.run_id is not None
    assert run.project_id == proj.project_id

    latest = get_latest_run(proj.project_id, db_path=tmp_db)
    assert latest is not None
    assert latest.run_id == run.run_id


def test_get_latest_run_no_runs(tmp_db):
    proj = create_project("No Runs", db_path=tmp_db)
    result = get_latest_run(proj.project_id, db_path=tmp_db)
    assert result is None
