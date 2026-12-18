```markdown
# Pipeline Usability and Quality Enhancements (EPMCDMETST-81134)

This Epic delivers web/API interfaces, persistent run history, duplicate-ID detection, and improved test coverage for the insurance pipeline.

## Context

- Repository: adikesavakurumella-01/capstone_claude
- Base branch: claude_capstone_v1
- Work branch: feat/EPMCDMETST-81134 (this file lives here)

## Stories

| Label | Jira Key           | Title                                         |
|-------|--------------------|-----------------------------------------------|
| S1    | EPMCDMETST-81135   | Add FastAPI endpoints for pipeline operations |
| S2    | EPMCDMETST-81136   | Implement SQLite run history                  |
| S3    | EPMCDMETST-81137   | Develop Web UI for pipeline interaction       |
| S4    | EPMCDMETST-81138   | Add duplicate-ID detection to YAML validation |
| S6    | EPMCDMETST-81139   | Bring src/lh_extractor.py under test coverage |

**EPMCDMETST-81135 (S1)**
- Given a running FastAPI server, When a user uploads a .docx file via an endpoint, Then the file is accepted and stored.
- Given a valid uploaded .docx, When a user triggers the pipeline via an endpoint, Then the pipeline runs and results are generated.
- Given a completed pipeline run, When a user requests results via an endpoint, Then the results are returned in a structured format.

**EPMCDMETST-81136 (S2)**
- Given a pipeline execution, When the run completes, Then the run details are stored in SQLite.
- Given multiple pipeline runs, When a user queries run history, Then all relevant runs are listed with timestamps and statuses.
- Given a stored run, When a user requests details, Then the run's parameters and results are retrievable.

**EPMCDMETST-81137 (S3)**
- Given a user accesses the web UI, When they upload a .docx, Then the file is accepted and processed.
- Given completed pipeline runs, When a user views the UI, Then runs are listed with status and timestamps.
- Given a validation report or YAML output, When a user requests download, Then the file is provided.

**EPMCDMETST-81138 (S4)**
- Given a set of YAML files, When the validator runs, Then any duplicate IDs are detected and reported.
- Given a YAML file with unique IDs, When validated, Then no duplicate-ID errors are reported.
- Given a YAML file with duplicate IDs, When validated, Then the error is flagged in the validation report.

**EPMCDMETST-81139 (S6)**
- Given the test suite, When src/lh_extractor.py is included, Then coverage reports reflect its coverage.
- Given src/lh_extractor.py, When tests are written, Then key functions and logic are covered.
- Given coverage thresholds, When tests are run, Then src/lh_extractor.py meets minimum coverage requirements.

## Implementation Constraints

- Follow CLAUDE.md and all .claude/rules/
- Tests: stories/EPMCDMETST-81134/tests/
- Web UI: FastAPI + Jinja2; DB: SQLite via sqlite3
- Add dependencies to requirements.txt and pyproject.toml
- Add scripts/build.sh
- Never modify/delete files in data/output/
- Never push to main/master
- Commits: follow .claude/hooks/commit_validate.py, include Jira key
- Maintain ≥80% test coverage

## Related Files on this Branch

- stories/EPMCDMETST-81134/sdlc/impl-plan.md
- stories/EPMCDMETST-81134/sdlc/architecture.md
- stories/EPMCDMETST-81134/sdlc/hld.md
- stories/EPMCDMETST-81134/sdlc/lld.md
- stories/EPMCDMETST-81134/sdlc/wireframes.html

## How to Use with Claude Code

1. `git fetch origin`
2. `git checkout feat/EPMCDMETST-81134`
3. `codemie-claude`
4. Paste:  
   Read stories/EPMCDMETST-81134/sdlc/enhancements.md, impl-plan.md and the design files in the same folder. Implement the stories in the order given in the plan, one commit per story with its Jira key, follow CLAUDE.md and .claude/rules/, run the tests, and push to this branch so the open draft PR updates.
```
