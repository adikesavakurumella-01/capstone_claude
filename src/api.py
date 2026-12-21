"""FastAPI application for the L&H pipeline — EPMCDMETST-81135 / EPMCDMETST-81137."""
from __future__ import annotations

import logging
import uuid as _uuid_mod
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from src import db as _db
from src.lh_extractor import parse_and_generate
from src.validator import validate_all

logger = logging.getLogger(__name__)

app = FastAPI(title="L&H Pipeline API")

RUNS_DIR = Path("data/output/runs")
_TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
_CHUNK = 65_536


# ---------------------------------------------------------------------------
# Input validation helpers
# ---------------------------------------------------------------------------

def _require_uuid(value: str, label: str = "run_id") -> None:
    """Raise 400 if value is not a valid UUID v4."""
    try:
        _uuid_mod.UUID(value, version=4)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid {label}: must be a UUID v4")


def _validate_yaml_filename(filename: str) -> None:
    """Raise 400 if filename contains path components or is not a .yaml file."""
    if Path(filename).name != filename or not filename.lower().endswith(".yaml"):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename: must be a plain .yaml basename",
        )


def _safe_run_path(run_id: str, *parts: str) -> Path:
    """Build a path inside RUNS_DIR and confirm it cannot escape via traversal."""
    path: Path = RUNS_DIR
    for part in (run_id, *parts):
        path = path / part
    runs_root = RUNS_DIR.resolve()
    resolved = path.resolve()
    try:
        resolved.relative_to(runs_root)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid path")
    return resolved


# ---------------------------------------------------------------------------
# JSON API endpoints
# ---------------------------------------------------------------------------

@app.post("/upload")
async def upload_docx(file: UploadFile) -> dict:
    """Accept a .docx upload, persist it as input.docx in a per-run folder, return run_id."""
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are accepted")
    run_id = str(_uuid_mod.uuid4())
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    # Store under a fixed name — original filename is kept only in the database (Fix 1)
    dest = run_dir / "input.docx"
    total = 0
    too_large = False
    with dest.open("wb") as fh:
        while chunk := await file.read(_CHUNK):
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                too_large = True
                break
            fh.write(chunk)
    if too_large:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit")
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
    except Exception:
        # Log full details server-side; return a generic message to the client (Fix 3)
        logger.exception("Pipeline failed for run %s", run_id)
        msg = "Pipeline execution failed — see server logs"
        _db.update_run_status(run_id, "failed", validation_report=[msg])
        raise HTTPException(status_code=500, detail=msg)


@app.get("/runs")
def get_runs() -> list:
    """List all pipeline runs in reverse chronological order."""
    return _db.list_runs()


@app.get("/runs/{run_id}")
def get_run(run_id: str) -> dict:
    """Return full details for a single run."""
    _require_uuid(run_id)
    run = _db.get_run_details(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@app.get("/download/{run_id}/{filename}")
def download_file(run_id: str, filename: str) -> FileResponse:
    """Download a generated YAML file from a completed run."""
    _require_uuid(run_id)
    _validate_yaml_filename(filename)
    file_path = _safe_run_path(run_id, "output", filename)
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
