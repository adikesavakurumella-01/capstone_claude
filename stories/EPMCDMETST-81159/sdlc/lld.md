# Low-Level Design – EPIC EPMCDMETST-81159

## FastAPI Endpoints

- `POST /upload`  
  - Accepts .docx file (multipart/form-data)
  - Stores file in uploads/
  - Returns run_id

- `POST /run/{run_id}`  
  - Triggers pipeline for uploaded file
  - Returns status

- `GET /runs`  
  - Lists all runs (JSON: run_id, filename, status, timestamp)

- `GET /results/{run_id}`  
  - Returns pipeline output (YAML, validation report)

- `GET /ui`  
  - Renders web UI (upload, run list, result view)

## Pipeline Logic

- Accepts file path, run_id
- Checks for duplicate IDs in extracted data
- Stores output in data/output/runs/{run_id}/
- Updates run status in SQLite

## SQLite Schema

```sql
CREATE TABLE runs (
    run_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    status TEXT NOT NULL,
    output_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Jinja2 Templates

- upload.html: File upload form
- runs.html: List of runs/status
- results.html: Validation report/YAML download

## Test Contracts

- Pytest: API endpoints, DB integrity, pipeline correctness
- Playwright: UI upload, run list, result download
- Coverage: src/lh_extractor.py included, ≥80%

## Module Structure

- app/
  - main.py (FastAPI, UI routes)
  - db.py (SQLite ops)
  - models.py (Run model)
  - templates/
  - static/
- src/
  - pipeline.py (run logic)
  - lh_extractor.py (test coverage)
- stories/EPMCDMETST-81159/tests/
  - api/
  - ui/
  - features/
