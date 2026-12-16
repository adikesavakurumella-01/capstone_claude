#!/usr/bin/env python3
"""PreToolUse(Bash) hook — blocks git push to main/master and enforces branch naming.

Enforces Rule 2 (branch-naming.md) at the tool level.
Exit code 2 blocks the push entirely.
"""
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROTECTED_BRANCHES = {"main", "master"}
ALLOWED_PREFIXES   = ("feat/", "fix/", "chore/")

tool_input = os.environ.get("CLAUDE_TOOL_INPUT", "{}")

try:
    data = json.loads(tool_input)
except json.JSONDecodeError:
    sys.exit(0)

command = data.get("command", "")

# Only fire for git push commands
if "git push" not in command:
    sys.exit(0)

# Get current branch
try:
    result = subprocess.run(
        ["git", "branch", "--show-current"],
        capture_output=True, text=True, timeout=5
    )
    current_branch = result.stdout.strip()
except Exception:
    sys.exit(0)

if not current_branch:
    sys.exit(0)

# Block push directly to protected branches
if current_branch in PROTECTED_BRANCHES:
    print()
    print("🚫 [BRANCH GUARD] Push blocked by branch_guard.py")
    print(f"   Branch: {current_branch}")
    print(f"   Reason: Direct pushes to '{current_branch}' are not allowed.")
    print(f"   Fix:    Create a feature branch first:")
    print(f"           git checkout -b feat/{{story-id}}")
    print(f"           Then push from there and open a PR.")
    print()
    sys.exit(2)

# Warn if branch name doesn't follow convention (non-blocking for non-main branches)
if not any(current_branch.startswith(p) for p in ALLOWED_PREFIXES):
    print()
    print("⚠️  [BRANCH NAMING] branch_guard.py")
    print(f"   Branch: {current_branch}")
    print(f"   Expected prefix: feat/ | fix/ | chore/  (Rule 2 — branch-naming.md)")
    print(f"   The push will proceed, but consider renaming the branch.")
    print()
    # Non-blocking — just warn
    sys.exit(0)
