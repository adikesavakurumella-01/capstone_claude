#!/usr/bin/env python3
"""
One-shot script: replace all forbidden terms in data/output/*.yaml with
canonical AI-fit alternatives, then validate the result.

Forbidden: automation, automated, already automated  (case-insensitive, word-boundary)
Canonical: AI agent (human-readable fields)
"""
import re
import sys
from pathlib import Path

import yaml

# ---------------------------------------------------------------------------
# Targeted phrase-level replacements (order matters — most specific first)
# ---------------------------------------------------------------------------
REPLACEMENTS = [
    # summaries — "automation-level analysis" describes the source-doc column
    ("automation-level analysis",           "AI-fit level analysis"),
    # process step names and does fields
    ("Automated ordering of medical requirements",   "AI agent ordering of medical requirements"),
    ("Automated data-quality rule execution",        "AI agent data-quality rule execution"),
    ("Automated simple-case pass-through",           "AI agent simple-case pass-through"),
    ("Automated scoring in the triage layer",        "AI agent scoring in the triage layer"),
    ("Automated reminder workflow",                  "AI agent reminder workflow"),
    ("Automated regulatory-report generation",       "AI agent regulatory-report generation"),
    ("Automated flagging plus third-party tracing",  "AI agent flagging plus third-party tracing"),
    # system descriptions
    ("automated pre-maturity notices",          "AI agent pre-maturity notices"),
    ("automated reminders against a requirements register",
                                               "AI agent reminders against a requirements register"),
    ("automated request generation and response parsing",
                                               "AI agent request generation and response parsing"),
    ("automated application-vs-claim disclosure comparison",
                                               "AI agent application-vs-claim disclosure comparison"),
    ("automated A/E attribution and rule-impact simulation",
                                               "AI agent A/E attribution and rule-impact simulation"),
    ("automated rule-performance attribution", "AI agent rule-performance attribution"),
    ("automated file review vs. sampling",     "AI agent file review vs. sampling"),
    ("automated decisions",                    "AI agent decisions"),
    ("automated nudges",                       "AI agent nudges"),
    # treaty/onboarding automation in systems lists
    ("Treaty automation in the reinsurance module",
                                               "AI agent treaty processing in the reinsurance module"),
    ("Onboarding automation with regulator licence-register integration",
                                               "AI agent-driven onboarding with regulator licence-register integration"),
    ("Treaty automation with finance reconciliation",
                                               "AI agent treaty processing with finance reconciliation"),
    # Does not apply to: entries that contain the forbidden term
    ("Does not apply to: Automated ordering of medical requirements",
     "Does not apply to: AI agent ordering of medical requirements"),
]

# Fallback: catch any remaining word-boundary occurrences
_FORBIDDEN_RE = re.compile(r"\b(already automated|automation|automated)\b", re.IGNORECASE)

def _fallback_replace(text: str) -> str:
    """Replace any remaining forbidden terms not caught by phrase replacements."""
    def _sub(m: re.Match) -> str:
        term = m.group(0)
        if term.lower() == "already automated":
            return "AI agent-ready"
        if term[0].isupper():
            return "AI agent"
        return "AI agent"
    return _FORBIDDEN_RE.sub(_sub, text)


def fix_file(path: Path) -> int:
    """Apply all replacements to a single YAML file. Returns number of changes."""
    text = path.read_text(encoding="utf-8")
    original = text

    for old, new in REPLACEMENTS:
        text = text.replace(old, new)

    # Fallback for anything still remaining
    text = _fallback_replace(text)

    if text == original:
        print(f"  no changes: {path.name}")
        return 0

    # Verify the fixed text is still valid YAML
    try:
        yaml.safe_load(text)
    except yaml.YAMLError as exc:
        print(f"  ERROR: {path.name} became invalid YAML after fix — {exc}", file=sys.stderr)
        sys.exit(1)

    path.write_text(text, encoding="utf-8")
    changes = sum(1 for a, b in zip(original.splitlines(), text.splitlines()) if a != b)
    print(f"  fixed ({changes} line(s) changed): {path.name}")
    return changes


def main() -> None:
    output_dir = Path("data/output")
    yaml_files = sorted(output_dir.glob("*.yaml"))

    if not yaml_files:
        print("No YAML files found in data/output/")
        sys.exit(1)

    print("Applying terminology fixes...")
    total = sum(fix_file(f) for f in yaml_files)
    print(f"\n{total} line(s) changed across {len(yaml_files)} file(s).")

    # Run the validator to confirm
    print("\nRunning validate_yaml.py to confirm...")
    import subprocess
    result = subprocess.run(
        [sys.executable, "validate_yaml.py", "--output-dir", "data/output/"],
        capture_output=True, text=True
    )
    print(result.stdout or result.stderr)
    if result.returncode == 0:
        print("All terminology checks pass.")
    else:
        print("Remaining violations — check output above.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
