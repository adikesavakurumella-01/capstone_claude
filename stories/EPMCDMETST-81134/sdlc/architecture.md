# Architecture Overview: EPIC EPMCDMETST-81134

This architecture enables web/API access, run history, YAML validation, and test coverage for the insurance pipeline.

## Components
- FastAPI Web/API Server
- Pipeline Engine (existing logic)
- SQLite Database (run history)
- Validator (YAML, duplicate-ID check)
- Jinja2 Web UI
- File Storage (per-run folders)

## Data Flow
1. User uploads .docx via Web UI/API.
2. Pipeline runs, generates YAML outputs.
3. Validator checks YAMLs (including duplicate IDs).
4. Run metadata/results stored in SQLite.
5. UI/API displays run history, validation reports, allows downloads.

## Mermaid Diagram
```mermaid
flowchart TD
    A[User] --> B[Web UI/API (FastAPI)]
    B --> C[File Upload]
    B --> D[Trigger Pipeline Engine]
    D --> E[YAML Output]
    E --> F[Validator]
    F --> G[Validation Report]
    D --> H[SQLite Run History]
    B --> I[Download Results/Reports]
    B --> H
    B --> G
```

**EPIC:** EPMCDMETST-81134
