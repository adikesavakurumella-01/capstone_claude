# Agentic SDLC Pipeline

A Claude-driven SDLC pipeline that takes a User Story from input to merged Pull Request through 8 structured, agent-enforced stages.

## Pipeline Stages

| # | Stage | Agent | Input | Output Artifact |
|---|-------|-------|-------|-----------------|
| 1 | Requirements | `requirements-analyst` | User story (paste / file) | `stories/{id}/sdlc/requirements.md` |
| 2 | Architecture | `system-architect` | `requirements.md` | `stories/{id}/sdlc/architecture.md` |
| 3 | Design Review | `design-reviewer` | `architecture.md` | `stories/{id}/sdlc/design-review.md` |
| 4 | Implementation Planning | `implementation-planner` | `architecture.md` + `design-review.md` | `stories/{id}/sdlc/impl-plan.md` |
| 5 | Implementation | `implementation-engineer` | `impl-plan.md` | Source code commits |
| 6 | Code Review | `code-reviewer` | Source code + `requirements.md` | `stories/{id}/sdlc/code-review.md` |
| 7 | Verify | `verification-engineer` | Source code + `requirements.md` | `stories/{id}/sdlc/verification-report.md` |
| 8 | PR | `pr-engineer` | All SDLC artifacts | PR + `stories/{id}/sdlc/CHANGELOG.md` |

## Directory Structure

Each user story lives in its own isolated folder under `stories/`:

```
stories/
└── {story-id}/                    ← Jira ticket ID or kebab-case slug
    ├── sdlc/
    │   ├── requirements.md        # Stage 1 — functional + NFR + acceptance criteria
    │   ├── architecture.md        # Stage 2 — Mermaid diagrams, tech stack, data flow
    │   ├── design-review.md       # Stage 3 — findings, risks, agreed decisions
    │   ├── impl-plan.md           # Stage 4 — dependency-ordered task list with checkboxes
    │   ├── code-review.md         # Stage 6 — 7-area review checklist and findings
    │   ├── verification-report.md # Stage 7 — test results, coverage, requirements matrix
    │   └── CHANGELOG.md           # Stage 8 — Conventional Commits changelog
    └── tests/                     ← Tests written specifically for this story
        ├── conftest.py
        └── test_*.py
```

**Story ID convention**: Use the Jira/ticket ID when present (e.g. `EPMCDMETST-71038`).
If no ticket ID exists, use a kebab-case slug (e.g. `lh-process-library`).

**Active story convention**: When an agent needs to locate the current story's artifacts:
1. Glob `stories/*/sdlc/requirements.md`
2. Pick the most recently modified result
3. Extract the story ID from the path (the `*` segment)

Source code (`src/`, pipeline scripts, `data/`) is shared across all stories.

## Conventions

### Commit Messages — Conventional Commits
```
feat(scope): short description        ← new feature
fix(scope): short description         ← bug fix
docs(scope): short description        ← documentation / SDLC artifacts
test(scope): short description        ← tests
chore(scope): short description       ← tooling, config, pipeline state
refactor(scope): short description    ← code restructure
```

Scope examples: `requirements`, `architecture`, `design`, `impl`, `tests`, `ci`, `review`

### HITL (Human-in-the-Loop) Approval Gate

Every stage ends with a mandatory approval prompt before commit. Claude must display:

```
─────────────────────────────────────────────────────
✅  Stage N — [STAGE NAME] complete
📄  Artifact: stories/{story-id}/sdlc/<artifact>.md
─────────────────────────────────────────────────────
Approve and proceed to Stage N+1? [y/N]:
─────────────────────────────────────────────────────
```

Claude must NOT commit or proceed until the human types `y` or `yes`.

### Hard Gates

**Stage 3 → 4 (Design Review gate):**
All findings in `design-review.md` with severity CRITICAL or HIGH must be marked
`[RESOLVED]` before Stage 4 begins. If any remain `[OPEN]`, the pipeline halts.

**Stage 6 → 7 (Code Review gate):**
All Correctness and Security findings in `code-review.md` must be marked
`[RESOLVED]` before Stage 7 begins. MEDIUM/LOW items may be deferred as tech debt.

### Tech Stack
- **Python**: `pytest`, `pyproject.toml` / `requirements.txt`
- **Node.js / TypeScript**: `jest` / `vitest`, `package.json`
- Both are supported; test framework is auto-detected from repository structure.

### Diagram Format
All component and data-flow diagrams must be **Mermaid.js** code blocks embedded in Markdown — never standalone SVG or HTML files. This keeps diagrams diff-able and version-controlled.

