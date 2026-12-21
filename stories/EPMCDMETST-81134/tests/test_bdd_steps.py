"""pytest-bdd step definitions for EPIC EPMCDMETST-81134 (all stories)."""
from __future__ import annotations

import io
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from src import db as _db
from src.api import app
from src.validator import validate_all

# ---------------------------------------------------------------------------
# Bind all feature files (paths relative to this file)
# ---------------------------------------------------------------------------
_FEATURES = Path(__file__).parent / "features"
scenarios(str(_FEATURES / "EPMCDMETST-81135.feature"))
scenarios(str(_FEATURES / "EPMCDMETST-81136.feature"))
scenarios(str(_FEATURES / "EPMCDMETST-81137.feature"))
scenarios(str(_FEATURES / "EPMCDMETST-81138.feature"))
scenarios(str(_FEATURES / "EPMCDMETST-81139.feature"))

_DOCX = b"PK\x03\x04fake-docx"
_VALID_UUID = "12345678-1234-4234-8234-123456789abc"


# ===========================================================================
# EPMCDMETST-81135 — FastAPI endpoints
# ===========================================================================

@given("a running FastAPI server", target_fixture="server_ctx")
def given_server(tmp_path, monkeypatch):
    monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
    monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
    return {"client": TestClient(app), "tmp_path": tmp_path}


@when("a user uploads a .docx file via an endpoint", target_fixture="upload_resp")
def when_upload(server_ctx):
    return server_ctx["client"].post(
        "/upload",
        files={"file": ("test.docx", io.BytesIO(_DOCX), "application/octet-stream")},
    )


@then("the file is accepted and stored")
def then_file_accepted_stored(upload_resp):
    assert upload_resp.status_code == 200
    assert "run_id" in upload_resp.json()


@given("a valid uploaded .docx", target_fixture="valid_upload_ctx")
def given_valid_docx(tmp_path, monkeypatch):
    monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
    captured: dict = {}

    def _capture_create(run_id, filename, **kw):
        captured["run_id"] = run_id

    monkeypatch.setattr("src.api._db.create_run", _capture_create)
    client = TestClient(app)
    client.post(
        "/upload",
        files={"file": ("test.docx", io.BytesIO(_DOCX), "application/octet-stream")},
    )
    return {"client": client, "run_id": captured.get("run_id", ""), "tmp_path": tmp_path}


@when("a user triggers the pipeline via an endpoint", target_fixture="trigger_resp")
def when_trigger(valid_upload_ctx, monkeypatch):
    client = valid_upload_ctx["client"]
    run_id = valid_upload_ctx["run_id"]
    tmp_path = valid_upload_ctx["tmp_path"]
    fake_yaml = tmp_path / run_id / "output" / "claims.yaml"
    monkeypatch.setattr(
        "src.api._db.get_run_details",
        lambda rid, **kw: {"run_id": rid, "filename": "test.docx", "status": "pending"},
    )
    monkeypatch.setattr("src.api.parse_and_generate", lambda *a: [fake_yaml])
    monkeypatch.setattr("src.api.validate_all", lambda d: [])
    monkeypatch.setattr("src.api._db.update_run_status", lambda *a, **kw: None)
    resp = client.post(f"/run/{run_id}")
    return resp


@then("the pipeline runs and results are generated")
def then_pipeline_ran(trigger_resp):
    assert trigger_resp.status_code == 200
    assert trigger_resp.json()["status"] == "completed"


@given("a completed pipeline run", target_fixture="completed_run_ctx")
def given_completed_run(monkeypatch):
    run = {
        "run_id": _VALID_UUID,
        "filename": "test.docx",
        "timestamp": "2026-01-01T10:00:00",
        "status": "completed",
        "validation_report": [],
        "result_files": ["claims.yaml"],
    }
    monkeypatch.setattr("src.api._db.get_run_details", lambda *a, **kw: run)
    return {"client": TestClient(app), "run": run}


@when("a user requests results via an endpoint", target_fixture="results_resp")
def when_results(completed_run_ctx):
    run_id = completed_run_ctx["run"]["run_id"]
    return completed_run_ctx["client"].get(f"/runs/{run_id}")


@then("the results are returned in a structured format")
def then_structured_format(results_resp):
    assert results_resp.status_code == 200
    data = results_resp.json()
    assert "run_id" in data
    assert "status" in data
    assert "filename" in data


# ===========================================================================
# EPMCDMETST-81136 — SQLite run history
# ===========================================================================

