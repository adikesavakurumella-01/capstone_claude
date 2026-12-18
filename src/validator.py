from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from src.models import ProcessLibrary

_FORBIDDEN_PATTERN = re.compile(
    r"\b(automation|automated|already automated)\b", re.IGNORECASE
)

# Pydantic-pipeline schema (src/generator.py output)
_REQUIRED_TOP_KEYS_PYDANTIC = ("name", "objective", "steps")

# Reference schema (lh_extractor.py output) — slug or title + stages
_REQUIRED_TOP_KEYS_REF = ("stages",)

_VALID_AI_FIT = {"ai_agent", "agent_assisted", "human_led", "human_only",
                 "agent"}  # "agent" is the short form used by lh_extractor

_TERMINOLOGY_FIELDS = (
    "name", "description", "objective",
    "stakeholders", "systems", "decisions",
    "inputs_outputs", "key_controls",
    "ai_fit_rationale", "ai_fit_boundary",
)


def _detect_schema(data: dict) -> str:
    """Return 'pydantic', 'reference', or 'unknown' based on top-level keys."""
    if "stages" in data:
        return "reference"
    if "steps" in data:
        return "pydantic"
    return "unknown"


def _check_duplicate_ids(
    items: list[dict],
    id_field: str,
    context: str,
    file_name: str,
) -> list[str]:
    """Return errors for any duplicate values of id_field across items."""
    errors: list[str] = []
    seen: dict[str, int] = {}
    for idx, item in enumerate(items):
        item_id = item.get(id_field)
        if item_id is None:
            continue
        if item_id in seen:
            errors.append(
                f"{file_name}: {context}: duplicate id '{item_id}' "
                f"(first at index {seen[item_id]}, repeated at index {idx})"
            )
        else:
            seen[item_id] = idx
    return errors


def _validate_pydantic_schema(yaml_file: Path, data: dict) -> list[str]:
    errors: list[str] = []
    proc_name = data.get("name", yaml_file.stem)

    for key in _REQUIRED_TOP_KEYS_PYDANTIC:
        if key not in data:
            errors.append(f"{yaml_file.name}: missing required key '{key}'")

    steps = data.get("steps") or []
    if not steps:
        errors.append(
            f"{yaml_file.name}: process '{proc_name}' has no steps "
            "(requires at least one step with at least one activity)"
        )

    errors.extend(_check_duplicate_ids(steps, "id", f"process '{proc_name}'", yaml_file.name))

    for s_idx, step in enumerate(steps):
        step_name = step.get("name", f"step[{s_idx}]")
        activities = step.get("activities") or []
        if not activities:
            errors.append(
                f"{yaml_file.name}: process '{proc_name}' > step '{step_name}': "
                "has no activities (requires at least one activity)"
            )
        errors.extend(
            _check_duplicate_ids(
                activities, "id",
                f"process '{proc_name}' > step '{step_name}'",
                yaml_file.name,
            )
        )
        for a_idx, activity in enumerate(activities):
            act_name = activity.get("name", f"activity[{a_idx}]")
            if not activity.get("ai_fit"):
                errors.append(
                    f"{yaml_file.name}: process '{proc_name}' > step '{step_name}' > "
                    f"activity '{act_name}': missing 'ai_fit'"
                )
    return errors


def _validate_reference_schema(yaml_file: Path, data: dict) -> list[str]:
    errors: list[str] = []
    proc_name = data.get("title") or data.get("slug") or yaml_file.stem

    if not data.get("title") and not data.get("slug"):
        errors.append(f"{yaml_file.name}: missing 'title' or 'slug' identifier")

    stages = data.get("stages") or []
    if not stages:
        errors.append(
            f"{yaml_file.name}: process '{proc_name}' has no stages "
            "(requires at least one stage)"
        )

    errors.extend(_check_duplicate_ids(stages, "id", f"process '{proc_name}'", yaml_file.name))

    for s_idx, stage in enumerate(stages):
        stage_name = stage.get("name", f"stage[{s_idx}]")
        agentic = stage.get("agentic")
        if not agentic:
            errors.append(
                f"{yaml_file.name}: process '{proc_name}' > stage '{stage_name}': "
                "missing 'agentic' block"
            )
            continue
        support = agentic.get("support")
        if not support:
            errors.append(
                f"{yaml_file.name}: process '{proc_name}' > stage '{stage_name}': "
                "missing 'agentic.support' (ai-fit classification)"
            )
        elif support not in _VALID_AI_FIT:
            errors.append(
                f"{yaml_file.name}: process '{proc_name}' > stage '{stage_name}': "
                f"'agentic.support' value '{support}' is not valid "
                f"(expected one of {sorted(_VALID_AI_FIT)})"
            )
    return errors


def validate_all(output_dir: str | Path) -> list[str]:
    errors: list[str] = []
    out = Path(output_dir)

    if not out.is_dir():
        return [f"{out}: output directory does not exist"]

    yaml_files = sorted(out.glob("*.yaml"))
    if not yaml_files:
        return [f"{out}: no YAML files found in output directory"]

    for yaml_file in yaml_files:
        try:
            with yaml_file.open(encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
        except yaml.YAMLError as exc:
            errors.append(f"{yaml_file.name}: unparseable YAML — {exc}")
            continue

        if not isinstance(data, dict):
            errors.append(f"{yaml_file.name}: top-level value is not a mapping")
            continue

        schema = _detect_schema(data)
        if schema == "pydantic":
            errors.extend(_validate_pydantic_schema(yaml_file, data))
        elif schema == "reference":
            errors.extend(_validate_reference_schema(yaml_file, data))
        else:
            errors.append(
                f"{yaml_file.name}: unrecognised schema — "
                "must have either 'steps' (Pydantic pipeline) or 'stages' (reference schema)"
            )

    return errors


def check_terminology_dict(data: Any, file_name: str = "") -> list[str]:
    """Scan all string values in a raw YAML dict for forbidden terms."""
    violations: list[str] = []

    def _scan(obj: Any, path: str) -> None:
        if isinstance(obj, str):
            if _FORBIDDEN_PATTERN.search(obj):
                violations.append(
                    f"{file_name}: field '{path}' contains forbidden term"
                )
        elif isinstance(obj, dict):
            for k, v in obj.items():
                _scan(v, f"{path}.{k}" if path else k)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                _scan(item, f"{path}[{i}]")

    _scan(data, "")
    return violations


def check_terminology(library: ProcessLibrary) -> list[str]:
    violations: list[str] = []

    for proc in library.processes:
        for field in _TERMINOLOGY_FIELDS:
            value = getattr(proc, field, None)
            if value and _FORBIDDEN_PATTERN.search(str(value)):
                violations.append(
                    f"process '{proc.name}': field '{field}' contains forbidden term"
                )

        for step in proc.steps:
            for field in _TERMINOLOGY_FIELDS:
                value = getattr(step, field, None)
                if value and _FORBIDDEN_PATTERN.search(str(value)):
                    violations.append(
                        f"process '{proc.name}' > step '{step.name}': "
                        f"field '{field}' contains forbidden term"
                    )

            for activity in step.activities:
                for field in _TERMINOLOGY_FIELDS:
                    value = getattr(activity, field, None)
                    if value and _FORBIDDEN_PATTERN.search(str(value)):
                        violations.append(
                            f"process '{proc.name}' > step '{step.name}' > "
                            f"activity '{activity.name}': field '{field}' contains forbidden term"
                        )

    return violations
