"""Structured logging utilities for the quant backtesting tool.

Log contract
------------
Every log entry is a JSON object written to one of two JSONL files:

  runs/<run_id>/events.jsonl   – INFO-level structured events
  runs/<run_id>/errors.jsonl   – ERROR/CRITICAL-level entries (with stacktrace)

A human-readable Markdown summary is also maintained at:

  runs/<run_id>/summary.md

Fields
------
  timestamp_utc : str         ISO-8601 UTC timestamp
  run_id        : str         Unique ID for the current run
  project_id    : str | None  Project identifier (may be None during init)
  stage         : str         One of Stage enum values
  status        : str         "ok" | "error" | "warning" | "info"
  error_code    : str | None  Short machine-readable error tag (errors only)
  message       : str         Human-readable description
  context       : dict        Arbitrary key/value pairs for extra detail
  action_hint   : str | None  Suggested remediation for errors
  stacktrace    : str | None  Full traceback (errors only)
"""

from __future__ import annotations

import json
import traceback
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Stage enum
# ---------------------------------------------------------------------------


class Stage(StrEnum):
    INPUT = "INPUT"
    SPEC = "SPEC"
    OPTIMIZE = "OPTIMIZE"
    BACKTEST = "BACKTEST"
    REPORT = "REPORT"
    UI = "UI"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _utc_now() -> str:
    return datetime.now(tz=UTC).isoformat(timespec="milliseconds")


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# RunLogger
# ---------------------------------------------------------------------------


class RunLogger:
    """Structured logger scoped to a single run.

    Parameters
    ----------
    run_id:
        Unique identifier for this run (e.g. a UUID or timestamp string).
    project_id:
        Optional project identifier.
    base_dir:
        Root directory where ``runs/<run_id>/`` folders are created.
        Defaults to the ``runs/`` directory relative to the current
        working directory.
    """

    def __init__(
        self,
        run_id: str,
        project_id: str | None = None,
        base_dir: str | Path = "runs",
    ) -> None:
        self.run_id = run_id
        self.project_id = project_id

        self._run_dir = Path(base_dir) / run_id
        _ensure_dir(self._run_dir)

        self._events_path = self._run_dir / "events.jsonl"
        self._errors_path = self._run_dir / "errors.jsonl"
        self._summary_path = self._run_dir / "summary.md"

        # Initialise the Markdown summary file with a header
        if not self._summary_path.exists():
            self._summary_path.write_text(
                f"# Run Summary\n\n"
                f"- **run_id**: `{run_id}`\n"
                f"- **project_id**: `{project_id}`\n"
                f"- **started_at**: `{_utc_now()}`\n\n"
                f"## Events\n\n",
                encoding="utf-8",
            )

    # ------------------------------------------------------------------
    # Public logging methods
    # ------------------------------------------------------------------

    def info(
        self,
        stage: Stage,
        message: str,
        context: dict[str, Any] | None = None,
    ) -> None:
        """Log an informational event."""
        entry = self._build_entry(
            stage=stage,
            status="info",
            message=message,
            context=context or {},
        )
        self._write_jsonl(self._events_path, entry)
        self._append_summary(entry)

    def warning(
        self,
        stage: Stage,
        message: str,
        context: dict[str, Any] | None = None,
        action_hint: str | None = None,
    ) -> None:
        """Log a warning event."""
        entry = self._build_entry(
            stage=stage,
            status="warning",
            message=message,
            context=context or {},
            action_hint=action_hint,
        )
        self._write_jsonl(self._events_path, entry)
        self._append_summary(entry)

    def error(
        self,
        stage: Stage,
        message: str,
        error_code: str | None = None,
        context: dict[str, Any] | None = None,
        action_hint: str | None = None,
        exc: BaseException | None = None,
    ) -> None:
        """Log an error event, optionally capturing a live exception."""
        stack = (
            "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            if exc is not None
            else None
        )
        entry = self._build_entry(
            stage=stage,
            status="error",
            message=message,
            error_code=error_code,
            context=context or {},
            action_hint=action_hint,
            stacktrace=stack,
        )
        self._write_jsonl(self._errors_path, entry)
        self._write_jsonl(self._events_path, entry)
        self._append_summary(entry)

    def ok(
        self,
        stage: Stage,
        message: str,
        context: dict[str, Any] | None = None,
    ) -> None:
        """Log a successful completion event."""
        entry = self._build_entry(
            stage=stage,
            status="ok",
            message=message,
            context=context or {},
        )
        self._write_jsonl(self._events_path, entry)
        self._append_summary(entry)

    # ------------------------------------------------------------------
    # Internal builders / writers
    # ------------------------------------------------------------------

    def _build_entry(
        self,
        stage: Stage,
        status: str,
        message: str,
        error_code: str | None = None,
        context: dict[str, Any] | None = None,
        action_hint: str | None = None,
        stacktrace: str | None = None,
    ) -> dict[str, Any]:
        return {
            "timestamp_utc": _utc_now(),
            "run_id": self.run_id,
            "project_id": self.project_id,
            "stage": stage.value if isinstance(stage, Stage) else stage,
            "status": status,
            "error_code": error_code,
            "message": message,
            "context": context or {},
            "action_hint": action_hint,
            "stacktrace": stacktrace,
        }

    @staticmethod
    def _write_jsonl(path: Path, entry: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _append_summary(self, entry: dict[str, Any]) -> None:
        status_icon = {
            "ok": "[OK]",
            "info": "[INFO]",
            "warning": "[WARN]",
            "error": "[ERROR]",
        }.get(entry["status"], "[?]")

        line = (
            f"- `{entry['timestamp_utc']}` **{entry['stage']}** {status_icon} {entry['message']}\n"
        )
        with self._summary_path.open("a", encoding="utf-8") as fh:
            fh.write(line)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def run_dir(self) -> Path:
        """Directory containing all log files for this run."""
        return self._run_dir


# ---------------------------------------------------------------------------
# Module-level convenience factory
# ---------------------------------------------------------------------------


def get_logger(
    run_id: str,
    project_id: str | None = None,
    base_dir: str | Path = "runs",
) -> RunLogger:
    """Return a :class:`RunLogger` for the given run.

    This function does **not** cache instances; callers that need a shared
    logger should store and pass the returned object themselves.
    """
    return RunLogger(run_id=run_id, project_id=project_id, base_dir=base_dir)
