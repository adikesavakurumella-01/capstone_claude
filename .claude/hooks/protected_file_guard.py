#!/usr/bin/env python3
"""PreToolUse(Write|Edit) hook — blocks writes to protected files.

Enforces Rule 4 (protected-files.md) at the tool level.
Exit code 2 blocks the tool call entirely.
"""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROTECTED_PATHS = {
    "data/output/product-development-and-pricing.yaml",
}

PROTECTED_PATTERNS = [
    "data/output/",
]

tool_input = os.environ.get("CLAUDE_TOOL_INPUT", "{}")
tool_name  = os.environ.get("CLAUDE_TOOL_NAME", "")

try:
    data = json.loads(tool_input)
except json.JSONDecodeError:
    sys.exit(0)

# Write uses file_path; Edit uses file_path too
file_path = data.get("file_path", "").replace("\\", "/")

if not file_path:
    sys.exit(0)

# Normalize to forward slashes for comparison
def is_protected(path: str) -> tuple[bool, str]:
    # Exact match
    for p in PROTECTED_PATHS:
        if path.endswith(p) or path == p:
            return True, p
    # Pattern match — block writes to data/output/ that aren't from the pipeline
    # Allow only if it looks like a generated YAML (not the reference file)
    for pattern in PROTECTED_PATTERNS:
        if pattern in path:
            basename = path.split("/")[-1]
            # Block the reference YAML specifically
            if basename == "product-development-and-pricing.yaml":
                return True, path
    return False, ""

blocked, matched = is_protected(file_path)

if blocked:
    print()
    print("🚫 [PROTECTED FILE] Write blocked by protected_file_guard.py")
    print(f"   File:   {file_path}")
    print(f"   Reason: This file is listed in .claude/rules/protected-files.md")
    print(f"           product-development-and-pricing.yaml must never be overwritten.")
    print(f"   Fix:    Use generate_lh_yamls.py to regenerate output YAMLs.")
    print()
    sys.exit(2)
