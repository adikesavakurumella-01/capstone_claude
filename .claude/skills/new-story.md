---
name: new-story
description: Guided setup for starting a new user story — validates the branch name, creates the story folder structure, and confirms all conventions are in place before Stage 1 begins.
---

You are running the **new story setup**. Walk through every step below before the user starts `/requirements-analyst`.

## Step 1 — Get the Story ID

Ask: "What is the story ID or ticket number for this new story? (e.g. EPMCDMETST-99999 or a kebab-case slug like `claims-automation`)"

Wait for the answer. Store it as `{story-id}`.

## Step 2 — Branch Check and Setup

```bash
git branch --show-current
git status --short
```

**Case A — On main or master:**
```bash
git checkout -b feat/{story-id}
git push -u origin feat/{story-id}
```
Confirm: "Created and pushed branch `feat/{story-id}`."

**Case B — On a branch that doesn't follow the convention:**
Display: "Current branch does not follow the naming convention (`feat/{story-id}`, `fix/{story-id}`, or `chore/{topic}`)."
Ask: "Should I rename it to `feat/{story-id}`? [y/N]"
On `y`:
```bash
git branch -m feat/{story-id}
git push -u origin feat/{story-id}
```

**Case C — Already on a correctly named branch:**
Confirm: "Branch `{current-branch}` looks good. Continuing."

**If there are uncommitted changes on the current branch:** warn and ask the human to stash or commit them before proceeding.

## Step 3 — Create Story Folder Structure

```bash
python -c "
import os
story_id = '{story-id}'
os.makedirs(f'stories/{story_id}/sdlc', exist_ok=True)
os.makedirs(f'stories/{story_id}/tests', exist_ok=True)
open(f'stories/{story_id}/tests/__init__.py', 'a').close()
print(f'Created stories/{story_id}/sdlc/')
print(f'Created stories/{story_id}/tests/')
print(f'Created stories/{story_id}/tests/__init__.py')
"
```

## Step 4 — Conventions Reminder

Display the following checklist so the human confirms awareness before Stage 1 starts:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  NEW STORY SETUP — {story-id}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ Branch:   feat/{story-id}
  ✅ Folders:  stories/{story-id}/sdlc/
               stories/{story-id}/tests/

  REMINDERS (from CLAUDE.md):
  ─────────────────────────────────────────────────
  📋 Commit format : feat(scope): description
  🔒 Hard gate S3  : all CRITICAL/HIGH → [RESOLVED]
  🔒 Hard gate S6  : Correctness + Security → [RESOLVED]
  📊 Coverage      : must stay ≥ 80% (Stage 7 blocks if not)
  🚫 Protected     : data/output/product-development-and-pricing.yaml
  🏷  Terminology  : "AI agent" / ai_agent — never "automation"
  ✂️  No speculation: implement only what requirements.md says
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Step 5 — Hand Off to Stage 1

Display:
```
Setup complete. Run /requirements-analyst to begin Stage 1.
Paste your user story or provide a file path when prompted.
```

Do not start the requirements-analyst automatically — wait for the human to invoke it.
