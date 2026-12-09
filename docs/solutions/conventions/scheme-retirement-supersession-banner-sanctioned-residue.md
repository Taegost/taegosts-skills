---
title: "Retiring a verification scheme: dated supersession banners plus a sanctioned-residue sweep"
date: 2026-12-09
category: conventions
module: docs/solutions supersession handling and retired-vocabulary sweeps
problem_type: convention
component: documentation
severity: medium
applies_when:
  - Retiring a verification or standards scheme whose vocabulary appears across weight-bearing learning docs
  - Historical learning sections must stay legible after the scheme they document is removed
  - Deciding whether docs citing retired values as data need live edits or can remain as sanctioned residue
symptoms:
  - "Retired [literal]/[behavioral] KTD vocabulary still live in README prose, skill instructions, and a weight-bearing tooling-learning doc"
  - No established pattern for marking a historical learning section superseded by a later decision
  - Ambiguity over whether troubleshooting docs citing retired values must be edited or left as-is
root_cause: inadequate_documentation
resolution_type: documentation_update
related_components:
  - tooling
  - development_workflow
tags: [supersession-banner, sanctioned-residue, retired-scheme, reference-hygiene, ktd, verification, deprecation]
---

# Retiring a verification scheme: dated supersession banners plus a sanctioned-residue sweep

## Context

