# High-Level Design – EPIC EPMCDMETST-81159

## Major Modules

- **app/main.py:** FastAPI app with endpoints for upload, run, fetch, and UI.
- **app/db.py:** SQLite integration for run history.
- **app/templates/:** Jinja2 templates for web UI.
- **app/static/:** Static assets for UI.
- **src/:** Pipeline logic, including duplicate-ID detection.
- **stories/EPMCDMETST-81159/tests/:** Pytest, Playwright, Gherkin features.

## Key Flows

- **Upload:** User uploads .docx → FastAPI stores file → logs run in DB.
- **Run Pipeline:** User triggers run → FastAPI invokes pipeline → output stored.
- **Fetch Results:** User/API requests results → FastAPI returns output.
- **Run History:** FastAPI queries SQLite for run metadata.
- **Web UI:** FastAPI renders templates for upload, run list, result viewing.
- **Duplicate-ID Detection:** Pipeline checks for duplicate IDs before output.

## Integration Points

- FastAPI endpoints call pipeline logic and DB.
- Web UI interacts via FastAPI.
- Tests validate API/UI and DB.

## Security

- File upload validation.
- No overwrite of protected files.
- API/UI access controls (future).

---
