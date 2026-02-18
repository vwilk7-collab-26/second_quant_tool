"""Storage dataclasses for projects and runs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Project:
    project_id: str
    name: str
    created_at: str  # ISO 8601 UTC
    status: str = "검토중"  # '검토중' | '종료됨'
    strategy_type: str = "chart_pattern"


@dataclass
class Run:
    run_id: str
    project_id: str
    created_at: str
    config_snapshot: str = ""  # JSON string
    result_summary: str = ""  # JSON string
