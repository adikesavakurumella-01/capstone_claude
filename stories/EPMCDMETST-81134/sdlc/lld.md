# Low-Level Design: EPIC EPMCDMETST-81134

## Module Breakdown

### src/api.py
- POST /upload: Accept .docx, store in per-run folder, return run_id
- POST /run/{run_id}: Trigger pipeline, validate YAMLs, update run status
- GET /runs: List all runs (from SQLite)
- GET /runs/{run_id}: Run details, validation report, download links
- GET /: Web UI (Jinja2): upload, list runs, view reports, download YAMLs

### src/db.py
- Functions: create_run, update_run_status, list_runs, get_run_details
- Uses sqlite3, DB file: data/run_history.db

### src/validator.py
- validate_yaml(yaml_path): Checks structure, duplicate IDs, terminology
- Returns: validation report (dict/list)

### src/lh_extractor.py
- Extraction logic for pipeline (now fully tested)

### templates/
- upload.html, runs.html, run_detail.html, report.html

## API Contract (JSON)
- POST /upload: {file: .docx} → {run_id: str}
- POST /run/{run_id}: {} → {status: str, results: [file paths], validation: [errors]}
- GET /runs: {} → [{run_id, timestamp, status}]
- GET /runs/{run_id}: {} → {run_id, status, files, validation_report}
- GET /download/{run_id}/{file}: File download

## SQLite Schema
```sql
CREATE TABLE runs (
    run_id TEXT PRIMARY KEY,
    timestamp DATETIME,
    filename TEXT,
    status TEXT,
    validation_report TEXT,
    result_files TEXT
);
```
- result_files, validation_report: JSON-encoded

## Test Coverage
- stories/EPMCDMETST-81134/tests/: pytest, httpx, Playwright, coverage for all modules

**EPIC:** EPMCDMETST-81134