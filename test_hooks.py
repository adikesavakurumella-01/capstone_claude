#!/usr/bin/env python3
"""
Hook test runner — simulates each hook's trigger conditions and verifies
exit codes and output. Run with: python test_hooks.py
"""
import json
import os
import subprocess
import sys
import textwrap

# ── Helpers ────────────────────────────────────────────────────────────────

PASS  = "✅ PASS"
FAIL  = "❌ FAIL"
results: list[tuple[str, str, str]] = []  # (hook, case, verdict)


def run_hook(
    script: str,
    tool_input: dict,
    tool_result: str = "",
    tool_name: str = "",
) -> tuple[int, str]:
    """Run a hook script with the given simulated tool context."""
    env = os.environ.copy()
    env["CLAUDE_TOOL_INPUT"]  = json.dumps(tool_input)
    env["CLAUDE_TOOL_RESULT"] = tool_result
    env["CLAUDE_TOOL_NAME"]   = tool_name
    env["PYTHONIOENCODING"]   = "utf-8"
    proc = subprocess.run(
        [sys.executable, script],
        capture_output=True, env=env
    )
    stdout = (proc.stdout or b"").decode("utf-8", errors="replace")
    stderr = (proc.stderr or b"").decode("utf-8", errors="replace")
    return proc.returncode, stdout + stderr


def check(hook: str, case: str, exitcode: int, output: str,
          expect_exit: int, expect_in: str = "", expect_not_in: str = ""):
    ok = exitcode == expect_exit
    if expect_in     and expect_in     not in output: ok = False
    if expect_not_in and expect_not_in in output:     ok = False
    verdict = PASS if ok else FAIL
    results.append((hook, case, verdict))
    status = "PASS" if ok else f"FAIL (exit={exitcode})"
    print(f"  {'✅' if ok else '❌'} [{status}] {case}")
    if not ok:
        print(f"       Expected exit={expect_exit}, got exit={exitcode}")
        if expect_in     and expect_in     not in output:
            print(f"       Expected output to contain: {repr(expect_in)}")
        if expect_not_in and expect_not_in in output:
            print(f"       Expected output NOT to contain: {repr(expect_not_in)}")
        if output.strip():
            print(textwrap.indent(output.strip()[:300], "       | "))


# ── 1. commit_validate.py ──────────────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  commit_validate.py")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

HOOK = ".claude/hooks/commit_validate.py"

# Valid commit message → pass through
code, out = run_hook(HOOK, {"command": 'git commit -m "feat(impl): add DocxReader"'})
check(HOOK, "Valid commit message → exit 0", code, out, expect_exit=0)

# Invalid message (no type) → blocked
code, out = run_hook(HOOK, {"command": 'git commit -m "added new file"'})
check(HOOK, "Invalid message (no type) → exit 2", code, out, expect_exit=2,
      expect_in="Conventional Commits")

# Invalid message (wrong type) → blocked
code, out = run_hook(HOOK, {"command": 'git commit -m "update: something"'})
check(HOOK, "Invalid type prefix → exit 2", code, out, expect_exit=2)

# Non-commit bash command → pass through
code, out = run_hook(HOOK, {"command": "git status"})
check(HOOK, "Non-commit command → exit 0", code, out, expect_exit=0)

# Heredoc-style commit → pass through
code, out = run_hook(HOOK, {"command": "git commit -m $'docs(requirements): add FR and NFR\n\nCo-Authored-By: Claude'"})
check(HOOK, "docs(requirements) heredoc style → exit 0", code, out, expect_exit=0)


# ── 2. branch_guard.py ────────────────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  branch_guard.py")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

HOOK = ".claude/hooks/branch_guard.py"

# Non-push command → pass through
code, out = run_hook(HOOK, {"command": "git status"})
check(HOOK, "Non-push command → exit 0", code, out, expect_exit=0)

# git push on current branch (claude_capstone_v1) — follows convention? No prefix
# It should warn but not block (non-main branch)
code, out = run_hook(HOOK, {"command": "git push origin claude_capstone_v1"})
check(HOOK, "Push on non-convention branch → exit 0 with warning", code, out,
      expect_exit=0, expect_in="BRANCH NAMING")

# git push with feat/ branch — hook reads actual git branch so we test pass-through logic
# by confirming it doesn't block (exit 0 or just warns)
code, out = run_hook(HOOK, {"command": "git push origin HEAD"})
check(HOOK, "git push origin HEAD → exit 0 (non-blocking)", code, out, expect_exit=0)

# Empty command → pass through
code, out = run_hook(HOOK, {"command": "echo hello"})
check(HOOK, "Non-git command → exit 0", code, out, expect_exit=0)


# ── 3. protected_file_guard.py ────────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  protected_file_guard.py")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

HOOK = ".claude/hooks/protected_file_guard.py"

# Writing to the protected reference YAML → blocked
code, out = run_hook(HOOK, {"file_path": "data/output/product-development-and-pricing.yaml"})
check(HOOK, "Write to protected YAML → exit 2", code, out, expect_exit=2,
      expect_in="PROTECTED FILE")

# Editing the protected reference YAML → blocked
code, out = run_hook(HOOK, {"file_path": "data/output/product-development-and-pricing.yaml"},
                    tool_name="Edit")
check(HOOK, "Edit to protected YAML → exit 2", code, out, expect_exit=2,
      expect_in="PROTECTED FILE")

