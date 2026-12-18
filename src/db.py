"""SQLite run history for the L&H pipeline — EPMCDMETST-81136."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

DB_PATH = Path("data/run_history.db")

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    filename TEXT NOT NULL,
    status TEXT NOT NULL,
    validation_report TEXT,
    result_files TEXT
)
"""


def _get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute(_CREATE_TABLE)
    conn.commit()
    return conn


def create_run(run_id: str, filename: str, db_path: Path | None = None) -> None:
    with _get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO runs (run_id, timestamp, filename, status) VALUES (?, ?, ?, ?)",
            (run_id, datetime.utcnow().isoformat(), filename, "pending"),
        )


def update_run_status(
    run_id: str,
    status: str,
    validation_report: list[str] | None = None,
    result_files: list[str] | None = None,
    db_path: Path | None = None,
) -> None:
    with _get_conn(db_path) as conn:
        conn.execute(
            "UPDATE runs SET status=?, validation_report=?, result_files=? WHERE run_id=?",
            (
                status,
                json.dumps(validation_report) if validation_report is not None else None,
                json.dumps(result_files) if result_files is not None else None,
                run_id,
            ),
        )


def list_runs(db_path: Path | None = None) -> list[dict[str, Any]]:
    with _get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT run_id, timestamp, filename, status FROM runs ORDER BY timestamp DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_run_details(run_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with _get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    if result.get("validation_report"):
        result["validation_report"] = json.loads(result["validation_report"])
    if result.get("result_files"):
        result["result_files"] = json.loads(result["result_files"])
    return result
