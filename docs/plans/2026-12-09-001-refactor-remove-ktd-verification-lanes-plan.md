---
title: "refactor: Remove the KTD literal/behavioral verification lanes"
type: refactor
date: 2026-12-09
status: completed
---

# refactor: Remove the KTD literal/behavioral verification lanes

## Summary

Plan B of epic #247, re-scoped by the final #135 ruling: the `[literal]`/`[behavioral]` tag scheme is removed entirely, not repaired. This plan deletes the deterministic verification script and its normalization policy, renames and de-lanes the behavioral criteria doc into the single KTD verification criteria doc, adds blocking-finding wording to `ts-verify-implementation`, and sweeps every live reference. The shipping PR closes #135, #153, #154, #155, and #208.

---

## Problem Frame

The tag scheme originated as a workaround for implementation models that ignored plan mandates: `[literal]` was meant to make the verifier enforce a rule exactly as written. It never worked as designed. A mandate KTD fails the literal lane by construction — the script searches the implementation for the spec's own bytes, and no implementation contains spec prose — while the enforcement behavior actually lived in the subagent rubric all along. Marker usage had already collapsed across the plan corpus, and a chain of alignment issues (#153, #155, #154, #208) existed only because the lane existed.

The owner's final ruling on #135 (comment 7497559540, 2026-12-07, ratified in comment 7497652060) directs full removal: delete the lane machinery, de-lane the criteria doc, collapse to one judgment lane, and add the wording that a KTD violation is a blocking finding — the direct answer to the misbehaving-model problem the tags were built for. Epic #247 rule 6 assigned the keep/rename/retire re-examination to this plan's session; the ruling settled it as retire.

