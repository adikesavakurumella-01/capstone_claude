# Rule: Protected Files

**Applies to:** all agents

## Protected Paths

The following files must **never** be overwritten, deleted, or modified by any agent, even if explicitly asked:

- `data/output/product-development-and-pricing.yaml` — reference YAML, immutable
- Any file in `data/output/` that was not produced in the **current** pipeline run

## Requirements

- If an agent receives an instruction that would modify a protected file, it must refuse and explain why
- The `generator.py` PROTECTED_FILES constant enforces this in code — agents must not bypass it
- Before writing any file to `data/output/`, confirm it is a new file produced by the current run, not an existing one