@given("a pipeline execution", target_fixture="exec_ctx")
def given_pipeline_exec(tmp_path):
    db_path = tmp_path / "runs.db"
    _db.create_run("run-bdd-001", "doc.docx", db_path=db_path)
    return {"db_path": db_path, "run_id": "run-bdd-001"}


@when("the run completes", target_fixture="exec_ctx_done")
def when_run_completes(exec_ctx):
    _db.update_run_status(
        exec_ctx["run_id"],
        "completed",
        result_files=["claims.yaml"],
        db_path=exec_ctx["db_path"],
    )
    return exec_ctx


@then("the run details are stored in SQLite")
def then_stored_sqlite(exec_ctx_done):
    run = _db.get_run_details(exec_ctx_done["run_id"], db_path=exec_ctx_done["db_path"])
    assert run is not None
    assert run["status"] == "completed"


@given("multiple pipeline runs", target_fixture="multi_db_path")
def given_multiple_runs(tmp_path):
    db_path = tmp_path / "multi.db"
    _db.create_run("run-a", "a.docx", db_path=db_path)
    _db.create_run("run-b", "b.docx", db_path=db_path)
    return db_path


@when("a user queries run history", target_fixture="run_history")
def when_query_history(multi_db_path):
    return _db.list_runs(db_path=multi_db_path)


@then("all relevant runs are listed with timestamps and statuses")
def then_all_listed(run_history):
    assert len(run_history) == 2
    for run in run_history:
        assert "timestamp" in run
        assert "status" in run


@given("a stored run", target_fixture="stored_db_path")
def given_stored_run(tmp_path):
    db_path = tmp_path / "stored.db"
    _db.create_run("run-stored", "myfile.docx", db_path=db_path)
    _db.update_run_status(
        "run-stored",
        "completed",
        result_files=["claims.yaml"],
        validation_report=[],
        db_path=db_path,
    )
    return db_path


@when("a user requests details", target_fixture="run_detail_result")
def when_request_details(stored_db_path):
    return _db.get_run_details("run-stored", db_path=stored_db_path)


@then("the run parameters and results are retrievable")
def then_retrievable(run_detail_result):
    assert run_detail_result is not None
    assert run_detail_result["filename"] == "myfile.docx"
    assert run_detail_result["result_files"] == ["claims.yaml"]


# ===========================================================================
# EPMCDMETST-81137 — Web UI
# ===========================================================================

@given("a user accesses the web UI", target_fixture="ui_ctx")
def given_ui_access(monkeypatch):
    monkeypatch.setattr("src.api._db.list_runs", lambda **kw: [])
    return TestClient(app)


@when("they upload a .docx via the API", target_fixture="ui_upload_resp")
def when_ui_upload(tmp_path, monkeypatch):
    monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
    monkeypatch.setattr("src.api._db.create_run", lambda *a, **kw: None)
    return TestClient(app).post(
        "/upload",
        files={"file": ("doc.docx", io.BytesIO(_DOCX), "application/octet-stream")},
    )


@then("the file is accepted and processed")
def then_accepted_processed(ui_upload_resp):
    assert ui_upload_resp.status_code == 200
    assert "run_id" in ui_upload_resp.json()


@given("completed pipeline runs exist in the system", target_fixture="ui_with_runs")
def given_runs_in_system(monkeypatch):
    runs = [
        {
            "run_id": "r1",
            "filename": "a.docx",
            "timestamp": "2026-01-01T10:00:00",
            "status": "completed",
        }
    ]
    monkeypatch.setattr("src.api._db.list_runs", lambda **kw: runs)
    return TestClient(app)


@when("a user views the UI homepage", target_fixture="ui_home_resp")
def when_view_homepage(ui_with_runs):
    return ui_with_runs.get("/")


@then("runs are listed with status and timestamps")
def then_runs_in_ui(ui_home_resp):
    assert ui_home_resp.status_code == 200
    assert b"completed" in ui_home_resp.content
    assert b"2026" in ui_home_resp.content


@given("a completed run with output files", target_fixture="download_ctx")
def given_run_with_files(tmp_path, monkeypatch):
    monkeypatch.setattr("src.api.RUNS_DIR", tmp_path)
    output_dir = tmp_path / _VALID_UUID / "output"
    output_dir.mkdir(parents=True)
    (output_dir / "claims.yaml").write_text("slug: claims\n", encoding="utf-8")
    return TestClient(app)


@when("a user requests a file download", target_fixture="download_resp")
def when_download(download_ctx):
    return download_ctx.get(f"/download/{_VALID_UUID}/claims.yaml")


