# Implementation Plan

## Overview

Build the Life & Health insurance process library pipeline in five phases: foundation (project
setup and data models), core pipeline components (ingestion, transform, generate, validate),
CLI entrypoints, unit tests, and integration. Each task is independently committable. Source
files (`data/source/`) must be present before T-03 (ingestion) can be exercised end-to-end,
but all other tasks can proceed without them using mock/fixture data.

---

## Task List

### Phase 1: Foundation

- [x] T-01: Project setup — scaffold directory structure and packaging config
  - **Files**: `pyproject.toml`, `requirements.txt`, `src/__init__.py`,
    `data/source/.gitkeep`, `data/output/.gitkeep`, `tests/__init__.py`
  - **Dependencies**: None
  - **Acceptance**: `pip install -e .` succeeds; `pytest --collect-only` runs without import errors;
    all directories exist in repo

- [x] T-02: Data models — define canonical Pydantic schema
  - **Files**: `src/models.py`
  - **Dependencies**: T-01
  - **Acceptance**:
    - `AIFit` enum has exactly 4 values: `ai_agent`, `agent_assisted`, `human_led`, `human_only`
    - `Activity.ai_fit`, `Activity.ai_fit_rationale`, `Activity.ai_fit_boundary` are non-Optional (required)
    - `Activity` content fields (`stakeholders`, `systems`, `decisions`, `inputs_outputs`, `key_controls`) are `Optional[str]` defaulting to `None`
    - `ProcessLibrary`, `Process`, `Step`, `Activity` instantiate correctly with minimal required fields
    - Attempting to create an `Activity` without `ai_fit` raises `ValidationError`

---

### Phase 2: Core Pipeline Components

- [ ] T-03: Document ingestion — DocxReader extracts raw process structure from `.docx`
  - **Files**: `src/ingestion.py`
  - **Dependencies**: T-01, T-02
  - **Acceptance**:
    - `DocxReader(path).extract()` returns a `dict` with keys `name`, `description`, `processes`
    - Raises `IngestionError` (not bare `Exception`) when no processes or activities are found
    - `IngestionError` message identifies the offending heading/paragraph
    - Works with a minimal fixture `.docx` created in tests (does not require real source file)

- [ ] T-04: Transformer — maps raw ingestion dict to validated Pydantic ProcessLibrary
  - **Files**: `src/transformer.py`
  - **Dependencies**: T-02, T-03
  - **Acceptance**:
    - `transform(raw_dict) → ProcessLibrary` succeeds for well-formed input
    - Missing optional content fields are coerced to `None` (not omitted)
    - Missing or invalid `ai_fit` raises `ValueError` with field path in message
    - Returns a fully-validated `ProcessLibrary` instance

- [ ] T-05: YAML generator — serialises ProcessLibrary to per-process YAML files
  - **Files**: `src/generator.py`
  - **Dependencies**: T-02, T-04
  - **Acceptance**:
    - `generate(library, output_dir)` writes one `.yaml` file per `Process` to `output_dir`
    - Field order in output YAML is deterministic and matches model field declaration order
    - Attempting to write a filename in `PROTECTED_FILES` raises `ValueError` before any file is written
    - `PROTECTED_FILES = {"product-development-and-pricing.yaml"}` is defined as a module constant
    - All written files pass `yaml.safe_load()` without error

- [ ] T-06: Validator — validate structure and terminology across all output YAMLs
  - **Files**: `src/validator.py`
  - **Dependencies**: T-02
  - **Acceptance**:
    - `validate_all(output_dir) → list[str]` returns empty list for valid files; returns error strings for each violation found
    - Checks: file is parseable, has `name`/`description`/`steps`, no activity missing `ai_fit`
    - `check_terminology(library) → list[str]` returns empty list when no forbidden terms found
    - Forbidden terms checked: `"automation"`, `"automated"`, `"already automated"` (case-insensitive)
    - Returns descriptive error strings including process name, step name, and field name

---

### Phase 3: CLI Entrypoints

- [ ] T-07: `run_pipeline.py` — end-to-end pipeline CLI
  - **Files**: `run_pipeline.py`
  - **Dependencies**: T-03, T-04, T-05
  - **Acceptance**:
    - `python run_pipeline.py --source-doc <path> --output-dir <path>` runs without error on a valid `.docx`
    - Prints progress: "Reading source document…", "Transforming…", "Generating YAML…", "Done. N files written."
    - Exits with code 1 and a clear message on `IngestionError` or `ValueError`
    - `--help` displays usage

- [ ] T-08: `validate_yaml.py` — YAML validation CLI
  - **Files**: `validate_yaml.py`
  - **Dependencies**: T-06
  - **Acceptance**:
    - `python validate_yaml.py --output-dir <path>` exits 0 when all YAMLs pass
    - Exits 1 and prints each violation when any check fails
    - Runs both `validate_all()` and `check_terminology()` checks
    - `--help` displays usage

