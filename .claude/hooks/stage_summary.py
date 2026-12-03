#!/usr/bin/env python3
"""Stop hook — displays current SDLC pipeline state as a summary table."""
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SDLC_DIR = "sdlc"

STAGES = [
    ("1", "Requirements",       "requirements.md"),
    ("2", "Architecture",       "architecture.md"),
    ("3", "Design Review",      "design-review.md"),
    ("4", "Impl Planning",      "impl-plan.md"),
    ("5", "Implementation",     None),
    ("6", "Code Review",        "code-review.md"),
    ("7", "Verify",             "verification-report.md"),
    ("8", "PR / Changelog",     "CHANGELOG.md"),
]

def stage_done(artifact):
    if artifact is None:
        # Stage 5: check for any source directory
        return any(os.path.exists(d) for d in ("src", "app", "lib", "api"))
    return os.path.exists(os.path.join(SDLC_DIR, artifact))

completed = sum(1 for _, _, a in STAGES if stage_done(a))
total = len(STAGES)

print()
print("┌──────────────────────────────────────────────────┐")
print("│           SDLC PIPELINE STATE                   │")
print("├──────────────────────────────────────────────────┤")
for num, name, artifact in STAGES:
    done = stage_done(artifact)
    icon = "✅" if done else "⬜"
    status = "complete" if done else "pending"
    print(f"│  {icon}  Step {num}: {name:<22} {status:<10}│")
print("├──────────────────────────────────────────────────┤")
print(f"│  Progress: {completed}/{total} stages complete{' ' * 24}│")
print("└──────────────────────────────────────────────────┘")
print()
