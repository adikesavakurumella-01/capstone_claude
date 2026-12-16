"""
Purpose-specific extractor for the Life & Health Insurance Value Chain .docx.

The source document uses Normal-style numbered paragraphs as a table-of-contents
header section, followed by 24 five-column activity tables (one per process step).
This module maps them to the reference YAML schema used by
product-development-and-pricing.yaml (stages / agentic blocks).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import docx
import yaml

# ---------------------------------------------------------------------------
# ai_fit derivation
# ---------------------------------------------------------------------------

_FIT_ORDER = ["agent", "agent_assisted", "human_led", "human_only"]


def _derive_support(activities: list[dict]) -> str:
    counts: dict[str, int] = {k: 0 for k in _FIT_ORDER}
    for act in activities:
        level = act["automation_level"].lower()
        ai_flag = act["ai_candidate"].lower()
        if "fully" in level:
            counts["agent"] += 1
        elif "semi" in level:
            counts["agent_assisted"] += 1
        elif "manual" in level:
            if ai_flag.startswith("yes"):
                counts["human_led"] += 1
            else:
                counts["human_only"] += 1
    # Highest count wins; ties broken toward more agentic
    return max(_FIT_ORDER, key=lambda k: (counts[k], -_FIT_ORDER.index(k)))


# ---------------------------------------------------------------------------
# Field builders
# ---------------------------------------------------------------------------

def _extract_systems(activities: list[dict]) -> list[str]:
    seen: set[str] = set()
    systems: list[str] = []
    for act in activities:
        for segment in act.get("notes", "").split(";"):
            first = segment.split(".")[0].strip()
            if first and len(first) < 70 and first.lower() not in seen:
                seen.add(first.lower())
                systems.append(first)
    return systems[:8]


def _strip_prefix(text: str, prefix_re: str) -> str:
    return re.sub(prefix_re, "", text, flags=re.IGNORECASE).strip()


def _build_agentic_does(activities: list[dict]) -> str:
    ai_acts = [
        (a["name"], _strip_prefix(a["ai_candidate"], r"^yes\s*[—\-]\s*"))
        for a in activities
        if a["ai_candidate"].lower().startswith("yes")
    ]
    if not ai_acts:
        return "No activities in this stage carry an AI candidacy rating."
    parts = [f"{n} ({e})" if e else n for n, e in ai_acts[:6]]
    tail = f"; and {len(ai_acts) - 6} further AI-applicable activities" if len(ai_acts) > 6 else ""
    return "; ".join(parts) + tail + "."


def _build_agentic_limit(activities: list[dict]) -> str:
    no_ai = [
        (a["name"], _strip_prefix(a["ai_candidate"], r"^no\s*[—\-]\s*"))
        for a in activities
        if not a["ai_candidate"].lower().startswith("yes")
    ]
    if not no_ai:
        return "All activities in this stage carry an AI candidacy rating."
    parts = [f"{n} ({e})" if e else n for n, e in no_ai[:5]]
    tail = (
        f"; and {len(no_ai) - 5} further non-AI activities" if len(no_ai) > 5 else ""
    )
    return "Does not apply to: " + "; ".join(parts) + tail + "."


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _build_stage(step_id: str, step_name: str, activities: list[dict]) -> dict:
    act_names = "; ".join(a["name"] for a in activities)
    does = f"Covers {len(activities)} activities: {act_names}."
    return {
        "id": _slugify(step_name),
        "name": f"{step_name} ({step_id})",
        "does": does,
        "inputs": [],
        "outputs": [],
        "systems": _extract_systems(activities),
        "agentic": {
            "support": _derive_support(activities),
            "does": _build_agentic_does(activities),
            "limit": _build_agentic_limit(activities),
            "data": ["clients_own"],
            "precision": "screen",
        },
    }


def _build_function_yaml(
    slug: str,
    title: str,
    steps: list[tuple[str, str, list[dict]]],
) -> dict:
    stages = [_build_stage(sid, sname, acts) for sid, sname, acts in steps]
    return {
        "slug": slug,
        "title": title,
        "family": "industry",
        "domain": "life, health",
        "maturity": "draft",
        "updated": "2026-12-04",
        "summary": (
            f"Activity-level breakdown of the {title} value-chain function "
            f"for Life & Health insurance, covering {len(steps)} process steps "
            f"with AI-fit classification derived from automation-level analysis "
            f"of the source value-chain document."
        ),
        "stages": stages,
    }


# ---------------------------------------------------------------------------
# Document parsing
# ---------------------------------------------------------------------------

_FUNC_RE = re.compile(r"^(\d+)\.\s+(.+)$")
_STEP_RE = re.compile(r"^(\d+\.\d+)\s+(.+)$")


def _parse_hierarchy(doc: docx.Document) -> tuple[list, list]:
    """Return (functions_ordered, steps_ordered) from document paragraphs."""
    functions: list[tuple[str, str]] = []
    steps: list[tuple[str, str, str]] = []  # (func_id, step_id, step_name)
    seen_funcs: set[str] = set()

    for para in doc.paragraphs:
        text = para.text.strip()
        step_m = _STEP_RE.match(text)
        func_m = _FUNC_RE.match(text)

        if step_m:
            step_id = step_m.group(1)
            step_name = step_m.group(2).strip()
            func_id = step_id.split(".")[0]
            steps.append((func_id, step_id, step_name))
        elif func_m:
            func_id = func_m.group(1)
            func_name = func_m.group(2).strip()
            if re.match(r"^\d$", func_id) and func_id not in seen_funcs:
                seen_funcs.add(func_id)
                functions.append((func_id, func_name))

    return functions, steps


def _parse_activity_tables(doc: docx.Document) -> list[list[dict]]:
    """Return activity rows from every 5-column activity table."""
    tables: list[list[dict]] = []
    for tbl in doc.tables:
        rows = tbl.rows
        if not rows:
            continue
        header = [c.text.strip().lower() for c in rows[0].cells]
        if len(header) >= 5 and "activity" in header[0] and "automation" in header[2]:
            acts = []
            for row in rows[1:]:
                cells = [c.text.strip() for c in row.cells]
                if len(cells) >= 5 and cells[0]:
                    acts.append(
                        {
                            "name": cells[0],
                            "description": cells[1],
                            "automation_level": cells[2],
                            "ai_candidate": cells[3],
                            "notes": cells[4],
                        }
                    )
            if acts:
                tables.append(acts)
    return tables


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def parse_and_generate(
    source_path: str | Path,
    output_dir: str | Path,
) -> list[Path]:
    """
    Parse the L&H source .docx and write one YAML per value-chain function
    into output_dir.  Returns the list of written file paths.
    """
    source_path = Path(source_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = docx.Document(str(source_path))
    functions, steps = _parse_hierarchy(doc)
    activity_tables = _parse_activity_tables(doc)

    if len(steps) != len(activity_tables):
        raise ValueError(
            f"Step count ({len(steps)}) does not match activity table count "
            f"({len(activity_tables)}). Cannot map steps to tables."
        )

    # Pair each step with its activity table (order-aligned)
    step_data: list[tuple[str, str, str, list[dict]]] = [
        (func_id, step_id, step_name, acts)
        for (func_id, step_id, step_name), acts in zip(steps, activity_tables)
    ]

    written: list[Path] = []

    for func_id, func_name in functions:
        func_steps = [
            (sid, sname, acts)
            for fid, sid, sname, acts in step_data
            if fid == func_id
        ]
        # Sort numerically by step id (e.g. 1.1 < 1.2 < 1.10)
        func_steps.sort(key=lambda x: [int(n) for n in x[0].split(".")])

        if not func_steps:
            continue

        slug = _slugify(re.sub(r"\s*\(.*?\)\s*$", "", func_name))
        dest = output_dir / f"{slug}.yaml"
        payload = _build_function_yaml(slug, func_name, func_steps)

        with dest.open("w", encoding="utf-8") as fh:
            yaml.dump(
                payload,
                fh,
                allow_unicode=True,
                sort_keys=False,
                default_flow_style=False,
                width=100,
            )
        written.append(dest)

    return written
