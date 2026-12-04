from __future__ import annotations

import re
from pathlib import Path

import yaml

from src.models import ProcessLibrary

_FORBIDDEN_PATTERN = re.compile(
    r"\b(automation|automated|already automated)\b", re.IGNORECASE
)

_REQUIRED_TOP_KEYS = ("name", "objective", "steps")

_TERMINOLOGY_FIELDS = (
    "name", "description", "objective",
    "stakeholders", "systems", "decisions",
    "inputs_outputs", "key_controls",
    "ai_fit_rationale", "ai_fit_boundary",
)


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

        for key in _REQUIRED_TOP_KEYS:
            if key not in data:
                errors.append(f"{yaml_file.name}: missing required key '{key}'")

        proc_name = data.get("name", yaml_file.stem)

        steps = data.get("steps") or []
        if not steps:
            errors.append(
                f"{yaml_file.name}: process '{proc_name}' has no steps "
                "(requires at least one step with at least one activity)"
            )

        for s_idx, step in enumerate(steps):
            step_name = step.get("name", f"step[{s_idx}]")

            activities = step.get("activities") or []
            if not activities:
                errors.append(
                    f"{yaml_file.name}: process '{proc_name}' > step '{step_name}': "
                    "has no activities (requires at least one activity)"
                )

            for a_idx, activity in enumerate(activities):
                act_name = activity.get("name", f"activity[{a_idx}]")
                if not activity.get("ai_fit"):
                    errors.append(
                        f"{yaml_file.name}: process '{proc_name}' > step '{step_name}' > "
                        f"activity '{act_name}': missing 'ai_fit'"
                    )

    return errors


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
