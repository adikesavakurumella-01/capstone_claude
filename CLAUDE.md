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
