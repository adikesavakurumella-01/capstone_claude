"""Tests for src/api.py JSON endpoints — EPMCDMETST-81135."""
from __future__ import annotations

import io
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yaml
from fastapi.testclient import TestClient

from src.api import RUNS_DIR, app

client = TestClient(app)

_VALID_RUN_ID = "12345678-1234-4234-8234-123456789abc"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _docx_bytes() -> bytes:
    return b"PK\x03\x04fake-docx-content"


# ---------------------------------------------------------------------------
# POST /upload
# ---------------------------------------------------------------------------

class TestUploadEndpoint:
    def test_upload_valid_docx_returns_run_id(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
        response = client.post(
            "/upload",
            files={"file": ("test.docx", io.BytesIO(_docx_bytes()), "application/octet-stream")},
        )
        assert response.status_code == 200
        data = response.json()
        assert "run_id" in data
        assert len(data["run_id"]) == 36  # UUID4

    def test_upload_non_docx_returns_400(self):
        response = client.post(
            "/upload",
            files={"file": ("test.pdf", io.BytesIO(b"%PDF"), "application/pdf")},
        )
        assert response.status_code == 400
        assert "docx" in response.json()["detail"].lower()

    # Fix 1: file is stored as input.docx regardless of original name
    def test_upload_stores_as_input_docx(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
        response = client.post(
            "/upload",
            files={"file": ("myfile.docx", io.BytesIO(_docx_bytes()), "application/octet-stream")},
        )
        run_id = response.json()["run_id"]
        assert (tmp_path / run_id / "input.docx").exists()
        assert not (tmp_path / run_id / "myfile.docx").exists()

    def test_upload_original_filename_stored_in_db(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        captured = {}
        monkeypatch.setattr(
            "src.api._db.create_run",
            lambda run_id, filename, **kw: captured.update({"filename": filename}),
        )
        client.post(
            "/upload",
            files={"file": ("original_name.docx", io.BytesIO(_docx_bytes()), "application/octet-stream")},
        )
        assert captured["filename"] == "original_name.docx"

    # Fix 2: 10 MB size limit
    def test_upload_oversized_file_returns_413(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
        oversized = b"x" * (10 * 1024 * 1024 + 1)
        response = client.post(
            "/upload",
            files={"file": ("big.docx", io.BytesIO(oversized), "application/octet-stream")},
        )
        assert response.status_code == 413
        assert "10 MB" in response.json()["detail"]

    def test_upload_exactly_10mb_is_accepted(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
        at_limit = b"x" * (10 * 1024 * 1024)
        response = client.post(
            "/upload",
            files={"file": ("exact.docx", io.BytesIO(at_limit), "application/octet-stream")},
        )
        assert response.status_code == 200

    def test_upload_oversized_does_not_leave_partial_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
        oversized = b"x" * (10 * 1024 * 1024 + 1)
        response = client.post(
            "/upload",
            files={"file": ("big.docx", io.BytesIO(oversized), "application/octet-stream")},
        )
        assert response.status_code == 413
        for run_dir in tmp_path.iterdir():
            assert not (run_dir / "input.docx").exists()


# ---------------------------------------------------------------------------
# POST /run/{run_id}
# ---------------------------------------------------------------------------

class TestTriggerPipelineEndpoint:
    def _setup_run(self, tmp_path: Path, run_id: str) -> Path:
        run_dir = tmp_path / run_id
        run_dir.mkdir(parents=True)
        (run_dir / "input.docx").write_bytes(_docx_bytes())
        return run_dir

    def test_returns_404_for_unknown_run(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: None)
        response = client.post("/run/nonexistent-id")
        assert response.status_code == 404

    def test_returns_400_when_no_docx_in_run_dir(self, tmp_path, monkeypatch):
        run_id = "run-no-docx"
        (tmp_path / run_id).mkdir()
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr(
            "src.api._db.get_run_details",
            lambda rid, **kw: {"run_id": rid, "filename": "doc.docx", "status": "pending"},
        )
        response = client.post(f"/run/{run_id}")
        assert response.status_code == 400

    def test_successful_pipeline_run(self, tmp_path, monkeypatch):
        run_id = "run-success"
        run_dir = self._setup_run(tmp_path, run_id)
        output_yaml = run_dir / "output" / "claims.yaml"

        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr(
            "src.api._db.get_run_details",
            lambda rid, **kw: {"run_id": rid, "filename": "doc.docx", "status": "pending"},
        )
        monkeypatch.setattr("src.api.parse_and_generate", lambda src, out: [output_yaml])
        monkeypatch.setattr("src.api.validate_all", lambda d: [])
        monkeypatch.setattr("src.api._db.update_run_status", lambda *a, **kw: None)

        response = client.post(f"/run/{run_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["validation"] == []

    def test_failed_run_stores_error(self, tmp_path, monkeypatch):
        run_id = "run-fail"
        self._setup_run(tmp_path, run_id)
        captured = {}

        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr(
            "src.api._db.get_run_details",
            lambda rid, **kw: {"run_id": rid, "filename": "doc.docx", "status": "pending"},
        )
        monkeypatch.setattr(
            "src.api.parse_and_generate",
            lambda *a: (_ for _ in ()).throw(ValueError("parse error")),
        )

        def capture_update(run_id, status, validation_report=None, result_files=None):
            captured["status"] = status
            captured["report"] = validation_report

        monkeypatch.setattr("src.api._db.update_run_status", capture_update)
        response = client.post(f"/run/{run_id}")
        assert response.status_code == 500
        assert captured.get("status") == "failed"

    # Fix 3: exception detail must not expose internal stack trace or error text
    def test_pipeline_exception_returns_generic_message(self, tmp_path, monkeypatch):
        run_id = "run-generic-err"
        self._setup_run(tmp_path, run_id)
        internal_msg = "DB connection refused at 10.0.0.1:5432"

        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr(
            "src.api._db.get_run_details",
            lambda rid, **kw: {"run_id": rid, "filename": "doc.docx", "status": "pending"},
        )
        monkeypatch.setattr(
            "src.api.parse_and_generate",
            lambda *a: (_ for _ in ()).throw(RuntimeError(internal_msg)),
        )
        monkeypatch.setattr("src.api._db.update_run_status", lambda *a, **kw: None)

        response = client.post(f"/run/{run_id}")
        assert response.status_code == 500
        detail = response.json()["detail"]
        assert internal_msg not in detail
        assert "see server logs" in detail.lower()


# ---------------------------------------------------------------------------
# GET /runs
# ---------------------------------------------------------------------------

class TestGetRunsEndpoint:
    def test_returns_empty_list(self, monkeypatch):
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: [])
        response = client.get("/runs")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_run_list(self, monkeypatch):
        runs = [
            {"run_id": "r1", "filename": "a.docx", "timestamp": "2026-01-01T10:00:00", "status": "completed"},
            {"run_id": "r2", "filename": "b.docx", "timestamp": "2026-01-01T09:00:00", "status": "pending"},
        ]
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: runs)
        response = client.get("/runs")
        assert response.status_code == 200
        assert len(response.json()) == 2


# ---------------------------------------------------------------------------
# GET /runs/{run_id}
# ---------------------------------------------------------------------------

class TestGetRunEndpoint:
    # Fix 4: non-UUID run_id returns 400
    def test_invalid_uuid_returns_400(self):
        response = client.get("/runs/not-a-uuid")
        assert response.status_code == 400
        assert "UUID" in response.json()["detail"]

    def test_returns_404_for_unknown_run(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: None)
        response = client.get(f"/runs/{_VALID_RUN_ID}")
        assert response.status_code == 404

    def test_returns_run_details(self, monkeypatch):
        run = {
            "run_id": _VALID_RUN_ID,
            "filename": "a.docx",
            "timestamp": "2026-01-01T10:00:00",
            "status": "completed",
            "validation_report": [],
            "result_files": ["claims.yaml"],
        }
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: run)
        response = client.get(f"/runs/{_VALID_RUN_ID}")
        assert response.status_code == 200
        assert response.json()["run_id"] == _VALID_RUN_ID


# ---------------------------------------------------------------------------
# GET /download/{run_id}/{filename}
# ---------------------------------------------------------------------------

class TestDownloadEndpoint:
    # Fix 4: non-UUID run_id returns 400
    def test_invalid_uuid_returns_400(self):
        response = client.get("/download/not-a-uuid/claims.yaml")
        assert response.status_code == 400
        assert "UUID" in response.json()["detail"]

    # Fix 4: non-.yaml filename returns 400
    def test_non_yaml_filename_blocked(self):
        response = client.get(f"/download/{_VALID_RUN_ID}/claims.txt")
        assert response.status_code == 400
        assert "filename" in response.json()["detail"].lower()

    # Fix 4: filename that is not a plain basename is blocked
    def test_path_traversal_in_filename_blocked(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        # A URL-encoded slash (%2F) in the filename is decoded by FastAPI's router
        # before reaching the endpoint — the router returns 404 (no route match),
        # which also blocks access. Assert both 400 and 404 are acceptable.
        response = client.get(f"/download/{_VALID_RUN_ID}/..%2Fsecret.yaml")
        assert response.status_code in (400, 404)

    def test_returns_404_for_missing_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        response = client.get(f"/download/{_VALID_RUN_ID}/claims.yaml")
        assert response.status_code == 404

    def test_returns_file_when_exists(self, tmp_path, monkeypatch):
        output_dir = tmp_path / _VALID_RUN_ID / "output"
        output_dir.mkdir(parents=True)
        yaml_file = output_dir / "claims.yaml"
        yaml_file.write_text("slug: claims\n", encoding="utf-8")

        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        response = client.get(f"/download/{_VALID_RUN_ID}/claims.yaml")
        assert response.status_code == 200
        assert b"slug: claims" in response.content