### Input Sources (Stage 1)
- **Primary**: User pastes the User Story directly into the conversation.
- **File**: User provides a path to `.md`, `.txt`, or exported Confluence/JIRA markdown.
- **REST API** (future extension): JIRA / Confluence REST API with authenticated credentials.

## Rules

### Rule 1 — Python Coding Standards
Applies to all agents that write, review, or verify Python code:
- Type hints required on all function signatures (parameters and return types)
- No hardcoded credentials, tokens, or secrets — use environment variables
- Handle errors only at system boundaries (user input, file I/O, external API calls) — never deep inside internal logic
- No dead code; no speculative features, abstractions, or error handlers beyond what `requirements.md` or `impl-plan.md` explicitly requires
- Each function does one thing; no multi-purpose helpers
- No commented-out code

### Rule 2 — Branch Naming Convention
Every story or change must be on a named branch before Stage 1 begins:
```
feat/{story-id}    ← new story work     e.g. feat/EPMCDMETST-99999
fix/{story-id}     ← bug fix on a story e.g. fix/EPMCDMETST-71038
chore/{topic}      ← pipeline / tooling e.g. chore/per-story-folders
```
The `requirements-analyst` must confirm the current branch name at startup and prompt the human to switch if it does not follow this convention.

### Rule 3 — Test Coverage Floor
Stage 7 is **blocked** — not warned — if overall pytest coverage is below **80%**.
- The `verification-engineer` must report coverage as `FAIL` (not a warning) and generate missing tests before showing the approval prompt.
- Coverage is measured with `--cov=src` across the full `src/` directory.
- Per-module coverage below 70% must be called out individually in `verification-report.md`.

### Rule 4 — Protected Files
The following files must **never** be overwritten, deleted, or modified by any agent, even if explicitly asked:
- `data/output/product-development-and-pricing.yaml` — reference YAML, immutable
- Any file in `data/output/` that was not produced in the **current** pipeline run
If an agent receives an instruction that would violate this rule, it must refuse and explain why.

### Rule 5 — No Speculation
No feature, abstraction, helper, or error handler may be added that is not explicitly required by `requirements.md` or a task in `impl-plan.md`:
- The `implementation-engineer` must not add "nice to have" logic beyond the task scope
- The `code-reviewer` must flag any speculative addition as a **MEDIUM** finding under the DRY / Code Clarity area
- Three similar lines is better than a premature abstraction

### Rule 6 — AI-Fit Terminology
In all YAML content, SDLC artifacts, and agent-generated text:
- **Use:** `AI agent` (human-readable fields), `ai_agent` / `agent_assisted` / `human_led` / `human_only` (snake_case field values)
- **Never use:** `automation`, `automated`, `already automated`, `AI Agent` (capital A), `ai-agent` (hyphenated)
- The `verification-engineer` must run `validate_yaml.py` and confirm zero terminology violations before Stage 7 passes

### Rule 7 — Agent Response Style
All agents must be terse. Verbose output wastes context and slows the pipeline:
- No preamble before tool calls — act, then report
- State results and decisions directly; one sentence per status update
- Never summarise what you just did — the git diff and artifact content speak for themselves
- Ask clarifying questions only when genuinely blocked; never ask about things inferrable from context

## Skills

Project-specific skills live in `.claude/skills/`. Invoke them with the `/` prefix.

| Skill | Command | When to use |
|-------|---------|-------------|
| `new-story` | `/new-story` | **Before Stage 1** — validates branch name, creates `stories/{id}/sdlc/` and `stories/{id}/tests/`, displays conventions checklist |
| `pipeline-health` | `/pipeline-health` | **Before Stage 8** — runs pytest, `validate_yaml.py`, checks all SDLC artifacts are committed and hard gates are cleared |
| `lh-yaml-audit` | `/lh-yaml-audit` | **Any time** — audits all `data/output/*.yaml` for ai_fit coverage, terminology violations, and schema drift vs the reference file |

## Starting the Pipeline

**Fresh start (Stage 1):**
```
/requirements-analyst
```
Paste your User Story or provide a file path when prompted.

**Resume from any stage:**
```
/system-architect           # Stage 2
/design-reviewer            # Stage 3
/implementation-planner     # Stage 4
/implementation-engineer    # Stage 5
/code-reviewer              # Stage 6
/verification-engineer      # Stage 7
/pr-engineer                # Stage 8
```

**Check pipeline state:**
```
/sdlc-orchestrator
```
