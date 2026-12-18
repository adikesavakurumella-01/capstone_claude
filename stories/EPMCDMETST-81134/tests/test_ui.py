"""Tests for HTML UI routes in src/api.py — EPMCDMETST-81137."""
from __future__ import annotations

from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


class TestIndexRoute:
    def test_returns_200(self, monkeypatch):
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: [])
        response = client.get("/")
        assert response.status_code == 200

    def test_returns_html_content_type(self, monkeypatch):
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: [])
        response = client.get("/")
        assert "text/html" in response.headers["content-type"]

    def test_contains_upload_form(self, monkeypatch):
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: [])
        response = client.get("/")
        assert b"Upload" in response.content
        assert b".docx" in response.content

    def test_shows_runs_in_table(self, monkeypatch):
        runs = [
            {
                "run_id": "abc-def-123",
                "filename": "lh_doc.docx",
                "timestamp": "2026-01-01T10:00:00",
                "status": "completed",
            }
        ]
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: runs)
        response = client.get("/")
        assert b"lh_doc.docx" in response.content
        assert b"completed" in response.content

    def test_shows_empty_state_when_no_runs(self, monkeypatch):
        monkeypatch.setattr("src.api._db.list_runs", lambda **kw: [])
        response = client.get("/")
        assert b"No runs yet" in response.content


class TestRunDetailRoute:
    def _make_run(self, status: str = "completed") -> dict:
        return {
            "run_id": "test-run-id-001",
            "filename": "doc.docx",
            "timestamp": "2026-01-01T12:00:00",
            "status": status,
            "result_files": ["data/output/runs/r1/output/claims.yaml"],
            "validation_report": [],
        }

    def test_returns_200_for_existing_run(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: self._make_run())
        response = client.get("/runs/test-run-id-001/view")
        assert response.status_code == 200

    def test_returns_html_content_type(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: self._make_run())
        response = client.get("/runs/test-run-id-001/view")
        assert "text/html" in response.headers["content-type"]

    def test_returns_404_for_unknown_run(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: None)
        response = client.get("/runs/nonexistent/view")
        assert response.status_code == 404

    def test_shows_run_metadata(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: self._make_run())
        response = client.get("/runs/test-run-id-001/view")
        assert b"doc.docx" in response.content
        assert b"completed" in response.content

    def test_shows_download_links_for_result_files(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: self._make_run())
        response = client.get("/runs/test-run-id-001/view")
        assert b"Download" in response.content
        assert b"claims.yaml" in response.content

    def test_shows_no_errors_message_when_validation_passed(self, monkeypatch):
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: self._make_run())
        response = client.get("/runs/test-run-id-001/view")
        assert b"No validation errors" in response.content

    def test_shows_validation_errors_when_present(self, monkeypatch):
        run = self._make_run(status="failed")
        run["validation_report"] = ["claims.yaml: duplicate id 'intake'"]
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: run)
        response = client.get("/runs/test-run-id-001/view")
        assert b"duplicate id" in response.content

    def test_shows_no_files_message_when_no_results(self, monkeypatch):
        run = self._make_run(status="failed")
        run["result_files"] = None
        monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: run)
        response = client.get("/runs/test-run-id-001/view")
        assert b"No output files" in response.content