Plan A (PR #249) already landed the marker-free heading contract, the rewritten marker-free extractor, and single-lane wording in `skills/ts-verify-implementation/SKILL.md`. The lane machinery itself still exists; removing it is the remainder.

---

## Requirements

**Lane removal**

- R1. `scripts/verify-ktd-literal.py` and `docs/solutions/ktd-normalization-policy.md` no longer exist, and no live file references either path outside the sanctioned residue.
- R2. KTD verification is single-lane: every KTD is verified by subagent judgment against one criteria doc that contains no lane taxonomy, classification test, or mixed-KTD split rule.
- R3. `skills/ts-verify-implementation` states that a KTD violation in the implementation is a blocking finding, never a suggestion.

**Corpus integrity**

- R4. The historical corpus stays untouched: marker text in `docs/plans/`, `docs/pull_requests/`, and the ratification records under `resources/` remains as-is.
- R5. Legacy marker-shape guards keep working: the classification patterns in `scripts/lib/ktd_contract.py` and their test fixtures still warn on marker-bearing legacy shapes.
- R6. The full test battery passes: pytest suites, bash suites, shellcheck, and script verification.

**Traceability**

- R7. The shipping PR body carries `Closes` lines for #135, #153, #154, #155, and #208.

#### Requirements.D1. R1 bars references outside the sanctioned residue
**Decision:** R1 is reworded to "no live file references either path outside the sanctioned residue", where the residue is the list U5's sweep sanctions.
**Why:** Retained legacy text (the logic-errors learning's marker quotes, the tooling learning's bannered sections) matches the sweep patterns by design; an absolute bar makes the plan's own conformance gate unreachable.
**Source:** user, 2026-12-09 approved review agents Coherence and Feasibility's proposal

---

## Key Technical Decisions

### KTD1. Criteria doc renamed to ktd-verification-criteria.md and rewritten lane-free

Rename `docs/solutions/behavioral-ktd-verification.md` to `docs/solutions/ktd-verification-criteria.md` (via `git mv` to preserve history), then rewrite: drop the "What is a behavioral KTD?" taxonomy section, the literal/behavioral classification test, and the mixed-KTD split rule; keep the constraint definition, the intent/constraint/scope verification criteria, the significance test, and the PASS/FAIL/PARTIAL verdict scale; generalize "behavioral KTD" wording to "KTD". Frontmatter retitles to "KTD verification criteria", drops the lane tags, and adds `last_updated: 2026-12-09`.

Rationale: the rename was user-approved at scoping (2026-12-09). Lane vocabulary in the filename was a documented reader-ambiguity source — the re-examination found the words themselves generated misreadings — and the slug matches the ruling's own name for the doc. Rejected: keeping the filename (zero link churn, but the name misleads after de-laning).

### KTD2. Hard delete, no archive

Delete `scripts/verify-ktd-literal.py` and `docs/solutions/ktd-normalization-policy.md` outright — no archive directory, no tombstone rows. Rationale: the repo's documented deletion rule is "Delete, don't archive; git history preserves every deleted file", and INDEX regeneration drops the rows automatically. Rejected: a supersession banner on the policy doc — banners suit learnings whose history still teaches; the normalization rules are void post-ruling, with nothing left to teach.

### KTD3. Legacy marker guards stay untouched

The marker-slot classification patterns in `scripts/lib/ktd_contract.py`, their use in `scripts/validate-ktd-format.py`, and the marker fixtures in the three KTD test suites are not modified. Rationale: post-removal, markers are more legacy, not less — historical plans keep them as inert text, and the guards route marker shapes to warnings instead of silently absorbing them into a preceding KTD, which was a real data-loss bug. Rejected: retiring detection along with the scheme — detection must outlive the scheme because the legacy corpus keeps marker text.

### KTD4. Blocking-finding wording scoped to implementation violations

The new wording lands in the single-lane paragraph of `skills/ts-verify-implementation/SKILL.md` and is mirrored in the criteria doc: a KTD violation found in the implementation is a blocking finding, never a suggestion. The criteria doc's existing advisory path for ambiguous authored constraints — a plan defect, not an implementation defect — stays a separate finding class. Rationale: enforcement strictness was the tags' original purpose, and conflating plan-defect advisories with implementation violations would escalate authoring noise to blocking. Rejected: making every KTD-related finding blocking — collapses two distinct finding classes.

---

## Scope Boundaries

- No migration or conversion pass for legacy markers — they are inert text by design per the ruling.
- Marker-shape detection retirement — out of scope; meaningful only alongside a historical-plan conversion effort that does not exist today.
- Pre-existing README tree drift (the tree lists a nonexistent `STRATEGY.md`) — not fixed here; only lane-related rows are touched.
- The historical corpus (`docs/plans/`, `docs/pull_requests/`, ratification records under `resources/`) is untouched.
- Format-contract documentation already landed with Plan A (PR #249): `plan-sections.md`, both `markdown-rendering.md` copies, the CONCEPTS.md KTD and Requirement entries, and the skill wirings carry the marker-free contract. Plan B's remaining standards surface is the `link-convention.md` example swap (U4) — every other file under `docs/standards/` carries no lane vocabulary.

#### Scope Boundaries.D1. Record the Plan A / Plan B documentation split
**Decision:** Scope Boundaries states that format-contract documentation updates shipped with Plan A (PR #249), and Plan B's remaining standards surface is the `link-convention.md` example swap plus the lane residue in U1/U3/U4.
**Why:** The user asked whether standards and documentation updates were already done; recording the split keeps a reviewer from hunting for work that already shipped.
**Source:** user, 2026-12-09 plan review discussion

### Deferred to Follow-Up Work

- Plan C test debt (#199, #185) — separate PR in epic #247; the verify-ktd-literal suite it planned to ride Plan B is moot.
- #221 doc-review residue — proceeds independently per epic #247.

---

## Risks & Dependencies

- No repo gate validates markdown link targets — dangling references to deleted or renamed files pass every gate (the link-format validator checks syntax, not existence). Mitigation: the inventory-derived grep sweep in U5 (conformance sweep and full battery).
- Verifier subagents consume the criteria doc by path from their spawn prompts; a stale path does not fail loudly — it degrades into re-dispatch loops and then the inline-content fallback. Mitigation: every path-bearing site updates in this same PR (U2, verifier rewiring; U4, reference hygiene).
- `ts-verify-implementation` is consumed by composers (`ts-do-work-loop`, `ts-pr-fix-findings`); the wording change must not redefine the verifier contract out from under them. Mitigation: U2 adds sentences and changes no contract fields.
- Dependency: branch from freshly fetched `origin/main` per epic #247 execution rules; single PR, no stacking on in-flight branches.

---

## Implementation Units

### U1. Rename and de-lane the criteria doc

**Goal:** A single lane-free KTD verification criteria doc exists at the new path.

**Requirements:** R2 (single-lane criteria doc)

**Dependencies:** none

**Files:** `docs/solutions/behavioral-ktd-verification.md` (renamed to `docs/solutions/ktd-verification-criteria.md`)

**Approach:** Rename first to preserve history, then rewrite per KTD1 (criteria doc rename and de-lane). Carry the "How subagents use this", "Match vs mismatch", and "Ambiguous cases" sections with generalized verifier-role wording in place of lane phrasing. Keep the significance test at a stable, findable location — the scope verifier points at it by name. Carry or refresh the consumer-declaration line naming the plan-sections contract as a cross-reader. Add the blocking-finding sentence per KTD4 (implementation-violation scoping), mirroring the SKILL.md wording.

**Patterns to follow:** the ts-compound update convention (add `last_updated:` to frontmatter). The rename departs from that convention's preserve-path rule — its framing-shift exception covers title changes only — and is sanctioned by the user-approved scoping decision (2026-12-09) recorded in KTD1.

**Test expectation:** none — documentation-only unit; conformance is enforced by U5 (conformance sweep and full battery) and doc review.

**Verification:** zero case-insensitive `behavioral` hits and no standalone `lane` wording inside the renamed doc; the significance test and verdict scale are present; the blocking sentence is present; "How subagents use this", "Match vs mismatch", and "Ambiguous cases" are present; the consumer-declaration line naming the plan-sections contract is present; frontmatter carries the new title and `last_updated`.

#### U1.D1. Blocking-finding sentence mirrored in the rewritten doc
**Decision:** U1's rewrite adds the blocking-finding sentence per KTD4 (implementation-violation scoping), mirroring the SKILL.md wording; U1's verification asserts its presence.
**Why:** U2's verification checks the sentence in the criteria doc, but no unit wrote it there — the implementer would hit a failing check mid-unit and improvise an out-of-scope edit.
**Source:** user, 2026-12-09 approved review agents Coherence, Feasibility, and Test-documentation's proposal

#### U1.D2. Rename sanction grounded in the scoping approval, not the framing-shift clause
**Decision:** U1's Patterns-to-follow grounds the path rename in the user-approved scoping decision recorded in KTD1 instead of the ts-compound convention's framing-shift exception, which covers title changes only.
**Why:** The plan cited a convention clause that does not sanction path renames, leaving plan and convention in disagreement about whether the step is allowed.
**Source:** user, 2026-12-09 approved review agent Documentation's proposal

#### U1.D3. Three sections carried with generalized wording
**Decision:** U1's rewrite carries "How subagents use this", "Match vs mismatch", and "Ambiguous cases" with verifier-role wording replacing lane phrasing, and verification asserts no standalone "lane" wording remains.
**Why:** The de-lane enumeration left those sections' fate undefined while their text still says "the lane boundary"; they hold operative verifier rubric, so retiring them would delete live criteria.
**Source:** user, 2026-12-09 approved review agents Feasibility and Documentation's round-1 proposal

#### U1.D4. Presence assertions for carried content
**Decision:** U1's Verification asserts the presence of the three carried sections and the consumer-declaration line, not just the absence of lane vocabulary.
**Why:** The verification list was absence-heavy — a dropped section would pass every check while silently deleting the operative verifier rubric U1.D3 carries.
**Source:** review agent Test-documentation, 2026-12-09 interactive doc review (round 3)

#### U1.D5. Authored-constraint ambiguity is advisory-only for verdicts
**Decision:** The criteria doc's Correctness verdict rule and "Ambiguous cases" guidance state that an ambiguous authored constraint is reported as a plan advisory that never lowers a passing implementation verdict by itself; verification still uses the most conservative plausible reading, and violating that reading is a violation (blocking).
**Why:** `ts-do-work-loop` retries PARTIAL verdicts, so an authored-constraint ambiguity alone would loop as an unfixable implementation failure — the advisory must reach the operator without masquerading as one (CodeRabbit finding on PR #250, user-approved disposition).
**Source:** user, 2026-12-09 PR #250 review — approved disposition of CodeRabbit's finding

#### U1.D6. Plan advisories must reach the operator
**Decision:** The criteria doc's "How subagents use this" guidance and `ts-do-work-loop`'s post-completion summary step require plan advisories to be carried into the operator-facing summary — a PASS with advisories is reported as such, never silently dropped when the loop proceeds to post-completion.
**Why:** An advisory that never lowers a verdict dies silently if the completion summary omits it — the operator never learns the plan carries an ambiguous constraint (CodeRabbit finding on PR #250 re-review, user-approved disposition).
**Source:** user, 2026-12-09 PR #250 re-review — approved disposition of CodeRabbit's finding

### U2. Rewire ts-verify-implementation and add blocking wording

**Goal:** The verifier skill and its subagent files point at the renamed doc, and the blocking-finding wording is present.

**Requirements:** R2 (single-lane criteria doc), R3 (blocking-finding wording)

**Dependencies:** U1 (criteria doc rename and de-lane)

**Files:** `skills/ts-verify-implementation/SKILL.md`, `skills/ts-verify-implementation/references/subagent-template.md`, `skills/ts-verify-implementation/references/agents/completeness-verifier.md`, `skills/ts-verify-implementation/references/agents/correctness-verifier.md`, `skills/ts-verify-implementation/references/agents/scope-verifier.md`

**Approach:** Update the criteria-doc path in the single-lane paragraph (SKILL.md), the template checklist line, and the three agents' KTD bullets. Reword the paragraph's "there is no deterministic lane and no script comparison step" clause to lane-free phrasing — the sentence already opens with "verified by subagent judgment", so the negation adds nothing the sweep in U5 would not flag. Add the blocking-finding sentence per KTD4 (implementation-violation scoping). Additive only — no verifier-contract fields change, so composers are unaffected.

#### U2.D1. Reword the deterministic-lane negation clause
**Decision:** U2 rewords the SKILL.md clause "there is no deterministic lane and no script comparison step" to lane-free phrasing instead of leaving it as sanctioned sweep residue.
**Why:** The clause matches U5's `deterministic lane` sweep pattern; leaving it standing forces an ad hoc exception at conformance time.
**Source:** review agent Feasibility, 2026-12-09 headless doc review

**Patterns to follow:** the bootstrap-dispatch read-list convention — every path a subagent is told to read must resolve from its spawn prompt.

**Test expectation:** none — skill-doc wiring; `scripts/verify-script-refs.sh` behavior is unchanged by construction.

**Verification:** all five files reference `ktd-verification-criteria.md`; the blocking sentence appears in SKILL.md and the criteria doc.

### U3. Delete the literal-lane machinery

**Goal:** The script, the policy doc, the concept entry, and the fleet references are gone.

**Requirements:** R1 (lane machinery deleted)

**Dependencies:** none hard; commits after U2 (verifier rewiring) for a clean narrative order.

**Files:** `scripts/verify-ktd-literal.py` (delete), `docs/solutions/ktd-normalization-policy.md` (delete), `tests/scripts/test-fleet-help.sh`, `CONCEPTS.md`

**Approach:** Remove both lane files per KTD2 (hard delete). Remove the script's entry from both hardcoded arrays in the fleet test (`FLEET_SCRIPTS`, `EXIT_DOC_SCRIPTS`) — the header's stated script count becomes accurate with no comment edit. Delete the Normalization Policy entry from `CONCEPTS.md` whole, heading included. INDEX rows regenerate at the commit gate — no manual index edits. This unit does not approach `scripts/lib/ktd_contract.py` or any grammar fixture, per KTD3 (marker guards untouched).

**Test scenarios:** the fleet-help suite passes with both arrays updated; the three KTD grammar suites (`tests/scripts/test_ktd_contract.py`, `tests/scripts/test_extract_ktds.py`, `tests/scripts/test_validate_ktd_format.py`) pass without modification.

**Verification:** both files are absent from the tree; the fleet suite is green; `CONCEPTS.md` carries no Normalization Policy entry.

### U4. Reference-hygiene sweep on remaining live surfaces

**Goal:** No live file outside the sanctioned residue cites deleted paths or lane vocabulary.

**Requirements:** R1 (no live references to deleted paths), R2 (single-lane vocabulary)

**Dependencies:** U1 (criteria doc rename and de-lane), U3 (machinery deletion)

**Files:** `README.md`, `docs/standards/link-convention.md`, `skills/ts-plan/references/plan-sections.md`, `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md`, `docs/solutions/logic-errors/ktd-grammar-legacy-shapes-fence-boundary-data-loss.md` (verify-only — expected no edit)

**Approach:** Update the README tree rows and the prose bullet naming the criteria doc. Swap the link-convention standard's worked examples from the deleted policy doc to the renamed criteria doc — the examples stay truthful and in-repo. Update the bare inline-code path in plan-sections' KTD boundary note. Give the tooling-decision learning's section 4 (the section that still documents the script in present tense) the same dated supersession banner sections 3 and 5 already carry, citing the #135 ruling, plus Related-link fixes and a frontmatter tag prune — matching the banner pattern Plan A already established in that file. Then run a body-text pass over the learning's live prose: repoint the two criteria-doc path mentions (Skill enhancements, Why This Matters) to `ktd-verification-criteria.md`, reword the normalization-policy-is-critical sentence, and reword the applies_when, When-to-Apply, and Before-example lane phrasing to lane-free wording — every superseded section, section 4 included, stays under its dated banner. The logic-errors learning references markers only as legacy input shapes with no dead paths; verify that holds and expect no edit.

**Patterns to follow:** the supersession banner (italic, dated, links the superseding decision) and replace-not-stack — new wording replaces old at every restatement site in the same change.

**Test expectation:** none — documentation-only unit.

**Verification:** each named file reads truthfully against post-deletion repo state; the tooling learning's live prose carries no deleted paths or lane vocabulary outside its banners; the tooling learning's frontmatter tags carry no lane vocabulary (`literal-comparison` and `behavioral-verification` pruned); the logic-errors learning confirmed untouched.

#### ~~U4.D1. Body-text pass over the tooling-decision learning~~
**Status:** Superseded by U4.D3 (section 4 bannered, not reworded).
**Decision:** U4 rewords the tooling-decision learning's live prose (path strings, criteria-doc mentions, the critical sentence, applies_when and When-to-Apply phrasing) rather than leaving it as sanctioned residue; bannered sections stay bannered.
**Why:** The learning is a weight-bearing standards document — the banner-plus-links treatment left live stale claims and dead paths that R1's residue bar would have excused instead of fixed.
**Source:** user, 2026-12-09 doc review discussion (review agents Documentation and Coherence's proposal)

#### U4.D2. Goal aligned to the sanctioned-residue exemption
**Decision:** U4's Goal reads "No live file outside the sanctioned residue cites deleted paths or lane vocabulary", replacing the guarded-fixtures-only exemption.
**Why:** The Goal exempted only fixtures while the unit's own Verification and U5's sweep sanction banners and marker quotes too — outcome statement and pass criterion disagreed on which bar governs.
**Source:** review agent Coherence, 2026-12-09 interactive doc review (round 3)

#### U4.D3. Section 4 bannered, not reworded
**Decision:** Section 4 of the tooling-decision learning gets the same dated supersession banner as sections 3 and 5; the body-text pass no longer drops its script and policy paths. Supersedes U4.D1's section-4 enumeration.
**Why:** U4.D1's body pass ordered rewording a section the Approach simultaneously bannered — banner and reword are irreconcilable, and the reworded text would still trip U5's `literal KTD` pattern.
**Source:** user, 2026-12-09 approved review agent Coherence's round-3 proposal

#### U4.D4. Frontmatter tag prune gains a pass criterion
**Decision:** U4's Verification asserts the tooling learning's frontmatter tags carry no lane vocabulary (`literal-comparison` and `behavioral-verification` pruned).
**Why:** The Approach mandated the prune but no sweep pattern matches the tag strings and the Verification covered prose only — a missed prune passed every check.
**Source:** user, 2026-12-09 approved review agent Test-documentation's round-3 proposal

### U5. Conformance sweep and full battery

**Goal:** Retired vocabulary is gone from every live surface and the battery is green.

**Requirements:** R1 (no live references to deleted paths), R2 (single-lane vocabulary), R4 (historical corpus untouched), R5 (marker guards keep working), R6 (battery green), R7 (PR-body Closes lines)

**Dependencies:** U1 (criteria doc rename and de-lane), U2 (verifier rewiring), U3 (machinery deletion), U4 (reference hygiene)

**Files:** none modified

**Approach:** Grep the tree for the retired vocabulary — `verify-ktd-literal`, `ktd-normalization-policy`, `behavioral-ktd-verification`, `literal KTD`, `behavioral KTD`, `deterministic lane`, `[literal]`, `[behavioral` — expecting zero hits outside the sanctioned residue: `docs/plans/`, `docs/pull_requests/`, `resources/`, the marker fixtures guarded by KTD3 (marker guards untouched), the logic-errors learning's marker-shape quotes (troubleshooting values, not weight-bearing standards), the tooling-decision learning's dated supersession banners, and the scheme-retirement learning written by post-compounding (`docs/solutions/conventions/scheme-retirement-supersession-banner-sanctioned-residue.md`) together with the category INDEX rows quoting its opening — the learning's subject matter is the retired vocabulary itself. Then run the repo's standard battery (pytest suites, bash suites via `scripts/run-test-suites.sh`, shellcheck, script verification) and confirm the commit gate regenerated and staged both INDEX files.

**Test scenarios:** the sweep grep returns zero non-sanctioned hits; every battery component exits zero; the grammar suites pass untouched, proving R5 (marker guards keep working).

**Verification:** sweep clean plus battery green is the plan's conformance signal; the PR body carries `Closes` lines for #135, #153, #154, #155, and #208 before ship, satisfying R7 (PR-body Closes lines).

#### U5.D1. Sanctioned residue names the retained legacy sites
**Decision:** U5's residue list names the logic-errors learning's marker-shape quotes and the tooling-decision learning's dated supersession banners alongside the historical corpus and KTD3 fixtures.
**Why:** Both sites match the sweep patterns by design — the quotes are the learning's subject matter (troubleshooting values, not weight-bearing standards, per the user's review), and banners preserve superseded text; without the entries the zero-hit bar fails on the plan's own end state.
**Source:** user, 2026-12-09 doc review discussion (review agents Coherence and Feasibility's proposal)

#### U5.D2. R7 Closes-lines check rides U5
**Decision:** U5's requirements add R7 (PR-body Closes lines) and its verification gains the check that the PR body carries the Closes lines before ship.
**Why:** No unit owned R7 and no repo tooling generates the lines — the five issues would stay open silently after merge if the step were forgotten.
**Source:** user, 2026-12-09 approved review agent Test-documentation's proposal

#### U5.D3. Residue extended to the scheme-retirement learning and its INDEX rows
**Decision:** U5's residue list additionally names `docs/solutions/conventions/scheme-retirement-supersession-banner-sanctioned-residue.md` and the category INDEX rows quoting its opening paragraph.
**Why:** The post-compounding learning documents the retirement using the retired vocabulary as its subject matter — the same residue class as the logic-errors troubleshooting quotes — and without the entry the sweep's zero-unexplained-hits bar fails on the tree the plan itself produced (CodeRabbit finding on PR #250, user-approved disposition).
**Source:** user, 2026-12-09 PR #250 review — approved disposition of CodeRabbit's finding

---

## Sources & Research

- Epic #247 — Plan B definition, PR rule, execution rules. Issues #153, #154, #155, #208 — the original alignment work, now moot. Issue #135 with comments 7496084283, 7496337621, 7497559540, 7497652060 — the re-examination trail and final removal ruling.
- PR #249 and `docs/plans/2026-12-07-001-fix-ktd-contract-plan.md` — Plan A state: marker-free contract, rewritten extractor, and single-lane SKILL wording already landed.
- `docs/solutions/conventions/subagent-bootstrap-dispatch.md` — the path-consumption failure mode behind U2's same-PR constraint.
- `docs/solutions/tooling-decisions/compliance-gate-scope-classification.md` — the deletion-orphans-consumers rule (issue #110 incident) behind the same-change sweep.
- `docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md` — the enumeration-alignment discipline behind U4 and U5.
- `docs/solutions/conventions/skill-namespace-prefix-convention.md` — rename mechanics: `git mv` for history, verification grep expecting zero hits.
- Pre-commit hook and `scripts/update-indexes.py` / `scripts/index-scripts.py` — INDEX regeneration at the commit gate, rename-aware.
