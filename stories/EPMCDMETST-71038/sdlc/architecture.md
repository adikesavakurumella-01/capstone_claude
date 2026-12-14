# Architecture

## Overview

This project is a pure Python data pipeline — not a web service. It ingests a Life & Health
insurance value-chain source document (`.docx`), transforms its content into structured Pydantic
models, and generates version-controlled YAML process files following the schema established by
the reference example (`product-development-and-pricing.yaml`). A CLI validation script provides
the quality gate.

## Architecture Style

**Layered ETL pipeline** — chosen because the deliverable is static YAML content, not a live
service. Separation into ingestion → transform → generate → validate layers keeps each stage
independently testable and replaceable without affecting others.

## Technology Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Language | Python 3.11+ | Only stack needed; no Node.js required for a content pipeline |
| Document ingestion | `python-docx 1.x` | Reads `.docx` preserving paragraph styles and table structure |
| Data modelling | `pydantic 2.x` | Schema enforcement, validation, and serialisation in one library |
| YAML output | `PyYAML 6.x` | Standard library for YAML generation; preserves insertion order |
| Testing | `pytest 8.x` + `pytest-cov` | Auto-detected by verification-engineer; >80% coverage target |
| Dependency management | `pyproject.toml` + `pip` | Standard modern Python packaging |

## Repository Structure

```
claude_capstone/
├── src/
│   ├── __init__.py
│   ├── models.py          # Pydantic models: ProcessLibrary, Process, Step, Activity, AIFit
│   ├── ingestion.py       # DocxReader: .docx → raw dict of processes/steps/activities
│   ├── transformer.py     # RawData → validated Pydantic model instances
│   ├── generator.py       # Pydantic models → YAML files in data/output/
│   └── validator.py       # Validation logic used by validate_yaml.py
├── run_pipeline.py        # CLI entrypoint: ingest → transform → generate (--source-doc, --output-dir)
├── validate_yaml.py       # CLI entrypoint: validates all YAMLs; exit 0 = pass, exit 1 = fail
├── data/
│   ├── source/            # Input files: .docx value-chain + reference .yaml (ADD HERE)
│   └── output/            # Generated YAML process files (git-tracked)
├── tests/
│   ├── conftest.py
│   ├── test_models.py
│   ├── test_ingestion.py
│   ├── test_transformer.py
│   ├── test_generator.py
│   └── test_validator.py
├── pyproject.toml
└── requirements.txt
```

## Component Diagram

```mermaid
graph TD
    SRC["data/source/\n.docx + reference .yaml"]
    ING["ingestion.py\nDocxReader"]
    RAW["Raw Dict\n(processes, steps, activities)"]
    MOD["models.py\nPydantic Models\nProcess | Step | Activity | AIFit"]
    TRF["transformer.py\nRawData → Models"]
    GEN["generator.py\nModels → YAML"]
    OUT["data/output/\n*.yaml files"]
    VAL["validator.py\nvalidate_yaml.py CLI"]

    SRC --> ING
    ING --> RAW
    RAW --> TRF
    TRF --> MOD
    MOD --> GEN
    GEN --> OUT
    OUT --> VAL

    style SRC fill:#f5f5f5,stroke:#999
    style OUT fill:#e8f5e9,stroke:#4caf50
    style VAL fill:#fff3e0,stroke:#ff9800
```

## Component Responsibilities

