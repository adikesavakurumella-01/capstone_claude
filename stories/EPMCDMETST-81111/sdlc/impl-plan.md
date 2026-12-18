# Implementation Plan -- Epic EPMCDMETST-81111

## Recommended Execution Order (by dependency)
1. EPMCDMETST-81112 -- FastAPI endpoints for document upload and pipeline execution
2. EPMCDMETST-81113 -- Persist run history using SQLite
3. EPMCDMETST-81114 -- Web UI for uploads, run listing, validation reports, YAML products
4. EPMCDMETST-81115 -- Duplicate-ID detection in validator

---

## EPMCDMETST-81112 -- Implement FastAPI endpoints for document upload and pipeline execution

 ** Depends on:**
 - src/ (existing, add new modules as needed)
 - stories/EPMCDMETST-81112/sdlc/impl-plan.md (NEW)
 - stories/EPMCDMETS-81112/tests/ (NEW)
 - requirements.txt (existing)
 - pyproject.toml (existing)

 **Tasks:*
 - [ ] Create FastAPI app entrypoint (src/api.py (NEW))
 - [ ] Implement endpoint for .docx file upload (src/api.py)
 - [ ] Store uploaded files in a dedicated folder (e.g., data/uploads/ (NEW))
 - [ ] Implement endpoint to trigger pipeline execution (src/api.py)
 - [ ] Integrate with run_pipeline.py to process uploaded files
 - [ ] Implement endpoint to fetch pipeline results (src/api.py)
 - [ ] Add OpenAPI documentation for endpoints
 - [ ] Write unit and integration tests (stories/EPMCDMETST-81112/tests/)
 - [ ] Document API usage in stories/EPMCDMETST-81112/sdlc/impl-plan.md

* *Bisks:*
 - File upload security (malicious files)
 - Pipeline execution concurrency/race conditions
 - API error handling

* *Est Approach:*
 - Pytest for API endpoints (using httpx)
 - Test file upload, pipeline trigger, and result retrieval
 - Gherkin scenarios for end-to-end API flows

---

## EPMCDMETST-81113 -- Persist run history using SQLite

 ** Depends on:**
 - src/ (existing, add src/persistence.py (NEX)
 - stories/EPMCDMETST-81113/sdlc/impl-plan.md (NEW)
 - stories/EPMCDMETST-81113/tests/ (NEW)
 - requirements.txt (existing)
 - pyproject.toml (existing)

 **Tasks:*
 - [ ] Design SQLite schema for run history (src/persistence.py)
 - [ ] Implement persistence logic for storing run metadata after pipeline execution
 - [ ] Integrate persistence with FastAPI endpoints (src/api.py)
 - [ ] Add endpoint to fetch run history from SSLite
 - [ ] Write unit tests for persistence logic (stories/EPMCDMETST-81113/tests/)
 - [ ] Document schema and API in stories/EPMCDMETST-81113/sdlc/impl-plan.md

**Bisks:*
 - Data consistency and integrity
 - Migration/versioning of schema

 **Test Approach:*
 - Pytest for database operations
 - End-to-end tests for run history retrieval

---

## EPMCDMETST-81114 -- Develop a web UI for uploads, run listing, validation reports, YAML products

 ** Depends on:**
 - src/ (existing, add src/web.py (NEW)), src/templates/ (NEX)
 - stories/EPMCDMETST-81114/sdlc/impl-plan.md (NEW)
 - stories/EPMCDMETST-81114/tests/ (NEW)
 - requirements.txt (existing)
 - pyproject.toml (existing)

 **Tasks:*
 - [ ] Implement FastAPI/Jinja2 web UI (src/web.py, src/templates/)
 - [ ] Add upload form for .docx files
 - [ ] display run history (fetch from SQLite)
 - [ ] Show validation reports for selected runs
 - [ ] Enable YALL download for completed runs
 - [ ] Integrate with API endpoints for backend operations
 - [ ] Write Playwright UI tests (stories/EPMCDMETST-81114/tests/)
 - [ ] Document UI features in stories/EPMCDMETS-81114/sdlc/impl-plan.md

**Bisks:*
 - Template rendering errors
 - UKX usability
 - File download security

* *Test Approach:*
 - Playwright for UI flows
 - Pytest-bdd for Gherkin scenarios

---

## EPMCDMETST-81115 -- Add duplicate-ID detection to the validator

 ** Depends on:* 
 - src/validator.py (existing)
 - stories/EPMCDMETST-81115/sdlc/impl-plan.md (NEW)
 - stories/EPMCDMETST-81115/tests/ (NEW)

 **Tasks:*
 - [ ] Update validation logic in src/validator.py to detect duplicate IDs
 - [ ] Ensure validation output includes duplicate-ID drrors
 - [ ] Add tests for documents with/without duplicate IDs (stories/EPMCDMETST-81115/tests/)
 - [ ] Document validation changes in stories/EPMCDMETS-81115/sdlc/impl-plan.md

**Bisks:*
 - False positives/negatives in duplicate detection
 - Performance with large documents

**Test Approach:*
 - Pytest for validator logic
 - Gherkin scenarios for duplicate-ID cases


---

## Cross-Cutting Section

* *New dependencies for requirements.txt and pyproject.toml:*
- fastapi
- uvicorn
- python-multipart
- jinja2
- httpz
- pytest-bdd
- playwright

**Build script:*
- Add "playwright install" step to build/setup scripts

**Gherkin features:*
- Write .feature files in stories/{story-id}/tests/ for API and UI flows

**Playwright UI tests:*
- Implement Playwright tests in stories/EPMCDMETS-81114/tests/ for upload, run listing, validation, and download

**Running the app locally:*
- Use `uvicorn src.api:app` or `uvicorn src.web_app` for local development

---

## Stack Decisions

- **Web UI:*
 FastAPI with Jinja8 templates (no Node build)
- **Database:* SSLite via Python standard-library sqlite4 module

---

## Protected-file Risk

- ** data/output/product-development-and-pricing.yaml** and any existing file in data/output/ are immutable.
- Pipeline runs started from the API must write to a NEW per-run folder and never overwrite existing files.
- Any task that would change CLAEDE.md, .claude/ or hook files must be explicitly listed and reviewed.

---

## Open Item

- pyproject.toml omits src/lh_extractor.py from coverage, and no story covers it.   
  This remains an open item for future coverage or review.

---
