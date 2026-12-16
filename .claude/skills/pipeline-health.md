---
name: pipeline-health
description: Pre-PR health check — runs pytest, validate_yaml.py, and verifies all SDLC artifacts are committed. Invoke with /pipeline-health before Stage 8.
---

You are running a **pipeline health check**. Work through every check below in order, report each result as PASS or FAIL, and produce a final verdict at the end.

## Step 1 — Identify Active Story

```bash
python -c "import glob, os; files = glob.glob('stories/*/sdlc/requirements.md'); print(os.path.dirname(sorted(files, key=os.path.getmtime, reverse=True)[0]) if files else 'NONE')"
```

If no story is found, halt: "No active story detected — run /requirements-analyst first."

Derive `{sdlc-path}` and `{story-id}` from the result.

## Step 2 — Branch Name Check

```bash
git branch --show-current
```

Verify the branch name matches one of:
- `feat/{story-id}` or `feat/...`
- `fix/{story-id}` or `fix/...`
- `chore/...`

Report: ✅ PASS if compliant, ❌ FAIL with the actual branch name if not.

## Step 3 — SDLC Artifacts Check

Check each artifact exists AND is committed (not just present on disk):

```bash
git status --short
```

For each of the 7 required artifacts under `{sdlc-path}/`:
- `requirements.md`
- `architecture.md`
- `design-review.md`
- `impl-plan.md`
- `code-review.md`
- `verification-report.md`
- `CHANGELOG.md`

Report: ✅ PASS if all 7 exist and none appear in `git status` output as modified/untracked.
Report: ❌ FAIL and list each missing or uncommitted artifact.

## Step 4 — Hard Gate Status Check

Read `{sdlc-path}/design-review.md` and grep for `CRITICAL` or `HIGH` lines not containing `[RESOLVED]`.
Read `{sdlc-path}/code-review.md` and grep for `Correctness` or `Security` findings not marked `[RESOLVED]`.

Report: ✅ PASS if zero unresolved CRITICAL/HIGH findings across both files.
Report: ❌ FAIL and list each unresolved finding by ID.

## Step 5 — Test Suite

```bash
python -m pytest --cov=src --cov-report=term-missing -q 2>&1
```

Report:
- ✅ PASS if all tests pass AND overall coverage ≥ 80%
- ❌ FAIL — TESTS if any test fails; list failing test names
- ❌ FAIL — COVERAGE if coverage < 80%; show the actual percentage

## Step 6 — YAML Validation

```bash
python validate_yaml.py --output-dir data/output/
```

Report: ✅ PASS if exit code is 0.
Report: ❌ FAIL and paste the full violation output if exit code is 1.

## Step 7 — Uncommitted Changes

```bash
git status --short
```

Report: ✅ PASS if working tree is clean (no modified or untracked files in `src/`, `stories/`, `data/output/`).
Report: ⚠ WARN and list any uncommitted files found in those paths.

## Final Report

Print a summary table:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  PIPELINE HEALTH — {story-id}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Branch name          ✅ PASS / ❌ FAIL
  SDLC artifacts       ✅ PASS / ❌ FAIL
  Hard gates cleared   ✅ PASS / ❌ FAIL
  Test suite           ✅ PASS / ❌ FAIL  (N/N passed, XX% coverage)
  YAML validation      ✅ PASS / ❌ FAIL
  Uncommitted changes  ✅ PASS / ⚠ WARN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Verdict: ✅ READY FOR PR  /  ❌ NOT READY — N issue(s) found
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

If verdict is ❌ NOT READY, list each failing check with a one-line fix instruction.
If verdict is ✅ READY FOR PR, suggest running `/pr-engineer` to proceed to Stage 8.
