from __future__ import annotations

from pathlib import Path

import yaml

from src.models import Activity, Process, ProcessLibrary, Step

PROTECTED_FILES: frozenset[str] = frozenset({"product-development-and-pricing.yaml"})

# Field order mirrors model declaration order in models.py
_ACTIVITY_FIELDS = (
    "id", "name", "description",
    "stakeholders", "systems", "decisions", "inputs_outputs", "key_controls",
    "ai_fit", "ai_fit_rationale", "ai_fit_boundary",
)
_STEP_FIELDS = ("id", "name", "description", "activities")
_PROCESS_FIELDS = ("id", "name", "objective", "steps")
_LIBRARY_FIELDS = ("name", "description", "processes")


def _activity_to_dict(act: Activity) -> dict:
    return {f: getattr(act, f) for f in _ACTIVITY_FIELDS}


def _step_to_dict(step: Step) -> dict:
    d = {f: getattr(step, f) for f in _STEP_FIELDS if f != "activities"}
    d["activities"] = [_activity_to_dict(a) for a in step.activities]
    return {f: d[f] for f in _STEP_FIELDS}


def _process_to_dict(proc: Process) -> dict:
    d = {f: getattr(proc, f) for f in _PROCESS_FIELDS if f != "steps"}
    d["steps"] = [_step_to_dict(s) for s in proc.steps]
    return {f: d[f] for f in _PROCESS_FIELDS}


def _safe_filename(name: str) -> str:
    return name.lower().replace(" ", "-").replace("/", "-") + ".yaml"


def generate(library: ProcessLibrary, output_dir: str | Path) -> list[Path]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Pre-flight: check for protected filename collisions before writing anything
    filenames = {_safe_filename(proc.name): proc for proc in library.processes}
    for fname in filenames:
        if fname in PROTECTED_FILES:
            raise ValueError(
                f"Refusing to write '{fname}': it is listed in PROTECTED_FILES"
            )

    written: list[Path] = []
    for fname, proc in filenames.items():
        dest = out / fname
        payload = _process_to_dict(proc)
        with dest.open("w", encoding="utf-8") as fh:
            yaml.dump(payload, fh, allow_unicode=True, sort_keys=False)
        written.append(dest)

    return written
