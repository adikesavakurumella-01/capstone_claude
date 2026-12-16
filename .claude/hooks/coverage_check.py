#!/usr/bin/env python3
"""PostToolUse(Bash) hook — checks pytest coverage after every test run.

Fires after any pytest / python -m pytest command.
Parses the TOTAL coverage line and warns if below 80% (Rule 3).
Does NOT block (exit 0 always) — advisory only.
"""
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

COVERAGE_FLOOR = 80

tool_input  = os.environ.get("CLAUDE_TOOL_INPUT", "{}")
tool_output = os.environ.get("CLAUDE_TOOL_RESULT", "")

try:
    data = json.loads(tool_input)
except json.JSONDecodeError:
    sys.exit(0)

command = data.get("command", "")

# Only fire for pytest commands
if not any(x in command for x in ("pytest", "python -m pytest")):
    sys.exit(0)

# Parse coverage from output — matches lines like:
#   TOTAL   284   23   92%
#   TOTAL                                284     23    92%
coverage_re = re.compile(r"TOTAL\s+\d+\s+\d+\s+(\d+)%")
match = coverage_re.search(tool_output)

if not match:
    # No coverage data in output — pytest may have been run without --cov
    sys.exit(0)

coverage = int(match.group(1))

if coverage < COVERAGE_FLOOR:
    print()
    print("⚠️  [COVERAGE BELOW FLOOR] coverage_check.py")
    print(f"   Current coverage : {coverage}%")
    print(f"   Required minimum : {COVERAGE_FLOOR}%  (Rule 3 — test-coverage.md)")
    print(f"   Stage 7 is BLOCKED until coverage reaches {COVERAGE_FLOOR}%.")
    print(f"   Action: generate missing tests and re-run pytest --cov=src")
    print()
else:
    print()
    print(f"✅ [COVERAGE OK] {coverage}% — meets the {COVERAGE_FLOOR}% floor (Rule 3)")
    print()
