# Architecture Overview – EPIC EPMCDMETST-81159

This architecture delivers REST API endpoints, persistent run history, a web UI, duplicate-ID detection, and improved test coverage for the SDLC pipeline in adikesavakurumella-01/capstone_claude.

## Components

- **FastAPI Service:** Handles file uploads, pipeline execution, run history, and result retrieval.
- **Pipeline Engine:** Existing CLI logic, invoked by FastAPI.
- **SQLite Database:** Stores run metadata for auditability.
- **Web UI:** Jinja2 templates served by FastAPI for user interaction.
- **File Storage:** Uploaded .docx files and pipeline outputs.
- **Test Suite:** Pytest, pytest-bdd, Playwright for API/UI.

## Data Flow

1. User uploads .docx via Web UI or API.
2. FastAPI stores file, logs run in SQLite.
3. User triggers pipeline; FastAPI invokes engine.
4. Pipeline processes file, stores output.
5. FastAPI updates run status in SQLite.
6. User views/downloads results via Web UI/API.

## Mermaid Diagram

```mermaid
flowchart TD
    UI[Web UI (Jinja2)]
    API[FastAPI Endpoints]
    DB[SQLite Run History]
    UPLOADS[File Storage]
    PIPELINE[Pipeline Engine]
    OUTPUT[Pipeline Output]
    TESTS[Test Suite]

    UI <--> API
    API <--> DB
    API <--> UPLOADS
    API --> PIPELINE
    PIPELINE --> OUTPUT
    API <--> OUTPUT
    TESTS --> API
    TESTS --> UI
```

---
