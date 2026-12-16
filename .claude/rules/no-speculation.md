# Rule: No Speculation

**Applies to:** implementation-engineer, code-reviewer

## Requirements

No feature, abstraction, helper function, or error handler may be added that is not explicitly required by `requirements.md` or a task in `impl-plan.md`:

- Do not add "nice to have" logic, future-proofing, or defensive code beyond what the task scope states
- Do not extract shared helpers unless duplication is called out in a specific task
- Do not add configuration options, flags, or parameters not referenced in requirements
- Three similar lines is better than a premature abstraction

## Enforcement

- `implementation-engineer`: scope every task strictly to what `impl-plan.md` describes
- `code-reviewer`: flag any speculative addition as a **MEDIUM** finding under the DRY / Code Clarity area with the label `[SPECULATION]`
