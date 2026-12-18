# Implementation Plan for EPIC EPMCDMETST-81134: Pipeline Usability and Quality Enhancements

**Recommended Execution Order:**  
1. EPMCDMETST-81139 (test coverage)  
2. EPMCDMETST-81138 (YAML validation)  
3. EPMCDMETST-81135 (FastAPI endpoints)  
4. EPMCDMETST-81136 (SQLite run history)  
5. EPMCDMETST-81137 (Web UI)

## EPMCDMETST-81139: Bring src/lh_extractor.py under test coverage
- [x] Remove "omit = src/lh_extractor.py" from pyproject.toml
- [x] Write unit tests for src/lh_extractor.py in stories/EPMCDMETST-81134/tests/ (NEW)
- [x] Ensure coverage ≥80% — 53 tests, 100% lh_extractor coverage, 96% total
- **Depends on:** None
- **Files:** src/lh_extractor.py, pyproject.toml, stories/EPMCDMETST-81134/tests/ (NEW)
- **Risks:** Low coverage may block pipeline
- **Test approach:** pytest, coverage report

## EPMCDMETST-81138: Add duplicate-ID detection to YAML validation
- [x] Enhance validator in src/validator.py to detect/report duplicate IDs
- [x] Add tests in stories/EPMCDMETST-81134/tests/ (NEW) — 16 tests
- **Depends on:** None
- **Files:** src/validator.py, stories/EPMCDMETST-81134/tests/ (NEW)
- **Risks:** YAML structure complexity
- **Test approach:** pytest with sample YAMLs

## EPMCDMETST-81135: Add FastAPI endpoints for pipeline operations
- [x] Create src/api.py (NEW) with endpoints: upload .docx, trigger pipeline, fetch results
- [x] Integrate file upload, run orchestration, result retrieval
- [x] Add tests in stories/EPMCDMETST-81134/tests/ (NEW) — 15 tests
- **Depends on:** EPMCDMETST-81139, EPMCDMETST-81138
- **Files:** src/api.py (NEW), stories/EPMCDMETST-81134/tests/ (NEW)
- **Risks:** File handling, concurrency
- **Test approach:** httpx, pytest

## EPMCDMETST-81136: Implement SQLite run history for pipeline executions
- [x] Create src/db.py (NEW) for SQLite ops
- [x] Update pipeline to log runs/results to SQLite (via api.py trigger)
- [x] Add tests in stories/EPMCDMETST-81134/tests/ (NEW) — 12 tests
- **Depends on:** EPMCDMETST-81135
- **Files:** src/db.py (NEW), stories/EPMCDMETST-81134/tests/ (NEW)
- **Risks:** Data consistency, migration
- **Test approach:** pytest with temp DB

## EPMCDMETST-81137: Develop Web UI for pipeline interaction
- [x] Create templates/ (NEW) for Jinja2 HTML — index.html, run_detail.html
- [x] Extend src/api.py for HTML routes — GET /, GET /runs/{id}/view
- [x] Add UI tests via FastAPI TestClient in stories/EPMCDMETST-81134/tests/ (NEW) — 13 tests
      Note: Playwright browser tests deferred — require browser driver install (see scripts/build.sh)
- **Depends on:** EPMCDMETST-81135, EPMCDMETST-81136
- **Files:** templates/ (NEW), src/api.py, stories/EPMCDMETST-81134/tests/ (NEW)
- **Risks:** UI usability, file download security
- **Test approach:** Playwright, pytest-bdd

## Cross-Cutting
- **requirements.txt/pyproject.toml:** Add fastapi, uvicorn, python-multipart, jinja2, httpx, pytest-bdd, playwright
- **Build script:** Add "playwright install"
- **Gherkin features:** Write in stories/EPMCDMETST-81134/tests/ (NEW)
- **Run locally:** `uvicorn src.api:app --reload`

## Stack Decisions
- **Web UI:** FastAPI + Jinja2 templates (no Node)
- **DB:** SQLite via stdlib sqlite3

## Protected-file Risk
- **Immutable:** data/output/product-development-and-pricing.yaml and all existing data/output/*
- **Pipeline runs:** Write to new per-run folders (e.g., data/output/runs/<run_id>/)
- **No changes:** CLAUDE.md, .claude/, hooks unless updating documentation for new API/UI

## Coverage Story
- Remove omit for src/lh_extractor.py and add tests in the same commit to maintain coverage ≥80%.