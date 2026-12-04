from __future__ import annotations

from pathlib import Path
from typing import Any

import docx


class IngestionError(Exception):
    pass


class DocxReader:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def extract(self) -> dict[str, Any]:
        doc = docx.Document(str(self._path))

        library_name = ""
        library_desc_parts: list[str] = []
        processes: list[dict] = []

        current_process: dict | None = None
        current_step: dict | None = None
        current_activity: dict | None = None
        current_level = 0  # 0=top 1=library 2=process 3=step 4=activity

        process_counter = 0
        step_counter = 0
        activity_counter = 0

        for para in doc.paragraphs:
            style_name = para.style.name
            text = para.text.strip()

            if not text:
                continue

            if style_name == "Heading 1":
                library_name = text
                current_level = 1

            elif style_name == "Heading 2":
                if current_activity is not None and current_step is not None:
                    current_step["activities"].append(current_activity)
                    current_activity = None
                if current_step is not None and current_process is not None:
                    current_process["steps"].append(current_step)
                    current_step = None

                process_counter += 1
                step_counter = 0
                activity_counter = 0
                current_process = {
                    "id": f"P-{process_counter:02d}",
                    "name": text,
                    "objective": "",
                    "steps": [],
                }
                processes.append(current_process)
                current_level = 2

            elif style_name == "Heading 3":
                if current_process is None:
                    continue
                if current_activity is not None and current_step is not None:
                    current_step["activities"].append(current_activity)
                    current_activity = None
                if current_step is not None:
                    current_process["steps"].append(current_step)

                step_counter += 1
                activity_counter = 0
                current_step = {
                    "id": f"P-{process_counter:02d}-S-{step_counter:02d}",
                    "name": text,
                    "description": "",
                    "activities": [],
                }
                current_level = 3

            elif style_name == "Heading 4":
                if current_step is None:
                    continue
                if current_activity is not None:
                    current_step["activities"].append(current_activity)

                activity_counter += 1
                current_activity = {
                    "id": f"P-{process_counter:02d}-S-{step_counter:02d}-A-{activity_counter:02d}",
                    "name": text,
                    "description": "",
                    "stakeholders": None,
                    "systems": None,
                    "decisions": None,
                    "inputs_outputs": None,
                    "key_controls": None,
                    "ai_fit": None,
                    "ai_fit_rationale": None,
                    "ai_fit_boundary": None,
                }
                current_level = 4

            else:
                if current_level == 1:
                    library_desc_parts.append(text)
                elif current_level == 2 and current_process is not None:
                    sep = " " if current_process["objective"] else ""
                    current_process["objective"] += sep + text
                elif current_level == 3 and current_step is not None:
                    sep = " " if current_step["description"] else ""
                    current_step["description"] += sep + text
                elif current_level == 4 and current_activity is not None:
                    sep = " " if current_activity["description"] else ""
                    current_activity["description"] += sep + text

        # Final flush
        if current_activity is not None and current_step is not None:
            current_step["activities"].append(current_activity)
        if current_step is not None and current_process is not None:
            current_process["steps"].append(current_step)

        if not processes:
            raise IngestionError(
                f"No processes found in '{self._path.name}': "
                "document has no Heading 2 paragraphs"
            )

        for proc in processes:
            if not proc["steps"]:
                raise IngestionError(
                    f"Process '{proc['name']}' has no steps: "
                    "no Heading 3 paragraphs found under this process heading"
                )
            for step in proc["steps"]:
                if not step["activities"]:
                    raise IngestionError(
                        f"Step '{step['name']}' in process '{proc['name']}' has no activities: "
                        "no Heading 4 paragraphs found under this step heading"
                    )

        return {
            "name": library_name or self._path.stem,
            "description": " ".join(library_desc_parts),
            "processes": processes,
        }