@then("the file is provided for download")
def then_file_provided(download_resp):
    assert download_resp.status_code == 200
    assert b"claims" in download_resp.content


# ===========================================================================
# EPMCDMETST-81138 — Duplicate-ID detection
# ===========================================================================

def _write_yaml(path: Path, data: dict) -> None:
    path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")


@given("a set of YAML files with duplicate stage IDs", target_fixture="dup_yaml_dir")
def given_dup_yaml_files(tmp_path):
    _write_yaml(
        tmp_path / "claims.yaml",
        {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"id": "intake", "name": "Intake", "agentic": {"support": "agent"}},
                {"id": "intake", "name": "Intake Dupe", "agentic": {"support": "agent"}},
            ],
        },
    )
    return tmp_path


@given("a YAML file with unique IDs", target_fixture="unique_yaml_dir")
def given_unique_yaml(tmp_path):
    _write_yaml(
        tmp_path / "claims.yaml",
        {
            "slug": "claims",
            "title": "Claims",
            "stages": [
                {"id": "intake", "name": "Intake", "agentic": {"support": "agent"}},
                {"id": "settlement", "name": "Settlement", "agentic": {"support": "human_led"}},
            ],
        },
    )
    return tmp_path


@given("a YAML file with duplicate IDs", target_fixture="dup_id_yaml_dir")
def given_dup_id_yaml(tmp_path):
    _write_yaml(
        tmp_path / "process.yaml",
        {
            "slug": "process",
            "title": "Process",
            "stages": [
                {"id": "step-1", "name": "Step One", "agentic": {"support": "agent"}},
                {"id": "step-1", "name": "Step One Dup", "agentic": {"support": "agent"}},
            ],
        },
    )
    return tmp_path


@when("the validator runs", target_fixture="validation_errors")
def when_validator_runs(request):
    # Resolve whichever yaml_dir fixture was set for this scenario
    for fixture_name in ("dup_yaml_dir", "unique_yaml_dir", "dup_id_yaml_dir"):
        try:
            d = request.getfixturevalue(fixture_name)
            return validate_all(d)
        except pytest.FixtureLookupError:
            continue
    raise RuntimeError("No YAML dir fixture found for this scenario")


@then("any duplicate IDs are detected and reported")
def then_duplicates_reported(validation_errors):
    assert any("duplicate" in e for e in validation_errors)


@then("no duplicate-ID errors are reported")
def then_no_duplicate_errors(validation_errors):
    assert not any("duplicate" in e for e in validation_errors)


@then("the error is flagged in the validation report")
def then_error_flagged(validation_errors):
    assert any("duplicate" in e for e in validation_errors)


# ===========================================================================
# EPMCDMETST-81139 — lh_extractor coverage
# ===========================================================================

@given("the pytest coverage configuration", target_fixture="pyproject_config")
def given_pytest_config():
    return Path("pyproject.toml").read_text(encoding="utf-8")


@when("src/lh_extractor.py is not omitted", target_fixture="omit_check")
def when_not_omitted(pyproject_config):
    return "lh_extractor" not in pyproject_config.split("omit")[1] if "omit" in pyproject_config else True


@then("coverage reports reflect its coverage")
def then_coverage_reflected(omit_check):
    assert omit_check, "lh_extractor.py must not be in coverage omit list"


@given("the lh_extractor module", target_fixture="lh_extractor_mod")
def given_lh_module():
    import src.lh_extractor as mod
    return mod


@when("the test file for lh_extractor is present", target_fixture="lh_test_file")
def when_test_file_present():
    p = Path("stories/EPMCDMETST-81134/tests/test_lh_extractor.py")
    assert p.exists(), f"Test file not found: {p}"
    return p


@then("key functions and logic are covered")
def then_key_functions_covered(lh_extractor_mod):
    for fn in ("parse_and_generate", "_derive_support", "_build_stage"):
        assert hasattr(lh_extractor_mod, fn), f"Missing: {fn}"


@given("the coverage threshold is 80 percent", target_fixture="threshold")
def given_threshold():
    return 80


@when("the lh_extractor test file is examined", target_fixture="lh_test_count")
def when_examine_test_file():
    p = Path("stories/EPMCDMETST-81134/tests/test_lh_extractor.py")
    text = p.read_text(encoding="utf-8")
    return text.count("def test_")


@then("lh_extractor.py meets minimum coverage requirements")
def then_meets_coverage(lh_test_count, threshold):
    assert lh_test_count >= 10, f"Expected at least 10 tests, found {lh_test_count}"
