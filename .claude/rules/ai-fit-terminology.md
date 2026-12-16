# Rule: AI-Fit Terminology

**Applies to:** implementation-engineer, code-reviewer, verification-engineer

## Canonical Terms

| Context | Correct | Forbidden |
|---------|---------|-----------|
| Human-readable fields | `AI agent` | `AI Agent`, `ai-agent`, `automation`, `automated`, `already automated` |
| Snake_case field values | `ai_agent`, `agent_assisted`, `human_led`, `human_only` | `ai-agent`, `automation`, `automated` |

## Requirements

- All YAML content, SDLC artifacts, and agent-generated text must use the canonical terms above
- The `verification-engineer` must run `validate_yaml.py` and confirm zero terminology violations before Stage 7 passes
- The `code-reviewer` must flag any terminology violation as a **HIGH** finding under the Correctness area
- The `implementation-engineer` must use canonical terms in all code comments, docstrings, and generated content
