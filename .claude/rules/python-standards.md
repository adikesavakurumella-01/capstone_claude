# Rule: Python Coding Standards

**Applies to:** implementation-engineer, code-reviewer

## Requirements

- Type hints required on all function signatures (parameters and return types)
- No hardcoded credentials, tokens, or secrets — use environment variables
- Handle errors only at system boundaries (user input, file I/O, external API calls) — never deep inside internal logic
- No dead code; no speculative features, abstractions, or error handlers beyond what `requirements.md` or `impl-plan.md` explicitly requires
- Each function does one thing; no multi-purpose helpers
- No commented-out code
- PEP 8 formatting throughout
- Docstrings only where the purpose is non-obvious from the name

## Enforcement

- `implementation-engineer`: apply these standards when writing code
- `code-reviewer`: flag any violation as a finding; hardcoded secrets = CRITICAL, others = MEDIUM
