#!/usr/bin/env python3
"""Stop hook — displays current SDLC pipeline state as a summary table."""
import glob
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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


def find_active_sdlc_dir() -> str | None:
    """Return the most recently modified story's sdlc/ dir, or None."""
    candidates = glob.glob("stories/*/sdlc/requirements.md")
    if not candidates:
        return None
    latest = sorted(candidates, key=os.path.getmtime, reverse=True)[0]
    return os.path.dirname(latest)


def stage_done(sdlc_dir: str, artifact: str | None) -> bool:
    if artifact is None:
        return any(os.path.exists(d) for d in ("src", "app", "lib", "api"))
    return os.path.exists(os.path.join(sdlc_dir, artifact))


sdlc_dir = find_active_sdlc_dir()

# Derive display label: stories/EPMCDMETST-71038/sdlc → EPMCDMETST-71038
if sdlc_dir:
    story_id = sdlc_dir.replace("\\", "/").split("/")[-2]
else:
    story_id = "none"
    sdlc_dir = "sdlc"  # fallback for legacy layout

completed = sum(1 for _, _, a in STAGES if stage_done(sdlc_dir, a))
total = len(STAGES)

print()
print("┌──────────────────────────────────────────────────┐")
print(f"│  SDLC PIPELINE STATE  [{story_id}]")
print("├──────────────────────────────────────────────────┤")
for num, name, artifact in STAGES:
    done = stage_done(sdlc_dir, artifact)
    icon = "✅" if done else "⬜"
    status = "complete" if done else "pending"
    print(f"│  {icon}  Step {num}: {name:<22} {status:<10}│")
print("├──────────────────────────────────────────────────┤")
print(f"│  Progress: {completed}/{total} stages complete{' ' * 24}│")
print("└──────────────────────────────────────────────────┘")
print()