This repo retired its `[literal]`/`[behavioral]` KTD verification tag scheme outright (the #135 removal ruling; epic #247's PR B, executed per `docs/plans/2026-12-09-001-refactor-remove-ktd-verification-lanes-plan.md`). The scheme was not confined to the files being deleted: a learning doc described its machinery in present tense, skill files pointed at its policy doc by path, README and standards examples cited it, and an unrelated troubleshooting learning quoted its marker syntax as bug-reproduction data. Deleting the script and its policy doc alone would have left every one of those surfaces making false claims about deleted files.

A retirement of this shape has two failure modes, and this removal built guards against both:

1. **Live prose lying about deleted machinery.** The KTD tooling learning (`docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md`) documented the literal-verification script and the normalization policy in present tense, and its frontmatter still carried lane tags. Readers — and verifier subagents, which consume doc paths from their spawn prompts — would hit deleted paths that fail silently rather than loudly.
2. **An unreachable conformance bar.** The removal's conformance sweep greps the retired vocabulary and wants zero hits, but legitimate text matches by design: the historical plan corpus keeps marker text untouched, and one learning's bug report is *about* marker-shaped input. An absolute "no references anywhere" gate fails on the plan's own intended end state.

## Guidance

Two mechanisms, applied together: dated supersession banners keep superseded learning sections legible, and a sanctioned-residue list defines exactly where retired vocabulary may remain. A weight-bearing-vs-troubleshooting classification decides which treatment each affected learning gets.

### 1. Dated supersession banner on superseded learning sections

A banner is an italic line, dated, that names the superseding decision and links the plan recording it. It sits directly under the section heading it supersedes; the section body stays verbatim beneath it. The banner landed on section 4 of the KTD tooling learning (`docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md:59`):

```
*Superseded 2026-12-09 by the #135 removal ruling, recorded in
`docs/plans/2026-12-09-001-refactor-remove-ktd-verification-lanes-plan.md`:
the deterministic literal-verification script and its normalization policy
described below are deleted — every KTD is verified by subagent judgment
against `docs/solutions/ktd-verification-criteria.md`.*
```

Placement rules:

- **Banner marks; live prose updates.** Sections that describe deleted machinery get banners; sections that carry operative guidance get reworded in the same change (replace-not-stack). The tooling learning now carries three dated banners — sections 3 and 5 from the earlier 2026-12-07 shape retirement, section 4 added by this removal — while its live prose (criteria-doc path mentions, the `applies_when` entries, the When-to-Apply bullets) was reworded lane-free, and the frontmatter tags `literal-comparison` and `behavioral-verification` were pruned.
- **Banner and reword are irreconcilable on the same section.** Mid-review, one proposal ordered a body-text reword of the very section being bannered; it was superseded. Rewording a section whose text matches the sweep patterns (`literal KTD` appears throughout it) would either falsify the section or force an ad hoc sweep exception. Decide per section — banner (the history still teaches something) or reword (the content is live) — never both.
- **What never gets a banner: a hard-deleted doc.** `scripts/verify-ktd-literal.py` and `docs/solutions/ktd-normalization-policy.md` were deleted outright — no archive directory, no tombstone. The repo's deletion rule is "delete, don't archive; git history preserves every deleted file", and a banner suits a learning whose history still teaches; the normalization rules were void post-ruling, with nothing left to teach. Bannered *sections* and bannered *files* are different decisions — a superseded section can keep teaching, a voided policy cannot.
- **Rename, don't recreate, the surviving doc.** The behavioral criteria doc became the single `docs/solutions/ktd-verification-criteria.md` via `git mv` (rename detection ~81% — history preserved), then rewritten lane-free: the taxonomy/classification sections dropped, "behavioral KTD" generalized to "KTD", frontmatter retitled and detagged, `last_updated:` added.

### 2. Sanctioned-residue list

The conformance sweep greps eight retired patterns — `verify-ktd-literal`, `ktd-normalization-policy`, `behavioral-ktd-verification`, `literal KTD`, `behavioral KTD`, `deterministic lane`, `[literal]`, `[behavioral` — and expects zero hits **outside an explicit residue list**. The residue classes in this removal:

- `docs/plans/`, `docs/pull_requests/`, `resources/` — the historical corpus stays untouched;
- marker fixtures guarded by the legacy-shape contract (`scripts/lib/ktd_contract.py` and its test fixtures) — marker detection must outlive the scheme because the legacy corpus keeps marker text;
- the logic-errors learning's marker-shape quotes — troubleshooting values, the learning's own subject matter;
- the tooling-decisions learning's dated supersession banners — banners preserve superseded text by design.

Two rules make the list work:

- **Define the residue at plan time, not sweep time.** The removal plan's own requirement had to be reworded mid-review from "no live file references either path" to "no live file references either path outside the sanctioned residue" — an absolute bar makes the conformance gate unreachable when retained text matches the sweep patterns by design. If you write the sweep before you enumerate the residue, the gate fails on your own end state.
- **Each residue entry carries its reason.** The list is a decision record, not an exemption pile. Naming *why* each surviving mention is legitimate is what stops a future cleanup pass from deleting a learning's own data.

### 3. Weight-bearing vs troubleshooting split

Before sweeping, classify each affected learning (user ruling, 2026-12-09):

- **Weight-bearing** (defines standards, or documents machinery skills consume): live-prose update, banners on superseded sections, frontmatter tag prune. The KTD tooling learning is weight-bearing — skills and verifiers consume the pipeline it documents — so its stale claims and dead paths had to be fixed, not excused as residue.
- **Troubleshooting** (quotes retired vocabulary as diagnostic data): untouched, and it joins the residue list. The logic-errors learning (`docs/solutions/logic-errors/ktd-grammar-legacy-shapes-fence-boundary-data-loss.md`) quotes `**KTD2 [literal]. Title.** Tail.` because that marker shape is what triggered the data-loss bug — describing the bug without the markers would misdescribe the failure it documents.

### Execution notes

Two tooling caveats surfaced during the removal; both generalize:

- **Coverage tooling counts deletions as changes.** During this removal, `scripts/detect-coverage-gaps.sh` flagged the just-deleted `verify-ktd-literal.py` as a changed script needing a test file. Dismiss that false-positive class at consolidation rather than answering it with tests for deleted code — or fix it at the root by excluding deleted paths from the detector's changed-file discovery (`--diff-filter=d`), as this repo did.
- **Plugin-cache skill text can lag the live branch.** Skill reference text read from the plugin cache showed pre-branch paths during a session that renamed files. When writing verifier spawn prompts — or any path-bearing dispatch — read paths from the live branch, not from cached skill text. A stale path does not fail loudly; it degrades into re-dispatch loops before any fallback triggers.

## Why This Matters

- **The corpus stays legible without lying.** A reader of a bannered section knows immediately that the machinery below is gone and where the replacement lives — instead of trusting present-tense prose about a deleted script, or finding the section silently rewritten with the record of what was there destroyed.
- **The sweep stays checkable.** "Zero hits outside the residue list" is a pass/fail gate; "mostly gone" is not. The residue list also freezes the reason each surviving mention is legitimate, which is what makes a future refresh pass safe to run.
- **The split prevents both over-cleaning and under-cleaning.** Rewording troubleshooting quotes falsifies the bug report; leaving weight-bearing prose stale leaves dead paths that fail silently — verifier subagents consume the criteria doc by path from their spawn prompts, and a stale path degrades into re-dispatch loops rather than surfacing an error.
- **Removal must carry the enforcement forward.** The tags existed to make verifiers enforce plan mandates strictly, and they never worked as designed. The replacement is the blocking wording: a KTD violation found in the implementation is a blocking finding, never a suggestion. Removing lane machinery without adding that sentence would weaken verification while appearing to simplify it.

## When to Apply

- Retiring a tagging, classification, or lane scheme from a docs- or standards-heavy repo where learning docs describe the scheme in present tense.
- Deleting a verification script or policy doc whose description is spread across several learning docs, skill references, and README/standards examples.
- Any removal whose conformance bar is a vocabulary grep sweep — enumerate the sanctioned residue when the plan is written, not when the sweep runs.
- Not applicable when the deleted doc's content is void post-decision (hard delete; nothing left to teach), or when nothing historical quotes the retired vocabulary — write the residue list down as empty anyway, so the sweep's bar is explicit.

## Examples

### Banner placement skeleton

```markdown
### 4. Deterministic literal verification (`scripts/verify-ktd-literal.py`)

*Superseded 2026-12-09 by the #135 removal ruling, recorded in
`docs/plans/2026-12-09-001-refactor-remove-ktd-verification-lanes-plan.md`: the
deterministic literal-verification script and its normalization policy described
below are deleted — every KTD is verified by subagent judgment against
`docs/solutions/ktd-verification-criteria.md`.*

Compares a literal KTD spec against a target file using normalization rules
from `docs/solutions/ktd-normalization-policy.md`: ...   <!-- body stays verbatim -->
```

The heading and body are untouched; the banner is the only insertion, and it names the replacement so the reader never has to guess where the live behavior moved.

### Live prose: reworded, not excused

The same learning's live text was updated in the same change — the skill-wiring paragraph now reads "Every KTD is verified by subagent judgment against the criteria in `docs/solutions/ktd-verification-criteria.md`; extractor warnings are treated as signal, never silently skipped", and the trust sentence about verification now says verifier judgment must look past trivial formatting differences, with no reference to a deleted normalization policy. Path-bearing prose either resolves in the current tree or is reworded; it is never left standing under a banner it does not belong to.

### The sweep shape (illustrative)

```bash
# Conformance sweep: retired vocabulary, expecting zero hits outside residue.
grep -rniE 'verify-ktd-literal|ktd-normalization-policy|behavioral-ktd-verification|literal KTD|behavioral KTD|deterministic lane|\[literal\]|\[behavioral' \
  --exclude-dir=plans --exclude-dir=pull_requests --exclude-dir=resources .
```

Every hit that remains must be explained by a named residue class — a guarded fixture, a troubleshooting quote, or a dated banner. An unexplained hit is a defect; an explained hit is the list doing its job.

### The split in one comparison

- `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md` — weight-bearing: three dated banners, live prose and `applies_when` reworded lane-free, `literal-comparison`/`behavioral-verification` tags pruned, Related links repointed to the renamed criteria doc.
- `docs/solutions/logic-errors/ktd-grammar-legacy-shapes-fence-boundary-data-loss.md` — troubleshooting: verified that its marker quotes reference no dead paths, then left untouched and entered on the residue list. Expected no edit; got no edit.

## Related

- [Skills lacked plan KTD specification validation](../tooling-decisions/skills-lack-plan-ktd-validation.md) — the worked example: three dated supersession banners with live prose de-laned beneath them
- [KTD grammar silently absorbed retired legacy shapes and dropped fenced bodies after legacy exclusion](../logic-errors/ktd-grammar-legacy-shapes-fence-boundary-data-loss.md) — the troubleshooting side of the split; its marker quotes are sanctioned residue
- [Canonical section-order ownership and pre-fire ID-gloss audit across plan and doc-review surfaces](../design-patterns/canonical-rule-cross-reference-replace-not-stack.md) — the replace-not-stack precedent the banner method specializes
- [Compliance gate scope classification and enforcement wiring](../tooling-decisions/compliance-gate-scope-classification.md) — the same gate-false-positive failure class as the coverage-tooling caveat above
- [Automatic test dispatch — closing the test-coverage blind spot](automatic-test-dispatch.md) — presents `detect-coverage-gaps.sh` unqualified; this doc adds the deletion-counts-as-change caveat