| Component | Responsibility |
|-----------|---------------|
| `src/models.py` | Defines the canonical schema: `AIFit` enum, `Activity`, `Step`, `Process`, `ProcessLibrary` Pydantic models. Single source of truth for field names and validation rules. |
| `src/ingestion.py` | `DocxReader` class: opens the `.docx`, walks paragraphs and tables, returns a raw `dict` matching the value-chain hierarchy. No model logic here — raw extraction only. **Raises `IngestionError` with the offending paragraph/heading if no processes or activities are found, ensuring structural mismatches fail fast with an actionable message.** |
| `src/transformer.py` | `transform(raw_dict) → ProcessLibrary`: maps raw dict keys to Pydantic model fields, sets missing fields to `None`, validates AI-fit classifications are within the enum. |
| `src/generator.py` | `generate(library, output_dir)`: serialises each `Process` to a YAML file using `PyYAML`. Preserves field ordering. Writes to `data/output/`. **`PROTECTED_FILES` constant lists filenames that must never be overwritten (e.g., `product-development-and-pricing.yaml`); raises `ValueError` before writing if matched.** |
| `src/validator.py` | `validate_all(output_dir) → list[ValidationError]`: parses every `.yaml` in the output directory, checks required fields, checks no missing AI-fit. `check_terminology(library) → list[str]`: scans all free-text fields for forbidden terms (`automation`, `automated`, `already automated`). Used by `validate_yaml.py`. |
| `run_pipeline.py` | CLI entrypoint: accepts `--source-doc` and `--output-dir` arguments; orchestrates `DocxReader → transformer → generator` in a single command. Used for end-to-end execution and Stage 7 verification. |
| `validate_yaml.py` | CLI script: calls `validator.validate_all()` and `validator.check_terminology()`, prints a pass/fail report, exits 0 or 1. |

## Data Models

```mermaid
classDiagram
    class ProcessLibrary {
        +str name
        +str description
        +list~Process~ processes
    }
    class Process {
        +str id
        +str name
        +str objective
        +list~Step~ steps
    }
    class Step {
        +str id
        +str name
        +str description
        +list~Activity~ activities
    }
    class Activity {
        +str id
        +str name
        +str description
        +str|None stakeholders
        +str|None systems
        +str|None decisions
        +str|None inputs_outputs
        +str|None key_controls
        +AIFit ai_fit
        +str ai_fit_rationale
        +str ai_fit_boundary
    }
    note for Activity "ai_fit, ai_fit_rationale, ai_fit_boundary are REQUIRED (non-Optional).\nContent fields (stakeholders…key_controls) are Optional — set to null when absent."
    class AIFit {
        <<enumeration>>
        ai_agent
        agent_assisted
        human_led
        human_only
    }

    ProcessLibrary "1" --> "*" Process
    Process "1" --> "*" Step
    Step "1" --> "*" Activity
    Activity --> AIFit
```

## Data Flow

```mermaid
sequenceDiagram
    participant Dev as Developer / AI Agent
    participant ING as ingestion.py
    participant TRF as transformer.py
    participant GEN as generator.py
    participant VAL as validate_yaml.py

    Dev->>ING: DocxReader(source.docx)
    ING-->>TRF: raw_dict
    TRF-->>TRF: validate fields, set nulls, classify AI-fit
    TRF-->>GEN: ProcessLibrary (Pydantic)
    GEN-->>Dev: data/output/*.yaml written
    Dev->>VAL: python validate_yaml.py
    VAL-->>Dev: PASS (exit 0) / FAIL report (exit 1)
```

## Key Design Decisions

| Decision | Options Considered | Chosen | Rationale |
|----------|-------------------|--------|-----------|
| Data modelling | dataclasses vs Pydantic vs TypedDict | Pydantic v2 | Built-in validation, `None` coercion, easy serialisation — covers NFR-01 and NFR-04 in one library |
| YAML serialisation | ruamel.yaml vs PyYAML | PyYAML | Simpler API; insertion-order preservation sufficient for this use case |
| Document ingestion | python-docx vs textract vs manual | python-docx | Preserves paragraph styles needed to map headings to process hierarchy; no external dependencies |
| AI-fit classification | Rule-based vs Claude-assisted | Claude-assisted (via agent) | Activity semantics require judgment; deterministic rules would miss context |
| Output location | Inline in src/ vs separate data/ | `data/output/` | Keeps generated artefacts separate from source code; easier to gitignore or audit independently |

## Risks and Open Items

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Source `.docx` structure differs from assumed paragraph hierarchy | High | High | Build `DocxReader` with configurable heading-level mapping; fail fast with clear error on unexpected structure |
| AI-fit classification disagreement between stakeholders | Medium | Medium | Classification is explicit in YAML with rationale + boundary — reviewable and patchable per activity |
| Reference YAML schema has undocumented fields | Medium | Medium | Read `product-development-and-pricing.yaml` before finalising `models.py` — adapt model to match exactly |
| **[BLOCKER] Source files absent from workspace** | Current | Critical | A1 assumption: `data/source/` files must be provided before Stage 5 (Implementation) |
