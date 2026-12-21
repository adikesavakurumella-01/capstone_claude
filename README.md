# capstone_claude

Life & Health Insurance Process Library — Agentic SDLC Pipeline

## Install

```bash
pip install -r requirements.txt
playwright install chromium
```

## Run (web server)

```bash
uvicorn src.api:app --reload
# API + UI available at http://127.0.0.1:8000
```

Endpoints:

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/` | Web UI — upload form and run history |
| `POST` | `/upload` | Upload a `.docx` file (max 10 MB), returns `run_id` |
| `POST` | `/run/{run_id}` | Trigger the extraction pipeline for a run |
| `GET`  | `/runs` | List all pipeline runs |
| `GET`  | `/runs/{run_id}` | Run details and validation report |
| `GET`  | `/runs/{run_id}/view` | HTML detail page |
| `GET`  | `/download/{run_id}/{filename}` | Download a generated YAML file |

## Test

Run the full test suite with coverage:

```bash
pytest stories/ --cov=src --cov-report=term-missing
```

Run with HTML report (Playwright + all tests):

```bash
pytest stories/ --cov=src --cov-report=term-missing \
    --html=playwright-report/index.html --self-contained-html
```

Run only Playwright UI tests:

```bash
pytest stories/EPMCDMETST-81134/tests/test_playwright_ui.py -v
```

Run only BDD tests:

```bash
pytest stories/EPMCDMETST-81134/tests/test_bdd_steps.py -v
```

Coverage threshold: **80%** minimum. `src/lh_extractor.py` is included in measurement.

## Build

```bash
bash scripts/build.sh
```

The build script installs dependencies, runs tests with coverage, and validates all YAML output files.

## Project Structure

```
src/
├── api.py          FastAPI application (upload, run, results, web UI)
├── db.py           SQLite run history
├── lh_extractor.py L&H .docx → YAML extractor
├── validator.py    YAML structural + terminology + duplicate-ID validator
├── generator.py    Pydantic pipeline YAML generator
├── ingestion.py    DocxReader
├── transformer.py  Raw dict → ProcessLibrary transformer
└── models.py       Pydantic data models

templates/
├── index.html      Upload form + run history UI
└── run_detail.html Run detail + validation report UI

stories/
└── EPMCDMETST-*/
    ├── sdlc/       SDLC artifacts (requirements, architecture, impl-plan …)
    └── tests/      Story-scoped pytest tests + BDD feature files

data/
├── output/         Generated YAML files (immutable after creation)
└── source/         Source .docx files
```
