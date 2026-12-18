"""Tests for src/db.py — EPMCDMETST-81136."""
from __future__ import annotations

from pathlib import Path

import pytest

import src.db as db_module
from src.db import (
    create_run,
    get_run_details,
    list_runs,
    update_run_status,
)


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test_runs.db"


class TestCreateRun:
    def test_creates_run_with_pending_status(self, db_path):
        create_run("run-001", "doc.docx", db_path=db_path)
        run = get_run_details("run-001", db_path=db_path)
        assert run is not None
        assert run["run_id"] == "run-001"
        assert run["filename"] == "doc.docx"
        assert run["status"] == "pending"

    def test_timestamp_is_set(self, db_path):
        create_run("run-002", "file.docx", db_path=db_path)
        run = get_run_details("run-002", db_path=db_path)
        assert run["timestamp"] is not None
        assert len(run["timestamp"]) > 10

    def test_creates_parent_dir_if_missing(self, tmp_path):
        nested_db = tmp_path / "nested" / "dir" / "runs.db"
        create_run("run-003", "file.docx", db_path=nested_db)
        assert nested_db.exists()


class TestUpdateRunStatus:
    def test_updates_status_to_completed(self, db_path):
        create_run("run-004", "file.docx", db_path=db_path)
        update_run_status("run-004", "completed", db_path=db_path)
        run = get_run_details("run-004", db_path=db_path)
        assert run["status"] == "completed"

    def test_updates_status_to_failed(self, db_path):
        create_run("run-005", "file.docx", db_path=db_path)
        update_run_status("run-005", "failed", db_path=db_path)
        run = get_run_details("run-005", db_path=db_path)
        assert run["status"] == "failed"

    def test_stores_validation_report(self, db_path):
        create_run("run-006", "file.docx", db_path=db_path)
        errors = ["file.yaml: missing 'title'", "file.yaml: duplicate id 'step-1'"]
        update_run_status("run-006", "failed", validation_report=errors, db_path=db_path)
        run = get_run_details("run-006", db_path=db_path)
        assert run["validation_report"] == errors

    def test_stores_result_files(self, db_path):
        create_run("run-007", "file.docx", db_path=db_path)
        files = ["data/output/runs/run-007/output/claims.yaml"]
        update_run_status("run-007", "completed", result_files=files, db_path=db_path)
        run = get_run_details("run-007", db_path=db_path)
        assert run["result_files"] == files

    def test_null_report_and_files_stored_as_none(self, db_path):
        create_run("run-008", "file.docx", db_path=db_path)
        update_run_status("run-008", "completed", db_path=db_path)
        run = get_run_details("run-008", db_path=db_path)
        assert run["validation_report"] is None
        assert run["result_files"] is None


class TestListRuns:
    def test_returns_empty_list_when_no_runs(self, db_path):
        assert list_runs(db_path=db_path) == []

    def test_returns_all_runs(self, db_path):
        create_run("r1", "a.docx", db_path=db_path)
        create_run("r2", "b.docx", db_path=db_path)
        runs = list_runs(db_path=db_path)
        assert len(runs) == 2

    def test_runs_ordered_newest_first(self, db_path):
        create_run("old-run", "a.docx", db_path=db_path)
        create_run("new-run", "b.docx", db_path=db_path)
        runs = list_runs(db_path=db_path)
        # Most recent run_id should appear first
        assert runs[0]["run_id"] == "new-run"

    def test_returns_only_summary_fields(self, db_path):
        create_run("r3", "a.docx", db_path=db_path)
        runs = list_runs(db_path=db_path)
        assert "run_id" in runs[0]
        assert "timestamp" in runs[0]
        assert "status" in runs[0]
        assert "filename" in runs[0]


class TestGetRunDetails:
    def test_returns_none_for_missing_run(self, db_path):
        assert get_run_details("does-not-exist", db_path=db_path) is None

    def test_returns_full_details(self, db_path):
        create_run("full-run", "doc.docx", db_path=db_path)
        update_run_status(
            "full-run",
            "completed",
            validation_report=[],
            result_files=["claims.yaml"],
            db_path=db_path,
        )
        run = get_run_details("full-run", db_path=db_path)
        assert run["run_id"] == "full-run"
        assert run["filename"] == "doc.docx"
        assert run["status"] == "completed"
        assert run["result_files"] == ["claims.yaml"]
        assert run["validation_report"] == []
