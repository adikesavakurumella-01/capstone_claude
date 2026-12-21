```markdown
# EPIC EPMCDMETST-81159 – Enhance SDLC Pipeline Usability and Auditability

This Epic delivers REST API endpoints, persistent run history, a web UI, duplicate-ID detection, and improved test coverage to address usability, accessibility, auditability, and reliability gaps in the SDLC pipeline.

---

## Context

- **Repository:** adikesavakurumella-01/capstone_claude
- **Base branch:** claude_capstone_v1
- **Work branch:** feat/EPMCDMETST-81159 (this file lives here)

---

## Stories

| Label | Jira Key         | Title                                         |
|-------|------------------|-----------------------------------------------|
| S1    | EPMCDMETST-81160 | Add FastAPI Endpoints for Pipeline Operations |
| S2    | EPMCDMETST-81161 | Implement SQLite Run History for Pipeline Auditing |
| S3    | EPMCDMETST-81162 | Create Web UI for Pipeline Interaction        |
| S4    | EPMCDMETST-81163 | Add Duplicate-ID Detection to Pipeline        |
| S6    | EPMCDMETST-81164 | Bring src/lh_extractor.py Under Test Coverage |

**EPMCDMETST-81160**
- Given a user with FastAPI access, when they upload a .docx, then it is accepted and stored.
- Given a stored .docx, when the user triggers the pipeline, then the pipeline runs and processes it.
- Given a completed run, when the user requests results, then results are returned in the expected format.

**EPMCDMETST-81161**
- Given a pipeline execution, when it completes, then run details are recorded in SQLite.
- Given a user request, when querying run history, then the system returns a list of past runs with metadata.

**EPMCDMETST-81162**
- Given a user on the web UI, when uploading a .docx, then the file is accepted and processed.
- Given completed runs, when viewing the run list, then the UI displays all runs with status and metadata.
- Given a validation report or YAML, when requested, then the UI provides access to the artifact.

**EPMCDMETST-81163**
- Given a run with duplicate IDs, when detected, then the system flags duplicates and blocks output.
- Given unique IDs, when the pipeline completes, then output is generated without ID duplication errors.

**EPMCDMETST-81164**
- Given src/lh_extractor.py, when tests run, then coverage includes this module.
- Given code changes, when tests run, then coverage for src/lh_extractor.py remains above threshold.

---

## Implementation Constraints

- Follow CLAUDE.md and all .claude/rules/ files.
- All tests: stories/EPMCDMETST-81159/tests/
- Web UI: FastAPI + Jinja2; DB: SQLite (sqlite3).
- Add new dependencies to requirements.txt and pyproject.toml.
- Add scripts/build.sh if needed.
- Never modify or delete existing files in data/output/.
- Never push to main or master.
- Commits must follow .claude/hooks/commit_validate.py and include the Jira key.
- Maintain total coverage ≥ 80%.

---

## Related Files on This Branch

- stories/EPMCDMETST-81159/sdlc/impl-plan.md
- stories/EPMCDMETST-81159/sdlc/enhancements.md (this file)
- stories/EPMCDMETST-81159/sdlc/architecture.md
- stories/EPMCDMETST-81159/sdlc/hld.md
- stories/EPMCDMETST-81159/sdlc/lld.md
- stories/EPMCDMETST-81159/sdlc/wireframes.html

---

## How to Use with Claude Code

1. `git fetch origin`
2. `git checkout feat/EPMCDMETST-81159`
3. `codemie-claude`
4. Paste:  
   Read stories/EPMCDMETST-81159/sdlc/enhancements.md, impl-plan.md and the design files in the same folder. Implement the stories in the order given in the plan, one commit per story with its Jira key, follow CLAUDE.md and .claude/rules/, run the tests, and push to this branch so the open draft PR updates.
```
