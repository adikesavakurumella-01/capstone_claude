# High-Level Design: EPIC EPMCDMETST-81134

## Main Modules
- **src/api.py**: FastAPI endpoints for upload, run, results, UI.
- **src/db.py**: SQLite operations for run history.
- **src/validator.py**: YAML validation, duplicate-ID detection.
- **src/lh_extractor.py**: Extraction logic (now under test coverage).
- **templates/**: Jinja2 HTML for UI.

## Key Flows
- Upload .docx → Store file → Trigger pipeline → Save YAMLs → Validate → Store run info → Show results/UI
- Run history: List, filter, retrieve details via API/UI
- Validation: Duplicate-ID errors shown in report/download

## Security & Constraints
- Immutable outputs: Existing data/output/* never modified
- Per-run folders: data/output/runs/<run_id>/
- Coverage: ≥80% for all modules

## Integration Points
- FastAPI ↔ Pipeline Engine
- FastAPI ↔ SQLite
- FastAPI ↔ Validator
- FastAPI ↔ Jinja2 templates

**EPIC:** EPMCDMETST-81134
