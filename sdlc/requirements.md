# Requirements

## User Story

> **[EPMCDMETST-71038] Build Life & Health insurance process library with agentic opportunity mapping**
>
> **Purpose:** Build a business-facing Life & Health insurance process library using the Life & Health
> value-chain material supplied by Vipul. The goal is to add multiple detailed processes using the same
> level of detail and structure as the existing "Product development & pricing — concept to launch"
> reference example.
>
> **Business value:** The process library will combine intelligence about markets, insurers, strategy,
> challenges and opportunities with detailed understanding of insurer operations. This will support more
> credible Client Partner conversations and agentic ideation.

---

## Actors

| Actor | Role |
|-------|------|
| Client Partner | Primary consumer — uses the process library for client conversations and agentic ideation |
| Developer / AI Agent | Authors and structures YAML process content from source materials |
| Yuda Gu (Product Owner) | Story reporter; defines acceptance criteria and priorities |
| Vipul | Provided the source Life & Health value-chain material |
| Brice | Responsible for UI branch (separate, out of scope here) |
| Chase | Responsible for knowledge graph content integration (out of scope here) |

---

## Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Build at least one detailed process YAML for **each** of the four value-chain areas: Sales & Distribution, New Business & Underwriting, Policy Issuance & Servicing, and Claims | Must Have |
| FR-02 | Each YAML file must follow the **exact structural pattern** of `product-development-and-pricing.yaml` — same hierarchy (process → steps → activities) and same top-level field names | Must Have |
| FR-03 | Each activity must capture the following fields where present in the source: stakeholder/responsibilities, systems, decisions, inputs/outputs, key controls/gates | Must Have |
| FR-04 | Each step and activity must carry **exactly one** AI-fit classification: `AI agent`, `Agent-assisted`, `Human-led`, or `Human-only` — accompanied by a short rationale and a boundary statement | Must Have |
| FR-05 | Use `"AI agent"` terminology consistently throughout all YAML content; labels `"automation"`, `"automated"`, and `"already automated"` must not appear | Must Have |
| FR-06 | The existing `product-development-and-pricing.yaml` must be **retained unchanged** and positioned as the first entry in the Life & Health Insurance Value Chain collection | Must Have |
| FR-07 | All output YAML files must be version-controlled in git and pass structural validation (see FR-08) | Must Have |
| FR-08 | A Python validation script (`validate_yaml.py`) must verify that all output YAMLs: (a) are parseable, (b) have required top-level fields, (c) have no step/activity missing AI-fit classification | Should Have |

---

## Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-01 | Structural Consistency | All process YAMLs use identical top-level sections and field names, mirroring `product-development-and-pricing.yaml` exactly — no schema drift across files |
| NFR-02 | Completeness | No step or activity may be delivered without an AI-fit classification; `null` is acceptable for content fields but not for AI-fit |
| NFR-03 | Traceability | Labels and terminology in output YAMLs align with the source value-chain document structure; section names must be traceable to source headings |
| NFR-04 | Validity | All YAML files must pass `yaml.safe_load()` without error |
| NFR-05 | Maintainability | YAML schema must support future addition of new processes and areas without structural changes to existing files |
| NFR-06 | Terminology Safety | "AI agent" (not "AI Agent", "ai_agent", or "automation") is the canonical term in all human-readable fields; snake_case keys use `ai_agent`, `agent_assisted`, `human_led`, `human_only` |

---

## Acceptance Criteria

### FR-01: Process library coverage
```gherkin
Given the Life & Health value-chain source document
When the story is completed
Then the process library includes at least one detailed process for each of:
  - Sales & Distribution
  - New Business & Underwriting
  - Policy Issuance & Servicing
  - Claims
```

### FR-02: YAML structural consistency
```gherkin
Given the reference file product-development-and-pricing.yaml
When new Life & Health processes are authored
Then each new YAML follows the same structural hierarchy (process → steps → activities)
And each new YAML uses the same top-level section names as the reference file
And all files are delivered as version-controlled YAML in the repository
```

### FR-03: Required content fields captured
```gherkin
Given an activity in any authored process
When the activity content is written
Then the activity includes — where data exists in the source document — fields for:
  stakeholders/responsibilities, systems, decisions, inputs/outputs, and key controls/gates
And any field with no source data is set to null (never omitted from the schema)
```

### FR-04: AI-fit classification per step/activity
```gherkin
Given each step and activity in the authored processes
When the process YAML is reviewed
Then each step/activity has exactly one AI-fit classification:
  - ai_agent        — AI agent does this stage at least as well as a human
  - agent_assisted  — AI agent does the work; a person decides
  - human_led       — person owns it; AI agent prepares and checks
  - human_only      — no AI agent output stands here, for a stated reason
And each classification includes a short rationale (1-2 sentences)
And a boundary statement describing what the AI does vs what the human does
  (or why AI is excluded in the case of human_only)
```

### FR-05: Terminology consistency
```gherkin
Given any authored YAML file
When all human-readable string fields are reviewed
Then the term "AI agent" (or snake_case equivalents) is used consistently
And the terms "automation", "automated", "already automated" do not appear anywhere
```

### FR-06: Reference process retained
```gherkin
Given the existing product-development-and-pricing.yaml
When the full process library is assembled
Then the file content is byte-for-byte unchanged
And it appears as the first item in the value chain collection ordering
```

### FR-07 / FR-08: YAML validity and completeness gate
```gherkin
Given the set of all authored YAML files
When validate_yaml.py is executed
Then:
  a) All files parse without error (yaml.safe_load raises no exception)
  b) Each process has: name, objective/description, and at least one step with at least one activity
  c) No step or activity is missing its ai_fit field
And the script exits with code 0 on full pass, code 1 on any failure
```

---

## Out of Scope

- UI changes — handled in a separate branch by Brice; no frontend work in this story
- Knowledge graph integration — content merge by Chase after UI branch is pulled
- P&C (Property & Casualty) process library — separate story, lower priority, follow-on work
- API or service layer — deliverable is static YAML files only
- Performance / latency requirements — no runtime service involved

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|----|-----------|-----------------|
| A1 | **[BLOCKER]** Source attachments (`Life & Health Insurance Value Chain.docx` and `product-development-and-pricing.yaml`) will be added to the workspace before Stage 5 (Implementation) begins | Cannot author process content without source material |
| A2 | Minimum deliverable = 1 process per area (4 YAMLs total); full value-chain coverage is stretch scope | Scope may expand if stakeholder expects full coverage |
| A3 | Fields absent from source document are set to `null` in YAML, not omitted — preserves schema consistency | Schema inconsistency across files if not enforced |
| A4 | AI-fit classification is determined by the developer/agent based on activity description; source document informs but does not mandate classification | Misalignment with stakeholder expectations if source has explicit classifications |
| A5 | "AI agent" is the canonical human-readable term per 09/04 meeting; snake_case field values use `ai_agent`, `agent_assisted`, `human_led`, `human_only` | Terminology inconsistency across the library |
