---
title: "Plans Index"
description: "Index of documentation in docs/plans/."
status: active
version: "1.0"
created: 2026-07-08
last-updated: 2026-12-10
owner: wave-2-dispatch-index-automation
dependencies: []
tags: [index]
---

# Plans Index

Index of documentation in docs/plans/.

Paths below are relative to this index's directory. On Claude Code marketplace installs, resolve them through ${CLAUDE_PLUGIN_ROOT}/<repo-relative-path>; on other platforms, resolve from the loaded skill directory or the taegosts-skills checkout.

| Link | Description |
|------|-------------|
| [2026-11-24-001-fix-doc-review-gloss-dentry-plan.md](./2026-11-24-001-fix-doc-review-gloss-dentry-plan.md) | Close the two ts-doc-review failings filed from a real plan-review run: plan-item IDs reaching the user unglossed (#227), and plan edits landing without D-entries so decision rationale survives onl... |
| [2026-11-25-001-fix-ts-plan-justification-gate-plan.md](./2026-11-25-001-fix-ts-plan-justification-gate-plan.md) | Add a gate to `ts-plan` (Phase 0.4 entry): when the invocation carries no rationale source, ask the user for the justification via the Interaction Method instead of fabricating one. Downstream surf... |
| [2026-11-26-001-fix-plan-section-order-gloss-audit-plan.md](./2026-11-26-001-fix-plan-section-order-gloss-audit-plan.md) | Implement issues #234 and #233 together. #234 (section order): plan documents render Scope Boundaries, Risks & Dependencies, Open Questions, and Assumptions immediately after Key Technical Decision... |
| [2026-12-04-001-fix-doc-review-read-enforcement-plan.md](./2026-12-04-001-fix-doc-review-read-enforcement-plan.md) | Make the reference reads that ts-doc-review and ts-plan prescribe mechanically enforceable instead of prose-only: a disk-state-armed AskUserQuestion gate declared in each skill's SKILL.md frontmatt... |
| [2026-12-07-001-fix-ktd-contract-plan.md](./2026-12-07-001-fix-ktd-contract-plan.md) | Implements the authoring-side half of the #135 decisions — the morning ratification (heading contract, KTD/Requirement boundary, extractor rewrite) as amended by the evening ruling that removes the... |
| [2026-12-09-001-refactor-remove-ktd-verification-lanes-plan.md](./2026-12-09-001-refactor-remove-ktd-verification-lanes-plan.md) | Plan B of epic #247, re-scoped by the final #135 ruling: the `[literal]`/`[behavioral]` tag scheme is removed entirely, not repaired. This plan deletes the deterministic verification script and its... |
| [2026-12-09-002-fix-test-debt-remainder-plan.md](./2026-12-09-002-fix-test-debt-remainder-plan.md) | Plan C of epic #247: dedicated behavioral suites for the three remaining targets from #199 — `scripts/context-gather.sh`, `scripts/locate-plan.py`, `scripts/run-shellcheck.sh` — plus a one-time re-... |
| [ts-audhd-retrofit-instructions.md](./ts-audhd-retrofit-instructions.md) | **For:** a coding agent working in `taegost/taegosts-skills` (clone: https://github.com/taegost/taegosts-skills) **Skills touched:** `ts-plan`, `ts-doc-review` (primarily their SKILL.md and `refere... |
