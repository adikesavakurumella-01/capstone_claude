# Implementation Plan for EPIC EPMCDMETST-81159: Enhance SDLC Pipeline Usability and Auditability

**Recommended Execution Order:**  
1. EPMCDMETST-81160 (FastAPI endpoints)  
2. EPMCDMETST-81161 (SQLite run history)  
3. EPMCDMETST-81162 (Web UI)  
4. EPMCDMETST-81163 (Duplicate-ID detection)  
5. EPMCDMETST-81164 (lh_extractor.py test coverage)

---

## EPMCDMETST-81160: Add FastAPI Endpoints for Pipeline Operations
- [ ] Create FastAPI app for upload, run, fetch endpoints
- [ ] Endpoint to upload .docx (save to (NEW) uploads/)
- [ ] Endpoint to trigger pipeline (invoke existing CLI logic)
- [ ] Endpoint to fetch run results (from per-run output folder)
- **Depends on:** None
- **Files:** (NEW) app/main.py, (NEW) uploads/, src/ (reuse), stories/EPMCDMETST-81159/tests/
- **Risks:** File upload security, large file handling
- **Test:** Pytest/pytest-bdd API tests in stories/EPMCDMETST-81159/tests/

## EPMCDMETST-81161: Implement SQLite Run History for Pipeline Auditing
- [ ] Add sqlite3 DB for run metadata (NEW) app/db.py
- [ ] Log each run (input, status, output path, timestamp)
- [ ] Endpoint to list/query runs
- **Depends on:** EPMCDMETST-81160
- **Files:** (NEW) app/db.py, (NEW) app/models.py, (NEW) migrations/, stories/EPMCDMETST-81159/tests/
- **Risks:** DB concurrency, schema evolution
- **Test:** Pytest DB tests, API run history queries

## EPMCDMETST-81162: Create Web UI for Pipeline Interaction
- [ ] Jinja2 templates for upload, run list, report/YAML download
- [ ] Integrate with FastAPI endpoints
- [ ] Static assets (NEW) app/static/
- **Depends on:** EPMCDMETST-81160, EPMCDMETST-81161
- **Files:** (NEW) app/templates/, (NEW) app/static/, app/main.py, stories/EPMCDMETST-81159/tests/
- **Risks:** Template security, browser compatibility
- **Test:** Playwright UI tests, Gherkin features

## EPMCDMETST-81163: Add Duplicate-ID Detection to Pipeline
- [ ] Add duplicate-ID check in pipeline logic (src/)
- [ ] Flag/abort on duplicates, error reporting to API/UI
- **Depends on:** EPMCDMETST-81160
- **Files:** src/, stories/EPMCDMETST-81159/tests/
- **Risks:** False positives, performance on large docs
- **Test:** Pytest for duplicate/unique cases

## EPMCDMETST-81164: Bring src/lh_extractor.py Under Test Coverage
- [ ] Remove "omit = src/lh_extractor.py" from pyproject.toml
- [ ] Write tests for src/lh_extractor.py in stories/EPMCDMETST-81159/tests/
- **Depends on:** None
- **Files:** src/lh_extractor.py, pyproject.toml, stories/EPMCDMETST-81159/tests/
- **Risks:** Low coverage, refactor needs
- **Test:** Pytest, coverage must remain >80%

---

## Cross-Cutting
- **requirements.txt/pyproject.toml:** Add fastapi, uvicorn, python-multipart, jinja2, httpx, pytest-bdd, playwright
- **Build script:** Add "playwright install"
- **Gherkin features:** stories/EPMCDMETST-81159/tests/features/
- **Playwright UI tests:** stories/EPMCDMETST-81159/tests/ui/
- **Run locally:** uvicorn app.main:app --reload

## Stack Decisions
- Web UI: FastAPI + Jinja2 (no Node)
- DB: sqlite3 (stdlib)

## Protected-file Risk
- Never overwrite data/output/product-development-and-pricing.yaml or any existing data/output/ file. API runs write to (NEW) data/output/runs/<run_id>/.
- Any changes to CLAUDE.md, .claude/, or hooks must be explicitly listed.

## Special for EPMCDMETST-81164
- Remove omit for src/lh_extractor.py and add tests in the same commit. Coverage must not drop below 80%.