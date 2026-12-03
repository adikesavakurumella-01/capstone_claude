# Design Review

## Summary

The proposed layered ETL pipeline is well-suited for a static YAML content generation task.
The separation of ingestion, transformation, generation, and validation is clean and testable.
Two HIGH findings require immediate resolution before implementation: AI-fit fields must be
explicitly non-nullable in the data model, and a protection mechanism is needed to prevent
the reference YAML from being overwritten. Three MEDIUM findings address missing components
(pipeline entrypoint, error handling, terminology enforcement). No CRITICAL issues found.

---

## Findings

### HIGH F-01: AI-fit fields incorrectly grouped with nullable content fields

- **Dimension**: Data Integrity / Requirements Coverage
- **Description**: The `Activity` model in `architecture.md` lists `ai_fit`, `ai_fit_rationale`,
  and `ai_fit_boundary` using `str|None` notation — the same pattern as optional content fields
  like `stakeholders` and `systems`. NFR-02 explicitly states: "No step or activity may be
  delivered without an AI-fit classification." FR-04's acceptance criterion requires exactly
  one classification per activity. Setting `ai_fit = null` must be a schema-level validation
  error, not a silent `None`.
- **Risk**: If `Activity.ai_fit` is `Optional[AIFit]`, Pydantic will accept `null` without
  error. Activities will pass `yaml.safe_load()` validation even with no AI-fit — directly
  violating AC FR-04 and NFR-02, with no gate to catch it.
- **Fix**: In `models.py`, declare `ai_fit: AIFit`, `ai_fit_rationale: str`, and
  `ai_fit_boundary: str` as required non-Optional fields. Update the class diagram in
  `architecture.md` to distinguish required fields (`str`) from nullable content fields
  (`str | None`).
- **Status**: [RESOLVED]

### HIGH F-02: No protection against overwriting the reference YAML

- **Dimension**: Data Integrity / Requirements Coverage
- **Description**: `generator.py` writes all `Process` models to `data/output/*.yaml`. There is
  no described mechanism to prevent it from writing a file named
  `product-development-and-pricing.yaml` into `data/output/`, which would shadow or overwrite
  the reference file. FR-06 requires the reference file to be "byte-for-byte unchanged."
- **Risk**: If a source process is named "Product development & pricing" and the generator
  derives a filename from the process name, it could silently overwrite the reference YAML.
  This violates FR-06 and corrupts the structural template for the entire library.
- **Fix**: Add a `PROTECTED_FILES` constant to `generator.py` listing filenames that must
  never be overwritten. Before writing any YAML, check the target filename against this list
  and raise `ValueError` if matched. Also add a corresponding test in `test_generator.py`.
  Update architecture.md to document this guard in the generator component description.
- **Status**: [RESOLVED]

### MEDIUM F-03: No pipeline entrypoint for end-to-end execution

- **Dimension**: Deployment & Operations
- **Description**: The architecture defines five components and a validation CLI, but there is
  no orchestrating entrypoint that runs the full pipeline (ingest → transform → generate) in
  a single command. A developer or agent would need to manually chain the components.
- **Risk**: Friction in execution during Stage 5 and Stage 7 (Verify). The verification
  engineer cannot run the full pipeline in one step, making automated testing of the end-to-end
  flow harder.
- **Fix**: Add `run_pipeline.py` as the CLI entrypoint: accepts `--source-doc` and
  `--output-dir` arguments and orchestrates `DocxReader → transformer → generator`. Document
  it in architecture.md's Repository Structure and Component Responsibilities.
- **Status**: [RESOLVED]

### MEDIUM F-04: DocxReader has no described error handling for unexpected document structure

- **Dimension**: Error Handling & Resilience
- **Description**: The source `.docx` structure is currently unknown (file is absent from
  workspace — Assumption A1). If the actual heading levels or table layout differ from what
  `DocxReader` expects, it will likely raise an unhandled `AttributeError` or return empty
  data silently.
- **Risk**: Silent data loss (empty processes/steps) or uncaught exception during ingestion,
  with no actionable error message pointing to the structural mismatch.
- **Fix**: `DocxReader` must validate the extracted structure before returning: assert at
  least one process and one activity were found; raise `IngestionError` with the offending
  paragraph/heading if the expected structure is not found. Document this in architecture.md.
- **Status**: [RESOLVED]

### MEDIUM F-05: No enforcement of terminology constraint (FR-05) in the architecture

- **Dimension**: Requirements Coverage
- **Description**: FR-05 forbids the words "automation", "automated", and "already automated"
  in all free-text YAML fields. The current architecture has no component that enforces this —
  neither the Pydantic models (which accept any `str`) nor `validator.py` (which checks
  structure, not content).
- **Risk**: Forbidden terminology can enter the library undetected, violating the stakeholder
  requirement from the 09/04 meeting and causing rework during review.
- **Fix**: Add a `check_terminology(library: ProcessLibrary) → list[str]` function to
  `validator.py` that scans all free-text string fields for forbidden terms and returns a list
  of violations. Call it from `validate_yaml.py` and include it in the validation report.
- **Status**: [RESOLVED]

### LOW F-06: Duplicate process ID detection not described

- **Dimension**: Data Integrity
- **Description**: If two processes are assigned the same `id` field (e.g., both get `id: "s&d-001"`),
  the validator will not detect the collision. This could cause confusion when referencing
  processes by ID.
- **Fix**: Add a uniqueness check to `validator.py`: collect all `process.id` values across
  all YAML files and flag duplicates.
- **Status**: OPEN (deferred — LOW severity, can be added during implementation)

---

## Agreed Design Decisions

| Decision | Rationale | Approved By |
|----------|-----------|-------------|
| AI-fit fields are non-Optional in Pydantic model | NFR-02 and FR-04 require no activity can have a missing AI-fit — enforcement must be at schema level, not in validation script | Human HITL |
| `PROTECTED_FILES` guard in `generator.py` | Prevents silent corruption of reference YAML; fail-fast is safer than silent overwrite | Human HITL |
| `run_pipeline.py` added as CLI entrypoint | Needed for Stage 7 end-to-end verification and clean developer experience | Human HITL |
| Terminology checker added to `validator.py` | FR-05 is a named acceptance criterion; enforcement must be automated, not manual review | Human HITL |

---

## Architecture Updates Applied

The following changes were made to `sdlc/architecture.md` to resolve HIGH and MEDIUM findings:

- [x] F-01: Updated `Activity` class diagram — `ai_fit`, `ai_fit_rationale`, `ai_fit_boundary` marked required (no `| None`)
- [x] F-02: Added `PROTECTED_FILES` guard to `generator.py` component description
- [x] F-03: Added `run_pipeline.py` to Repository Structure and Component Responsibilities
- [x] F-04: Added `IngestionError` and structural assertion to `DocxReader` description
- [x] F-05: Added `check_terminology()` to `validator.py` component description
