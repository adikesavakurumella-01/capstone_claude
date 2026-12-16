#!/usr/bin/env python3
"""Validate all YAML files in the output directory for structure and terminology."""

import argparse
import sys

from src.validator import validate_all, check_terminology, check_terminology_dict

import yaml
from pathlib import Path
from src.models import ProcessLibrary, Process, Step, Activity, AIFit


def _load_library_from_output(output_dir: str) -> ProcessLibrary | None:
    """Reconstruct a ProcessLibrary from generated YAML files for terminology checks."""
    out = Path(output_dir)
    processes: list[Process] = []

    for yaml_file in sorted(out.glob("*.yaml")):
        try:
            data = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue

        steps: list[Step] = []
        for raw_step in data.get("steps", []):
            activities: list[Activity] = []
            for raw_act in raw_step.get("activities", []):
                ai_fit_val = raw_act.get("ai_fit")
                try:
                    ai_fit = AIFit(ai_fit_val)
                except (ValueError, TypeError):
                    continue
                activities.append(Activity(
                    id=raw_act.get("id", ""),
                    name=raw_act.get("name", ""),
                    description=raw_act.get("description", ""),
                    stakeholders=raw_act.get("stakeholders"),
                    systems=raw_act.get("systems"),
                    decisions=raw_act.get("decisions"),
                    inputs_outputs=raw_act.get("inputs_outputs"),
                    key_controls=raw_act.get("key_controls"),
                    ai_fit=ai_fit,
                    ai_fit_rationale=raw_act.get("ai_fit_rationale") or "n/a",
                    ai_fit_boundary=raw_act.get("ai_fit_boundary") or "n/a",
                ))
            if activities:
                steps.append(Step(
                    id=raw_step.get("id", ""),
                    name=raw_step.get("name", ""),
                    description=raw_step.get("description", ""),
                    activities=activities,
                ))

        if steps:
            processes.append(Process(
                id=data.get("id", ""),
                name=data.get("name", ""),
                objective=data.get("objective", ""),
                steps=steps,
            ))

    if not processes:
        return None

    return ProcessLibrary(name="output", description="", processes=processes)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate generated YAML process files for structure and terminology."
    )
    parser.add_argument("--output-dir", required=True, metavar="PATH",
                        help="Directory containing generated YAML files to validate")
    args = parser.parse_args()

    errors = validate_all(args.output_dir)

    # Terminology check: use Pydantic model for pydantic-schema YAMLs,
    # raw dict scan for reference-schema YAMLs
    term_violations: list[str] = []
    out = Path(args.output_dir)
    for yaml_file in sorted(out.glob("*.yaml")):
        try:
            data = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        if "stages" in data:
            term_violations.extend(check_terminology_dict(data, yaml_file.name))

    library = _load_library_from_output(args.output_dir)
    if library:
        term_violations.extend(check_terminology(library))

    all_issues = errors + term_violations

    if all_issues:
        for issue in all_issues:
            print(issue)
        sys.exit(1)

    print("All checks passed.")


if __name__ == "__main__":
    main()
