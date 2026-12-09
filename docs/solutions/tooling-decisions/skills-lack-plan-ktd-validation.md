---
title: "Skills lacked plan KTD specification validation"
date: 2026-07-03
category: docs/solutions/tooling-decisions
module: skills/ts-verify-implementation, skills/ts-work, skills/load-plan, skills/ts-pr-fix-findings
problem_type: tooling_decision
component: development_workflow
severity: medium
applies_when:
  - Skills need to validate implementations against plan KTD specifications
  - Plan documents contain KTDs that must be cross-referenced during implementation
  - No centralized mechanism exists to extract, locate, or verify KTDs from plan files
tags:
  - ktd-validation
  - plan-verification
  - tooling
  - skills-infrastructure
---

# Skills lacked plan KTD specification validation

## Context

Skills that verify or implement feature branches had no mechanism to cross-reference their work against Key Technical Decisions (KTDs) in the plan document, meaning literal specifications (regex patterns, code snippets, exact strings) and behavioral constraints were never validated against the actual implementation.

## Guidance

The fix introduced five components that together close the KTD verification gap:

### 1. Centralized plan discovery (`skills/load-plan/`)

A new `load-plan` skill with three-tier discovery: explicit path, PR body scanning, and branch-name keyword extraction. Supports both interactive and non-interactive modes via `--non-interactive`, making it safe for agent use.

```
# Interactive
/load-plan

# Agent mode
/load-plan --non-interactive

# Explicit path (Example only. Actual path may not exist)
/load-plan plan:docs/plans/2026-07-02-004-fix-plan.md
```

Discovery priority: explicit path > PR body (`gh pr view`) > branch name extraction (`scripts/locate-plan.py`).

### 2. Non-interactive plan discovery (`scripts/locate-plan.py`)

Extracts keywords from the current git branch name (stripping prefixes like `feature/`, `fix/` and ticket numbers), then scores plan filenames in `docs/plans/` by keyword overlap. Returns JSON with `path` and `error` fields -- never prompts the user.

### 3. KTD extraction (`scripts/extract-ktds.py`)

*Superseded 2026-12-07 by `docs/plans/2026-12-07-001-fix-ktd-contract-plan.md`: the bold `KTD-N` entry forms with `[literal]`/`[behavioral]` type markers described below are retired — no legacy parsing exists.*

Parses the "Key Technical Decisions" section from a plan markdown file. Every KTD is an H3 heading — `### KTDn. Title` — inside the section (entry contract owned by `skills/ts-plan/references/plan-sections.md`). The extractor collects each heading-form KTD with its id, title, spec (the whole body under the heading), and referenced files. Non-heading-form KTD content in the section is never parsed and never extracted: each such span produces a stderr warning and an entry in the JSON `warnings` array. A validation script (`scripts/validate-ktd-format.py`) enforces the contract at plan-mutation sites, with a conversion fallback that rewrites non-conforming entries into heading form before the surface proceeds.

### 4. Deterministic literal verification (`scripts/verify-ktd-literal.py`)

*Superseded 2026-12-09 by the #135 removal ruling, recorded in `docs/plans/2026-12-09-001-refactor-remove-ktd-verification-lanes-plan.md`: the deterministic literal-verification script and its normalization policy described below are deleted — every KTD is verified by subagent judgment against `docs/solutions/ktd-verification-criteria.md`.*

Compares a literal KTD spec against a target file using normalization rules from `docs/solutions/ktd-normalization-policy.md`:

- Strip leading/trailing whitespace and per-line trailing whitespace
- Preserve relative indentation within multi-line snippets
- Normalize ANSI-C quoting (`$'...'`) to double-quote equivalents
- Strip inline code backticks (markdown formatting)
- Single-newline normalization for multi-line comparisons

Returns JSON with `match: true/false`, the normalized spec, and a unified diff on mismatch. Exit code 0 for match, 1 for mismatch, 2 for error.

### 5. Skill enhancements

*Superseded 2026-12-07 by `docs/plans/2026-12-07-001-fix-ktd-contract-plan.md`: the literal/behavioral lanes below are retired — the extractor emits no `type` field and every KTD is verified by reviewer/subagent judgment.*

**`ts-verify-implementation`**: After reading the plan, calls `extract-ktds.py` to get the KTD list. Every KTD is verified by subagent judgment against the criteria in `docs/solutions/ktd-verification-criteria.md`; extractor warnings are treated as signal, never silently skipped.

**`ts-pr-fix-findings`**: Calls `/load-plan --non-interactive` to load the plan, extracts KTDs, and cross-references each reviewer finding against KTD specifications. Detects KTD conflicts (reviewer request contradicts a KTD) and scope violations (proposed fix breaks an architectural decision).

**`ts-work`**: Calls `extract-ktds.py` after reading the plan. Inlines KTD spec text into each Implementation Unit's context so implementers see the exact constraint.

## Why This Matters

The root cause was a missing integration layer between plan documents and skill execution. Plans specified KTDs, but skills never consumed them programmatically. The solution addresses this at three levels:

1. **Discovery** -- `load-plan` provides a single entry point for plan context, eliminating duplicated discovery logic and making plan loading reliable in agent mode.

2. **Extraction** -- `extract-ktds.py` converts plan prose into structured KTD objects that skills can programmatically process, reporting non-heading-form content as warnings instead of parsing it.

3. **Verification** -- every KTD is verified by reviewer/subagent judgment against the structured criteria in `ktd-verification-criteria.md`.

Verifier judgment must look past trivial formatting differences (whitespace, quoting style, markdown backticks) — false mismatches erode trust in the verification system.

## When to Apply

- Skills need to validate implementations against plan KTD specifications
- Plan documents contain KTDs that must be cross-referenced during implementation
- No centralized mechanism exists to extract, locate, or verify KTDs from plan files

## Examples

### Before: No KTD verification

```python
# ts-verify-implementation only checked general correctness
# Never verified that KTD specs appeared in implementation
subagent_prompt = "Verify the implementation matches the plan..."
```

### After: KTD-aware verification

```python
# Extract KTDs from plan
ktds = subprocess.run(["python3", "scripts/extract-ktds.py", plan_path])

# Every KTD is verified by subagent judgment;
# extractor warnings are surfaced, never silently skipped
for ktd in ktds:
    subagent_context.append((ktd["id"], ktd["title"], ktd["spec"]))
```

### Load-plan usage

```bash
# Agent mode (non-interactive)
/load-plan --non-interactive

# With explicit path (Example only. Actual path may not exist)
/load-plan plan:docs/plans/2026-07-02-004-fix-plan.md
```

## Related

- [KTD Verification Criteria](../ktd-verification-criteria.md) — Companion document defining KTD verification criteria
- [Script Security Standards](../../standards/script-security-standards.md) — Shell script security standards
- Plan: Fix review skills plan validation (removed from `docs/plans/` in ad3b560; git history) — parent plan that produced this fix
- Prior hardening plan (removed from `docs/plans/` in ad3b560; git history) — plan whose incomplete execution demonstrated the drift problem
