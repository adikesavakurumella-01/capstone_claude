"""FastAPI application for the L&H pipeline — EPMCDMETST-81135 / EPMCDMETST-81137."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from src import db as _db
from src.lh_extractor import parse_and_generate
from src.validator import validate_all

app = FastAPI(title="L&H Pipeline API")

RUNS_DIR = Path("data/output/runs")
_TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


# ---------------------------------------------------------------------------
# JSON API endpoints
# ---------------------------------------------------------------------------

@app.post("/upload")
async def upload_docx(file: UploadFile) -> dict:
    """Accept a .docx upload, persist it in a per-run folder, return run_id."""
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are accepted")
    run_id = str(uuid.uuid4())
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    dest = run_dir / file.filename
    with dest.open("wb") as fh:
        shutil.copyfileobj(file.file, fh)
    _db.create_run(run_id, file.filename)
    return {"run_id": run_id}


@app.post("/run/{run_id}")
def trigger_pipeline(run_id: str) -> dict:
    """Run the L&H extraction pipeline for an uploaded .docx and validate outputs."""
    run = _db.get_run_details(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    run_dir = RUNS_DIR / run_id
    docx_files = list(run_dir.glob("*.docx"))
    if not docx_files:
        raise HTTPException(status_code=400, detail="No .docx file found for this run")
    output_dir = run_dir / "output"
    try:
        written = parse_and_generate(docx_files[0], output_dir)
        result_files = [str(p) for p in written]
        errors = validate_all(output_dir)
        status = "failed" if errors else "completed"
        _db.update_run_status(run_id, status, validation_report=errors, result_files=result_files)
        return {"status": status, "results": result_files, "validation": errors}
    except Exception as exc:
        _db.update_run_status(run_id, "failed", validation_report=[str(exc)])
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/runs")
def get_runs() -> list:
    """List all pipeline runs in reverse chronological order."""
    return _db.list_runs()


@app.get("/runs/{run_id}")
def get_run(run_id: str) -> dict:
    """Return full details for a single run."""
    run = _db.get_run_details(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@app.get("/download/{run_id}/{filename}")
def download_file(run_id: str, filename: str) -> FileResponse:
    """Download a generated YAML file from a completed run."""
    file_path = RUNS_DIR / run_id / "output" / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(str(file_path), filename=filename)


# ---------------------------------------------------------------------------
# HTML UI routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    runs = _db.list_runs()
    return templates.TemplateResponse(request, "index.html", {"runs": runs})


@app.get("/runs/{run_id}/view", response_class=HTMLResponse)
def view_run(request: Request, run_id: str) -> HTMLResponse:
    run = _db.get_run_details(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return templates.TemplateResponse(request, "run_detail.html", {"run": run})
