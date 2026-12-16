# Rule: Test Coverage Floor

**Applies to:** verification-engineer

## Requirements

- Stage 7 is **blocked** — not warned — if overall pytest coverage is below **80%**
- The `verification-engineer` must report coverage as `FAIL` (not a warning) and generate missing tests before showing the Stage 7 approval prompt
- Coverage is measured with `--cov=src` across the full `src/` directory
- Per-module coverage below **70%** must be called out individually in `verification-report.md`
- If coverage is below 80%, the agent must generate the missing tests, re-run the suite, and confirm coverage is met before presenting the HITL approval prompt

## Reporting Format

```
| Module            | Coverage | Status  |
|-------------------|----------|---------|
| src/models.py     | 95%      | ✅ PASS |
| src/validator.py  | 68%      | ❌ FAIL |
| TOTAL             | 92%      | ✅ PASS |
```
