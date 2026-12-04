from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from src.models import Activity, AIFit, Process, ProcessLibrary, Step

_OPTIONAL_CONTENT = (
    "stakeholders",
    "systems",
    "decisions",
    "inputs_outputs",
    "key_controls",
)


def transform(raw_dict: dict[str, Any]) -> ProcessLibrary:
    processes: list[Process] = []

    for p_idx, raw_proc in enumerate(raw_dict.get("processes", [])):
        p_path = f"processes[{p_idx}]"
        steps: list[Step] = []

        for s_idx, raw_step in enumerate(raw_proc.get("steps", [])):
            s_path = f"{p_path}.steps[{s_idx}]"
            activities: list[Activity] = []

            for a_idx, raw_act in enumerate(raw_step.get("activities", [])):
                a_path = f"{s_path}.activities[{a_idx}]"

                # Validate ai_fit before Pydantic sees it so the error message
                # carries the full field path rather than a bare ValidationError.
                raw_ai_fit = raw_act.get("ai_fit")
                if raw_ai_fit is None:
                    raise ValueError(f"{a_path}.ai_fit: required field is missing")
                try:
                    AIFit(raw_ai_fit)
                except ValueError:
                    valid = [e.value for e in AIFit]
                    raise ValueError(
                        f"{a_path}.ai_fit: '{raw_ai_fit}' is not a valid AIFit value "
                        f"(expected one of {valid})"
                    )

                activity_data = {
                    "id": raw_act.get("id", f"A-{a_idx + 1:02d}"),
                    "name": raw_act.get("name", ""),
                    "description": raw_act.get("description", ""),
                    "ai_fit": raw_ai_fit,
                    "ai_fit_rationale": raw_act.get("ai_fit_rationale") or "",
                    "ai_fit_boundary": raw_act.get("ai_fit_boundary") or "",
                }
                for field in _OPTIONAL_CONTENT:
                    activity_data[field] = raw_act.get(field)  # None when absent

                try:
                    activities.append(Activity(**activity_data))
                except ValidationError as exc:
                    raise ValueError(f"{a_path}: {exc}") from exc

            steps.append(
                Step(
                    id=raw_step.get("id", f"S-{s_idx + 1:02d}"),
                    name=raw_step.get("name", ""),
                    description=raw_step.get("description", ""),
                    activities=activities,
                )
            )

        processes.append(
            Process(
                id=raw_proc.get("id", f"P-{p_idx + 1:02d}"),
                name=raw_proc.get("name", ""),
                objective=raw_proc.get("objective", ""),
                steps=steps,
            )
        )

    return ProcessLibrary(
        name=raw_dict.get("name", ""),
        description=raw_dict.get("description", ""),
        processes=processes,
    )