# Writing to a non-protected output YAML → allowed
code, out = run_hook(HOOK, {"file_path": "data/output/claims.yaml"})
check(HOOK, "Write to non-protected YAML → exit 0", code, out, expect_exit=0)

# Writing to a source file → allowed
code, out = run_hook(HOOK, {"file_path": "src/models.py"})
check(HOOK, "Write to src/models.py → exit 0", code, out, expect_exit=0)

# Writing to an SDLC artifact → allowed
code, out = run_hook(HOOK, {"file_path": "stories/EPMCDMETST-71038/sdlc/requirements.md"})
check(HOOK, "Write to SDLC artifact → exit 0", code, out, expect_exit=0)

# No file path in input → pass through
code, out = run_hook(HOOK, {})
check(HOOK, "No file_path in input → exit 0", code, out, expect_exit=0)


# ── 4. artifact_written.py ────────────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  artifact_written.py")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

HOOK = ".claude/hooks/artifact_written.py"

# Write to requirements.md inside sdlc → reminder printed
code, out = run_hook(HOOK, {"file_path": "stories/EPMCDMETST-71038/sdlc/requirements.md"})
check(HOOK, "Write to requirements.md → HITL reminder printed", code, out,
      expect_exit=0, expect_in="SDLC GATE")

# Write to architecture.md → reminder printed
code, out = run_hook(HOOK, {"file_path": "stories/EPMCDMETST-71038/sdlc/architecture.md"})
check(HOOK, "Write to architecture.md → HITL reminder printed", code, out,
      expect_exit=0, expect_in="SDLC GATE")

# Write to code-review.md → reminder printed
code, out = run_hook(HOOK, {"file_path": "stories/EPMCDMETST-71038/sdlc/code-review.md"})
check(HOOK, "Write to code-review.md → HITL reminder printed", code, out,
      expect_exit=0, expect_in="SDLC GATE")

# Write to a non-SDLC file → no reminder
code, out = run_hook(HOOK, {"file_path": "src/models.py"})
check(HOOK, "Write to src/models.py → no reminder", code, out,
      expect_exit=0, expect_not_in="SDLC GATE")

# Write to a YAML output → no reminder
code, out = run_hook(HOOK, {"file_path": "data/output/claims.yaml"})
check(HOOK, "Write to data/output/claims.yaml → no reminder", code, out,
      expect_exit=0, expect_not_in="SDLC GATE")


# ── 5. coverage_check.py ──────────────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  coverage_check.py")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

HOOK = ".claude/hooks/coverage_check.py"

PYTEST_OUTPUT_PASS = (
    "52 passed in 2.33s\n"
    "Name                 Stmts   Miss  Cover\n"
    "src/__init__.py          0      0   100%\n"
    "src/generator.py        44      2    95%\n"
    "TOTAL                  284     23    92%\n"
)

PYTEST_OUTPUT_FAIL = (
    "52 passed in 2.33s\n"
    "Name                 Stmts   Miss  Cover\n"
    "src/models.py           60     30    50%\n"
    "TOTAL                  284    140    65%\n"
)

# Coverage ≥ 80% → pass message
code, out = run_hook(HOOK, {"command": "python -m pytest --cov=src -q"},
                    tool_result=PYTEST_OUTPUT_PASS)
check(HOOK, "Coverage 92% → OK message", code, out,
      expect_exit=0, expect_in="COVERAGE OK")

# Coverage < 80% → warning message
code, out = run_hook(HOOK, {"command": "python -m pytest --cov=src -q"},
                    tool_result=PYTEST_OUTPUT_FAIL)
check(HOOK, "Coverage 65% → warning message", code, out,
      expect_exit=0, expect_in="COVERAGE BELOW FLOOR")

# Non-pytest command → pass through silently
code, out = run_hook(HOOK, {"command": "git status"}, tool_result="")
check(HOOK, "Non-pytest command → exit 0, no output", code, out,
      expect_exit=0, expect_not_in="COVERAGE")

# Pytest run with no --cov (no coverage data) → pass through
code, out = run_hook(HOOK, {"command": "pytest -q"},
                    tool_result="52 passed in 2.33s")
check(HOOK, "Pytest without --cov → no coverage output", code, out,
      expect_exit=0, expect_not_in="COVERAGE")


# ── 6. stage_summary.py ───────────────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  stage_summary.py")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

HOOK = ".claude/hooks/stage_summary.py"

# Should always print the pipeline state table
code, out = run_hook(HOOK, {})
check(HOOK, "Prints pipeline state table", code, out,
      expect_exit=0, expect_in="SDLC PIPELINE STATE")

# Should show at least one stage status
check(HOOK, "Contains step entries", code, out,
      expect_exit=0, expect_in="Step 1")

# Should show active story if stories/ exists
check(HOOK, "Shows story ID or none label", code, out,
      expect_exit=0, expect_in="EPMCDMETST-71038")


# ── Final summary ─────────────────────────────────────────────────────────

passed = sum(1 for _, _, v in results if v == PASS)
failed = sum(1 for _, _, v in results if v == FAIL)
total  = len(results)

print()
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  HOOK TEST RESULTS:  {passed}/{total} passed", end="")
if failed:
    print(f"  ({failed} failed)")
else:
    print("  — all checks passed ✅")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

if failed:
    print("\nFailed cases:")
    for hook, case, verdict in results:
        if verdict == FAIL:
            hook_name = hook.split("/")[-1]
            print(f"  ❌ {hook_name}: {case}")

sys.exit(1 if failed else 0)
