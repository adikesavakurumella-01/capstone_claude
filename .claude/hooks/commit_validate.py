#!/usr/bin/env python3
"""PreToolUse(Bash) hook — validates git commit messages follow Conventional Commits.
Exit code 2 blocks the tool call when the message is non-compliant.
"""
import os
import json
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CONVENTIONAL_RE = re.compile(
    r'^(feat|fix|docs|test|chore|refactor|style|ci|perf|build)(\([a-z0-9_/-]+\))?: .{1,100}$'
)

tool_input = os.environ.get("CLAUDE_TOOL_INPUT", "{}")
try:
    data = json.loads(tool_input)
except json.JSONDecodeError:
    sys.exit(0)

command = data.get("command", "")
if "git commit" not in command:
    sys.exit(0)

# Extract commit message — handles -m "..." and -m '...' and heredoc EOF blocks
msg = ""
m = re.search(r'git commit[^"\']*-m\s+"([^"]+)"', command)
if not m:
    m = re.search(r"git commit[^'\"]*-m\s+'([^']+)'", command)
if not m:
    # heredoc: grab first non-empty line after EOF opening
    m = re.search(r'EOF\s*\n\s*(.+?)\s*\n', command, re.DOTALL)
if not m:
    sys.exit(0)

msg = m.group(1).strip().split("\n")[0]  # first line only

if not CONVENTIONAL_RE.match(msg):
    print()
    print("🚫 [SDLC] Commit message blocked — does not follow Conventional Commits.")
    print(f"   Got:      {msg}")
    print("   Pattern:  type(scope): description")
    print("   Types:    feat | fix | docs | test | chore | refactor | style | ci | perf | build")
    print("   Example:  docs(requirements): capture functional requirements and acceptance criteria")
    print()
    sys.exit(2)  # exit code 2 = block the tool call
