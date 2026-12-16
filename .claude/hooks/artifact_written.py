#!/usr/bin/env python3
"""PostToolUse(Write) hook — detects SDLC artifact writes and displays HITL gate reminder."""
import os
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SDLC_ARTIFACTS = {
    "requirements.md":      "Stage 1 — Requirements",
    "architecture.md":      "Stage 2 — Architecture",
    "design-review.md":     "Stage 3 — Design Review",
    "impl-plan.md":         "Stage 4 — Implementation Plan",
    "code-review.md":       "Stage 6 — Code Review",
    "verification-report.md": "Stage 7 — Verification Report",
    "CHANGELOG.md":         "Stage 8 — Changelog",
}

tool_input = os.environ.get("CLAUDE_TOOL_INPUT", "{}")
try:
    data = json.loads(tool_input)
except json.JSONDecodeError:
    sys.exit(0)

file_path = data.get("file_path", "")
matched_stage = None
for name, stage in SDLC_ARTIFACTS.items():
    if file_path.endswith(name) and "sdlc" in file_path:
        matched_stage = stage
        break

if matched_stage:
    print()
    print("┌─────────────────────────────────────────────────────────────┐")
    print(f"│  [SDLC GATE] {matched_stage}")
    print(f"│  Artifact written: {os.path.basename(file_path)}")
    print("│  → Claude must present the HITL approval prompt.")
    print("│  → Human must type 'y' or 'yes' before git commit.")
    print("└─────────────────────────────────────────────────────────────┘")
