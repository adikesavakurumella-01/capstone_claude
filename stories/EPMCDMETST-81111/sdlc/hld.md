High Level Design (HLD)
----------------------

EPIC EOMCDMETST-81111

** Components *
- FastAPI Backend (src/api.py)
    * - Endpoints: Upload, Trigger Pipeline, Fetch Results, Run History
- Pipeline Engine (src/run_pipeline.py)
    * - Processes uploaded .docx files, generates YAML, validation report
- Validator (src/validator.py)
    * - Checks for duplicate ID.s, produces validation output
- Persistence Layer (src/persistence.py)
    * - Stores run metadata in SQLite
- Web UI(src/web.py, src/templates/)
    * - Jinja2 templates for upload, runs list, validation report, download
- SQLite DB (data/pipeline_runs.db)
    * - Tracks run history: id, timestamp, status, input file, output location, validation report path

