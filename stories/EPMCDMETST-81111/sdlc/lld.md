Low Level Design (LLD)
-----------------------------------

EMCDMETST-81111

FastAPI Modules & API Contract
----------------------------

src/api.py
- 'POST {/upload}'
    - Request: multipart/form-data (.docx file)
    - Response: { "run_id": "<uuid>", "status": "uploaded" }
- 'POST {/run/{run_id}'}
    - Request: { }
    - Response: { "run_id": "<uuid>", "status": "processing" }
- 'GET /result/{run_id}'
    - Response: { "run_id": "<uuid>", "status": "completed", "yaml_url": "<url>", "validation_report": "<url>" }
- 'GET /runs'
    - Response: [ { "run_id": "<uuid>", "timestamp": "<iso>", "status": "completed", ... }, ... ]
- 'GET /validation/{run_id}'
    - Response: { "run_id": "<uuid>", "validation_report": "<report>" }
- 'GET /download/{run_id}'
    - Response: YAML file (Content-Disposition: attachment)


SQLite Schema
---------------------------------

CREATE TABLE pipeline_runs (
    run_id TEXT PRIMARY,
    timestamp TEXT,
    status TEXT,
    input_file TEXT,
    output_yaml TEXT,
    validation_report TEXT);


Module Structure
--------------------------------

- src/api.py: FastAPI endpoints, integrates with persistence and pipeline
- src/persistence.py: SQLite CFUD for pipeline_runs
- src/run_pipeline.py: Orchestrates ETL, calls validator, writes YAML
- src/validator.py: Duplicate ID detection, validation output
- src/web.py: FastAPI/Jinja2 web routes
- src/templates/: HTML components for UI 

