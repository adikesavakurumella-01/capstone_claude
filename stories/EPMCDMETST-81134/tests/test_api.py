"""Tests for src/api.py JSON endpoints — EPMCDMETST-81135."""
from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yaml
from fastapi.testclient import TestClient

from src.api import RUNS_DIR, app

client = TestClient(app)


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

    def test_upload_stores_file_in_run_dir(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
        response = client.post(
            "/upload",
            files={"file": ("myfile.docx", io.BytesIO(_docx_bytes()), "application/octet-stream")},
        )
        run_id = response.json()["run_id"]
        assert (tmp_path / run_id / "myfile.docx").exists()


# ---------------------------------------------------------------------------
# POST /run/{run_id}
# ---------------------------------------------------------------------------

class TestTriggerPipelineEndpoint:
    def _setup_run(self, tmp_path: Path, run_id: str) -> Path:
        run_dir = tmp_path / run_id
        run_dir.mkdir(parents=True)
        (run_dir / "doc.docx").write_bytes(_docx_bytes())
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
        monkeypatch.setattr(
            "src.api.parse_and_generate",
            lambda src, out: [output_yaml],
        )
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
    def test_returns_404_for_unknown_run(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: None)
        response = client.get("/runs/unknown-id")
        assert response.status_code == 404

    def test_returns_run_details(self, monkeypatch):
        run = {
            "run_id": "r1",
            "filename": "a.docx",
            "timestamp": "2026-01-01T10:00:00",
            "status": "completed",
            "validation_report": [],
            "result_files": ["claims.yaml"],
        }
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: run)
        response = client.get("/runs/r1")
        assert response.status_code == 200
        assert response.json()["run_id"] == "r1"


# ---------------------------------------------------------------------------
# GET /download/{run_id}/{filename}
# ---------------------------------------------------------------------------

class TestDownloadEndpoint:
    def test_returns_404_for_missing_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        response = client.get("/download/run-999/claims.yaml")
        assert response.status_code == 404

    def test_returns_file_when_exists(self, tmp_path, monkeypatch):
        run_id = "run-dl"
        output_dir = tmp_path / run_id / "output"
        output_dir.mkdir(parents=True)
        yaml_file = output_dir / "claims.yaml"
        yaml_file.write_text("slug: claims\n", encoding="utf-8")

        monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
        response = client.get(f"/download/{run_id}/claims.yaml")
        assert response.status_code == 200
        assert b"slug: claims" in response.content
