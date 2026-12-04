# Changelog

All notable changes to this project are documented here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
Commits: [Conventional Commits](https://www.conventionalcommits.org/)

## [Unreleased] — 2026-12-04

### Added
- feat(impl): canonical Pydantic data models — `AIFit` enum and `Activity`/`Step`/`Process`/`ProcessLibrary` schema (T-02)
- feat(impl): `DocxReader` for `.docx` ingestion, raising `IngestionError` on malformed source structure (T-03)
- feat(impl): transformer mapping raw ingestion dict to a validated `ProcessLibrary` (T-04)
- feat(impl): YAML generator with deterministic field ordering and a `PROTECTED_FILES` overwrite guard (T-05)
- feat(impl): structural and terminology validator (`validate_all`, `check_terminology`) (T-06)
- feat(impl): `run_pipeline.py` end-to-end CLI (`--source-doc`, `--output-dir`) (T-07)
- feat(impl): `validate_yaml.py` validation CLI with pass/fail exit codes (T-08)

### Fixed
- fix(pipeline): CR-01 — `generate()` now detects duplicate derived filenames and raises `ValueError` instead of silently dropping a process
- fix(pipeline): CR-02 — `validate_all()` now fails explicitly (non-zero exit) on a missing/empty output directory instead of reporting false success
- fix(pipeline): CR-03 — `validate_all()` now enforces "at least one step / at least one activity" (AC FR-07b) against YAML on disk
- fix(pipeline): CR-04 — `_safe_filename()` strips path separators and `..` traversal sequences, closing a path-traversal vulnerability
- fix(pipeline): CR-05 — `run_pipeline.py` adds a catch-all exception handler that prints a single-line error (no stack trace / internal paths) and exits 1

### Docs
- docs(requirements): capture FR-01–FR-08, NFR-01–NFR-06, and Gherkin acceptance criteria for EPMCDMETST-71038 (Stage 1)
- docs(architecture): layered ETL pipeline design — ingestion → transform → generate → validate, with Mermaid component/class/sequence diagrams (Stage 2)
- docs(design): design review complete; all HIGH/MEDIUM findings resolved, one LOW item (duplicate process ID detection) deferred (Stage 3)
- docs(impl): dependency-ordered implementation plan — 15 tasks across 5 phases (Stage 4)
- docs(review): Stage 6 code review — 5 CRITICAL/HIGH correctness and security findings identified and resolved; 8 MEDIUM/LOW items tracked as technical debt (Stage 6)
- docs(verify): Stage 7 verification report — 52/52 tests passing, 92% coverage, full FR/NFR traceability matrix; flags the pre-existing content-deliverable gap (Assumption A1) (Stage 7)

### Tests
- test(impl): shared pytest fixtures for models, raw dicts, and fixture documents (T-09)
- test(impl): Pydantic model validation tests — required `ai_fit`, enum membership, optional field defaults (T-10)
- test(impl): `DocxReader` unit tests against a programmatically generated fixture `.docx` (T-11)
- test(impl): transformer, generator, and validator unit tests — null coercion, protected-file guard, terminology checks (T-12–T-14)
- test(impl): end-to-end integration tests covering the full ingest → transform → generate → validate pipeline via subprocess (T-15)

<!-- New entries are prepended above this line by the pr-engineer agent -->
