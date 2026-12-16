# Code Review — Stage 6

## Summary

The pipeline implements a clean layered ETL design (ingest → transform → generate → validate) that
closely follows `architecture.md`, and the existing 52-test suite passes with 94% coverage on `src/`.
However, hands-on testing surfaced five Correctness/Security defects that were not caught by the
existing test suite: a silent data-loss bug when two processes derive the same output filename, a
path-traversal vulnerability in filename generation, an unhandled exception path in `run_pipeline.py`
that leaks a full stack trace (including the user's local file paths) to stderr, and a validation gate
(`validate_all`) that reports "all checks passed" for a non-existent output directory and does not
enforce the AC FR-07(b) requirement that every process have at least one step with at least one
activity. All five have been fixed and verified against the existing test suite (52/52 still passing).
Remaining MEDIUM/LOW items (DRY duplication in `ingestion.py`/`validator.py`, unpinned dependency
ceilings, missing negative-path tests) are deferred as tech debt per the hard-gate policy.

## Findings

### [CRITICAL] [CORRECTNESS] CR-01: Processes with the same derived filename silently overwrite each other
- **Status**: [RESOLVED]
- **File**: `src/generator.py:47` (pre-fix)
- **Description**: `generate()` built `filenames = {_safe_filename(proc.name): proc for proc in library.processes}` using a plain dict comprehension. If two `Process` objects produce the same slug (e.g. two processes both named "Claims Intake", or names that differ only in characters stripped by `_safe_filename`), the dict silently keeps only the last process and the earlier one is dropped with no warning and no error. Verified by direct reproduction: a `ProcessLibrary` with two processes named "Claims Intake" produces only 1 output file instead of 2. This directly undermines FR-01 (library coverage) and FR-07 (version-controlled output) since content is silently lost.
- **Recommendation**: Detect filename collisions before writing and raise `ValueError` (fail fast) rather than silently dropping data, consistent with the existing `PROTECTED_FILES` fail-fast pattern.
- **Fix applied**: `generate()` now groups processes by derived filename; if any filename maps to more than one process, it raises `ValueError` listing the colliding process names before writing any file.

### [HIGH] [CORRECTNESS] CR-02: `validate_all()` reports success for a non-existent or empty output directory
- **Status**: [RESOLVED]
- **File**: `src/validator.py:28` (pre-fix)
- **Description**: `validate_all(output_dir)` does `Path(output_dir).glob("*.yaml")`, which returns an empty iterator (no error) when the directory does not exist or contains no YAML files. Confirmed by running `python validate_yaml.py --output-dir data/source/doesnotexist_dir` — it printed `"All checks passed."` and exited 0. This is an acceptance-gate correctness bug: FR-07/FR-08 require the script to verify that output YAMLs exist and are valid; a typo'd path or an empty output directory must not be reported as a pass.
- **Recommendation**: Explicitly check that the directory exists and contains at least one `.yaml` file; return a descriptive error (and non-zero exit via `validate_yaml.py`) otherwise.
- **Fix applied**: `validate_all()` now returns an explicit error string when the directory does not exist, is not a directory, or contains no `.yaml` files.

### [HIGH] [CORRECTNESS] CR-03: `validate_all()` does not enforce "at least one step / at least one activity" (AC FR-07b)
- **Status**: [RESOLVED]
- **File**: `src/validator.py:46-54` (pre-fix)
- **Description**: Acceptance criterion FR-07(b) requires "each process has... at least one step with at least one activity." The Pydantic models enforce this at construction time (`Step.must_have_activities`, `Process.must_have_steps`), but `validate_all()` — which re-parses YAML from disk with `yaml.safe_load` rather than through the Pydantic models — only checks for a missing `ai_fit` field. Reproduced directly: a YAML file with `steps: []` or with a step whose `activities: []` passes `validate_all()` with zero errors, even though it violates the explicit acceptance criterion. Since `validate_all()` is the actual Stage 7 gate for YAML on disk (not the in-memory Pydantic objects), this is a real gap — hand-edited or externally-modified YAML could silently violate FR-07(b) and still pass the gate.
- **Recommendation**: Add explicit checks in `validate_all()` for processes with no steps and steps with no activities, mirroring the model-level invariant.
- **Fix applied**: `validate_all()` now flags processes with an empty/missing `steps` list and steps with an empty/missing `activities` list.

### [HIGH] [SECURITY] CR-04: Path traversal via unsanitized process name in `_safe_filename`
- **Status**: [RESOLVED]
- **File**: `src/generator.py:38-39` (pre-fix)
- **Description**: `_safe_filename(name)` only replaced spaces and forward slashes: `name.lower().replace(" ", "-").replace("/", "-") + ".yaml"`. It did not strip backslashes, `..` traversal sequences, drive letters, or other path-unsafe characters. Verified by direct reproduction: a process named `"..\\..\\evil"` resolves to a destination path *outside* `data/output/` — `_safe_filename` returned `"..\\..\\evil.yaml"`, and `out / fname` resolved to a file in the repository root. Since process names originate from the source `.docx` document (external content, not developer-controlled), a maliciously or accidentally crafted heading could cause `generate()` to write files outside the intended output directory.
- **Recommendation**: Sanitize the derived filename to an allow-list of characters (lowercase alphanumerics and hyphens only) so no path separators or traversal sequences can survive.
- **Fix applied**: `_safe_filename()` now strips all characters outside `[a-z0-9]`, collapses runs into single hyphens, and trims leading/trailing hyphens, eliminating any possibility of path traversal.

### [HIGH] [SECURITY] / [ERROR HANDLING] CR-05: `run_pipeline.py` leaks full stack trace and internal paths on unexpected exceptions
- **Status**: [RESOLVED]
- **File**: `run_pipeline.py:22-38` (pre-fix)
- **Description**: `main()` only caught `IngestionError` and `ValueError`. Any other exception type — most notably `docx.opc.exceptions.PackageNotFoundError`, raised by `python-docx` whenever `--source-doc` points to a missing or non-`.docx` file — propagated uncaught. Reproduced directly: running `python run_pipeline.py --source-doc data/source/doesnotexist.docx --output-dir /tmp/out_test` printed a full Python traceback to stderr, including absolute internal filesystem paths (`C:\Users\...\site-packages\docx\opc\pkgreader.py`, etc.) and exited with an unhandled-exception traceback rather than the documented clean "Error: ..." / exit-1 contract described in the impl plan (T-07) and expected by callers. This both violates the Security requirement that error messages must not expose stack traces/internal paths, and the Error Handling requirement that all external-call failures be caught.
- **Recommendation**: Add a catch-all `except Exception` branch that prints a sanitized, single-line error message (no traceback) and exits 1, after the specific `IngestionError`/`ValueError` handlers.
- **Fix applied**: `run_pipeline.py` now has a final `except Exception as exc` branch that prints `f"Error: failed to process source document ({type(exc).__name__}: {exc})"` to stderr and exits 1, with no traceback leaked.

### [MEDIUM] [ERROR HANDLING] CR-06: `DocxReader.extract()` silently drops out-of-order headings
- **Status**: OPEN (deferred — see Technical Debt)
- **File**: `src/ingestion.py:65-66, 84-85`
- **Description**: If a `Heading 3` paragraph appears before any `Heading 2` (`current_process is None`), or a `Heading 4` appears before any `Heading 3` (`current_step is None`), the paragraph is silently skipped via `continue` with no warning, error, or log message. A malformed source document could lose entire sections without any indication to the author.
- **Recommendation**: Either raise `IngestionError` identifying the orphaned heading, or collect and surface a warning list from `extract()`.

### [MEDIUM] [TEST COVERAGE] CR-07: Model-level "must have at least one" validators are untested directly
- **Status**: OPEN (deferred — see Technical Debt)
- **File**: `tests/test_models.py`; `src/models.py:49-54, 63-68`
- **Description**: `Step.must_have_activities` and `Process.must_have_steps` are never exercised by a dedicated test (only `ProcessLibrary.must_have_processes` is tested via `test_rejects_zero_processes`). Coverage report confirms `src/models.py` lines 39, 53, 67 (the `raise ValueError` lines in these validators) are not hit by the suite.
- **Recommendation**: Add `TestStep.test_rejects_zero_activities` and `TestProcess.test_rejects_zero_steps` to `tests/test_models.py`.

### [MEDIUM] [TEST COVERAGE] CR-08: No regression tests for the five bugs fixed in this review
- **Status**: OPEN (deferred — see Technical Debt; recommend adding before Stage 7 if time allows)
- **File**: `tests/test_generator.py`, `tests/test_validator.py`, `tests/test_integration.py`
- **Description**: None of the five CRITICAL/HIGH fixes applied in this review (filename collision, path traversal, missing-directory validation, empty-steps/activities validation, run_pipeline catch-all) had a corresponding failing test prior to the fix. The existing 52 tests passed despite all five defects being present.
- **Recommendation**: Add explicit regression tests: (1) `generate()` raises `ValueError` on duplicate derived filenames, (2) `_safe_filename` strips `..`/`\\`/`/` from a malicious process name, (3) `validate_all()` returns an error (not `[]`) for a non-existent directory, (4) `validate_all()` flags a process with `steps: []` and a step with `activities: []`, (5) `run_pipeline.py` subprocess exits 1 with no traceback in stderr when `--source-doc` does not exist.

### [MEDIUM] [DRY] CR-09: Repeated "flush pending activity/step" logic in `DocxReader.extract()`
- **Status**: OPEN (deferred — see Technical Debt)
- **File**: `src/ingestion.py:45-50, 67-71, 86-87, 118-122`
- **Description**: The pattern "if `current_activity` is not None, append it to `current_step` and clear it" (and the analogous pattern for `current_step` → `current_process`) is duplicated four times (on `Heading 2`, `Heading 3`, `Heading 4`, and the final flush after the loop), with only minor variations.
- **Recommendation**: Extract `_flush_activity(step, activity)` and `_flush_step(process, step)` helper functions and call them from all four sites.

### [MEDIUM] [DRY] CR-10: Triple-nested identical loop body in `check_terminology()`
- **Status**: OPEN (deferred — see Technical Debt)
- **File**: `src/validator.py:62-87`
- **Description**: The "for each `_TERMINOLOGY_FIELDS` field, check `_FORBIDDEN_PATTERN`, append a violation string" block is repeated nearly verbatim for process-level, step-level, and activity-level fields, differing only in the object being inspected and the message prefix.
- **Recommendation**: Extract a helper `_check_fields(obj, path_prefix: str, violations: list[str])` and call it once per level.

### [LOW] [CODE CLARITY] CR-11: Magic integer levels in `DocxReader.extract()`
- **Status**: OPEN (deferred — see Technical Debt)
- **File**: `src/ingestion.py:27` and throughout `extract()`
- **Description**: `current_level` is tracked as a bare int (0–4) with the mapping documented only in a trailing comment (`# 0=top 1=library 2=process 3=step 4=activity`). This is easy to get wrong when the function is modified later.
- **Recommendation**: Replace with an `IntEnum` (e.g. `class Level(IntEnum): TOP = 0; LIBRARY = 1; PROCESS = 2; STEP = 3; ACTIVITY = 4`) for self-documenting comparisons.

### [LOW] [DEPENDENCY SAFETY] CR-12: Dependencies pinned to ranges, not exact versions
- **Status**: OPEN (deferred — see Technical Debt)
- **File**: `requirements.txt`, `pyproject.toml`
- **Description**: All dependencies use open ranges (`pydantic>=2.0,<3.0`, `python-docx>=1.1,<2.0`, `PyYAML>=6.0,<7.0`, `pytest>=8.0` with no upper bound at all). This is a deliberate, documented architecture decision (`architecture.md` Technology Stack rationale) appropriate for a library-style project, but it does not meet the strict "pinned to specific versions" bar from the review checklist, and `pytest>=8.0` has no ceiling at all, which could pull in an untested future major version.
- **Recommendation**: Consider a `requirements-lock.txt` / `pip freeze` snapshot for reproducible CI runs, and add an upper bound to the `pytest` constraint. `pip-audit` and `npm audit` were not available in this environment to check for known CVEs — recommend running `pip-audit` in CI.

### [LOW] [CORRECTNESS] CR-13 (carried over from Design Review F-06): Duplicate process ID not detected
- **Status**: OPEN (deferred — pre-existing, tracked in `design-review.md` as LOW F-06; still unaddressed in implementation)
- **File**: `src/validator.py`
- **Description**: `validate_all()` has no check for two processes sharing the same `id` field across output YAML files.
- **Recommendation**: As originally proposed in the design review — collect all `process.id` values across YAML files in `validate_all()` and flag duplicates.

## Review Checklist

| Area | Result | Notes |
|------|--------|-------|
| Correctness | ✅ PASS | 3 findings (CR-01, CR-02, CR-03) fixed and verified; CR-13 deferred as pre-existing LOW |
| Security | ✅ PASS | 2 findings (CR-04, CR-05) fixed and verified |
| Error Handling | ⚠️ PASS (with deferred item) | CR-05 fixed; CR-06 deferred as MEDIUM |
| Test Coverage | ⚠️ PASS (with deferred item) | 94% line coverage on `src/`; CR-07/CR-08 deferred — no regression tests yet for the 5 fixed bugs |
| Code Clarity | ✅ PASS | Minor magic-number item (CR-11) deferred |
| DRY Principle | ⚠️ PASS (with deferred item) | CR-09/CR-10 deferred as MEDIUM refactors |
| Dependency Safety | ⚠️ PASS (with deferred item) | Range-pinned by design; CR-12 deferred; `pip-audit`/`npm audit` unavailable in this environment |

## Technical Debt (Deferred LOW/MEDIUM items)
- CR-06: `DocxReader` silently drops out-of-order headings instead of raising/warning (MEDIUM, Error Handling).
- CR-07: Add direct tests for `Step.must_have_activities` / `Process.must_have_steps` validators (MEDIUM, Test Coverage).
- CR-08: Add regression tests for the 5 bugs fixed in this review (MEDIUM, Test Coverage).
- CR-09: Extract `_flush_activity`/`_flush_step` helpers in `ingestion.py` (MEDIUM, DRY).
- CR-10: Extract shared field-scanning helper in `validator.check_terminology()` (MEDIUM, DRY).
- CR-11: Replace magic heading-level integers with an `IntEnum` in `ingestion.py` (LOW, Code Clarity).
- CR-12: Add a lockfile / pytest upper bound; run `pip-audit` in CI once available (LOW, Dependency Safety).
- CR-13: Duplicate process-ID detection in `validate_all()` (LOW, Correctness — carried over from design-review.md F-06).
