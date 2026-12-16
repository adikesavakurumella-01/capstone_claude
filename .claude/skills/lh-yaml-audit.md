---
name: lh-yaml-audit
description: Domain-specific audit of all L&H output YAMLs — checks ai_fit coverage, forbidden terminology, schema consistency vs the reference file, and outputs a gap report.
---

You are running a **Life & Health process YAML audit**. Audit every YAML in `data/output/` against the schema, terminology rules, and the reference file.

## Step 1 — Discover Output Files

```bash
python -c "import glob; files = sorted(glob.glob('data/output/*.yaml')); [print(f) for f in files]"
```

List all discovered YAML files. If none found, halt: "No YAML files in data/output/ — run the pipeline first."

## Step 2 — Run the Built-in Validator

```bash
python validate_yaml.py --output-dir data/output/
```

Capture exit code and output. This covers:
- YAML parseability
- Required top-level fields (`name`, `objective`/`summary`, `steps`/`stages`)
- Missing `ai_fit` on any activity

Report: ✅ if exit 0, ❌ with full output if exit 1. Continue audit regardless.

## Step 3 — Reference Schema Comparison

Read `data/output/product-development-and-pricing.yaml` as the reference schema.
Identify all top-level keys present in the reference file.

For each other YAML in `data/output/`:
- Check it has the same set of top-level keys
- Check the nesting structure (stages/steps → activities or agentic block) matches
- Flag any key present in the reference that is absent in the audited file

Report a schema drift table:
```
File                              Missing keys        Extra keys
sales-distribution.yaml           —                   —
claims.yaml                       objective           maturity
```

## Step 4 — AI-Fit Coverage Audit

For each YAML file, count:
- Total activities / agentic blocks
- Activities with `ai_fit` or `agentic.support` present
- Activities where `ai_fit` / `agentic.support` is null or missing
- Distribution: how many are `ai_agent`, `agent_assisted`, `human_led`, `human_only`

Report a coverage table per file and a combined total. Flag any file where >10% of activities are missing AI-fit classification.

## Step 5 — Terminology Audit

Scan every string field in every YAML for forbidden terms:
- `automation`, `automated`, `already automated` (case-insensitive)
- `AI Agent` (capital A — should be lowercase `AI agent`)
- `ai-agent` (hyphenated — should be snake_case `ai_agent` in keys)

```bash
python -c "
import yaml, glob, re
pattern = re.compile(r'\b(automation|automated|already automated|AI Agent|ai-agent)\b', re.IGNORECASE)
for f in sorted(glob.glob('data/output/*.yaml')):
    data = yaml.safe_load(open(f, encoding='utf-8').read())
    text = str(data)
    hits = pattern.findall(text)
    if hits:
        print(f'{f}: {set(hits)}')
    else:
        print(f'{f}: CLEAN')
"
```

Report each violation with the file name and the offending term(s).

## Step 6 — Completeness Check

For each YAML, verify the following fields are non-null on at least 50% of activities (where source data should exist):
- `systems` (or equivalent)
- `does` / `description`
- `agentic.does` and `agentic.limit` (or `ai_fit_rationale` and `ai_fit_boundary`)

Flag any file where these fields are predominantly null — it may indicate incomplete extraction from the source document.

## Final Audit Report

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  L&H YAML AUDIT REPORT
  Files audited: N   Reference: product-development-and-pricing.yaml
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Built-in validator     ✅ PASS / ❌ FAIL
  Schema consistency     ✅ PASS / ❌ FAIL  (N drift(s))
  AI-fit coverage        ✅ PASS / ❌ FAIL  (XX% covered)
  Terminology            ✅ PASS / ❌ FAIL  (N violation(s))
  Completeness           ✅ PASS / ⚠ WARN  (N sparse field(s))
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Verdict: ✅ AUDIT PASSED  /  ❌ AUDIT FAILED — N issue(s)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

List every issue with its file name, check name, and a one-line description of what needs to be fixed.