---

### Phase 4: Unit Tests

- [ ] T-09: Test fixtures — shared pytest fixtures for all test modules
  - **Files**: `tests/conftest.py`
  - **Dependencies**: T-02
  - **Acceptance**:
    - `minimal_activity` fixture returns a valid `Activity` with all required fields
    - `minimal_process` fixture returns a `Process` with one step and one activity
    - `minimal_library` fixture returns a `ProcessLibrary` with one process
    - `sample_raw_dict` fixture returns a raw dict matching `DocxReader.extract()` output shape
    - All fixtures are session-scoped where safe

- [ ] T-10: Model tests — validate Pydantic model behaviour
  - **Files**: `tests/test_models.py`
  - **Dependencies**: T-02, T-09
  - **Acceptance**:
    - Activity rejects missing `ai_fit` with `ValidationError`
    - Activity rejects invalid `AIFit` value with `ValidationError`
    - Activity accepts `None` for all optional content fields
    - `AIFit` enum has exactly 4 members
    - `ProcessLibrary` with zero processes raises `ValidationError`

- [ ] T-11: Ingestion tests — DocxReader unit tests using fixture documents
  - **Files**: `tests/test_ingestion.py`
  - **Dependencies**: T-03, T-09
  - **Acceptance**:
    - Happy path: `DocxReader` extracts correct process/step/activity counts from a fixture `.docx`
    - `IngestionError` raised when `.docx` has no recognisable process headings
    - `IngestionError` raised when a process has no activities
    - Fixture `.docx` is created programmatically in conftest (does not require real source file)

- [ ] T-12: Transformer tests — raw dict to ProcessLibrary conversion
  - **Files**: `tests/test_transformer.py`
  - **Dependencies**: T-04, T-09
  - **Acceptance**:
    - Happy path: `transform(sample_raw_dict)` returns a valid `ProcessLibrary`
    - Missing optional fields are set to `None` (not omitted)
    - Invalid `ai_fit` value raises `ValueError`
    - Missing `ai_fit` raises `ValueError`

- [ ] T-13: Generator tests — YAML file output and protection guard
  - **Files**: `tests/test_generator.py`
  - **Dependencies**: T-05, T-09
  - **Acceptance**:
    - `generate(library, tmp_path)` writes correct number of YAML files
    - Output YAML parses cleanly with `yaml.safe_load()`
    - Attempting to generate a file named `product-development-and-pricing.yaml` raises `ValueError`
    - Field order in output matches model field order

- [ ] T-14: Validator tests — structure and terminology checks
  - **Files**: `tests/test_validator.py`
  - **Dependencies**: T-06, T-09
  - **Acceptance**:
    - `validate_all()` returns empty list for valid output directory
    - `validate_all()` returns errors for YAML missing `ai_fit` on an activity
    - `validate_all()` returns errors for unparseable YAML
    - `check_terminology()` returns empty list when no forbidden terms present
    - `check_terminology()` flags "automation", "AUTOMATION", "already automated" (case-insensitive)
    - `check_terminology()` does not flag the allowed term "AI agent"

---

### Phase 5: Integration

- [ ] T-15: Integration test — end-to-end pipeline with fixture data
  - **Files**: `tests/test_integration.py`
  - **Dependencies**: T-07, T-08, T-09, T-10, T-11, T-12, T-13, T-14
  - **Acceptance**:
    - Full pipeline runs: `DocxReader` → `transformer` → `generator` → `validate_all()` using fixture data
    - Generated YAMLs contain the correct number of processes, steps, and activities
    - All generated YAMLs pass `validate_all()` and `check_terminology()`
    - Protected file guard prevents overwrite when triggered via pipeline
    - `run_pipeline.py` subprocess call with fixture data exits 0
    - `validate_yaml.py` subprocess call on fixture output exits 0

---

## Blocked Tasks

| Task | Blocked By | Reason |
|------|-----------|--------|
| T-03 (end-to-end with real source) | A1 (source `.docx` absent) | Real `.docx` needed for live ingestion; unit tests use fixture `.docx` and are unblocked |
| T-07 (live run) | T-03, T-04, T-05 | Requires all pipeline stages implemented |
| T-15 | T-07–T-14 | Requires all units complete |

---

## Complexity Estimate

| Phase | Tasks | Effort |
|-------|-------|--------|
| 1 — Foundation | 2 | Low |
| 2 — Core Components | 4 | Medium–High |
| 3 — CLI Entrypoints | 2 | Low |
| 4 — Unit Tests | 6 | Medium |
| 5 — Integration | 1 | Medium |
| **Total** | **15** | |
