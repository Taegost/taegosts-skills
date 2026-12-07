---
title: "fix: KTD heading contract, Requirement definition, and extractor rewrite"
type: fix
date: 2026-12-07
---

# fix: KTD heading contract, Requirement definition, and extractor rewrite

## Summary

Implements the authoring-side half of the #135 decision: KTD plan entries become required-marker H3 headings — the marker is the `[literal]`/`[behavioral]` verification-lane tag, defined in R6 under [Heading contract](#heading-contract-closes-245-format-scope) — owned by one canonical contract, "Requirement" gains a durable definition and a pinned KTD/Requirement boundary, the KTD extractor is rewritten onto a shared heading grammar (with D-entries as their own entry type and loud warnings replacing silent zeros), and marker discipline is enforced by a validation gate wired into every surface that finalizes or mutates a plan document. Legacy parsing is removed outright: non-heading-form entries are reported, never parsed, and a conversion fallback rewrites a non-conforming section when a surface encounters it. Closes #245, #246, #131, #121.

---

## Problem Frame

The #135 decision (2026-12-07) ratified the literal/behavioral verification scheme and changed the KTD authoring contract. Today nothing implements that change: KTD entries appear in multiple incompatible shapes across surviving plans (list forms with and without markers, hyphenated IDs, bold-paragraph headings, colon form), the authoring guidance in `skills/ts-plan/references/plan-sections.md` states an entry shape no plan uses, and `scripts/extract-ktds.py` accretes regex alternatives chasing the drift — failing silently (empty output, no warning) on unmatched forms (#121). CONCEPTS.md defines KTD three ways but never defines Requirement, the concept that names a plan's acceptance surface. And `ts-plan`'s instructions never state the `[literal]`/`[behavioral]` marker requirement, so unmarked KTDs silently ride exact-match semantics they cannot pass (#131). The decision also binds `ts-doc-review`: its fix pass edits plans, so every KTD it touches must carry the contract — today it has no such instruction and no check.

---

## Requirements

### Definitions and boundary (closes #246)

- R1. CONCEPTS.md carries a Requirement entry — stakeholder-owned, states what must be true after the work ships, carries no rationale, verified against the shipped result — and updated KTD / Literal KTD / Behavioral KTD entries that name planner ownership, the decision-plus-rationale-plus-rejected-alternatives shape, and the marker as the verification lane rather than a taxonomy of kinds. The "unmarked KTDs default to `[literal]`" sentence is replaced, not annotated.
- R2. `skills/ts-plan/references/plan-sections.md` states the KTD/Requirement boundary test — reviewer-checkable end state demanded by the stakeholder → Requirement; choice among alternatives the implementer must not revisit → KTD; both → split into two entries — cross-referencing `docs/solutions/behavioral-ktd-verification.md` for the detailed authoring rules instead of restating them.
- R3. The boundary test carries a scope clause: it governs plan documents' Requirements and KTD sections only; brainstorm Key Decisions (a separate bold, unmarked surface) are outside it.

### Heading contract (closes #245 format scope)

- R4. `plan-sections.md` is the single canonical owner of the KTD entry contract: every KTD is an H3 heading `### KTDn [literal|behavioral]. Title.` inside an H2 Key Technical Decisions section; the marker is required at authoring; IDs are `KTD<n>` (the hyphenated `KTD-1` form is retired); D-entries remain H4 headings; sub-grouping inside the section uses bold inline headers, never headings (H4 is reserved for D-entries).
- R5. Every other format-carrying surface states the contract by pointer or alignment, with the old shape removed in place (replace-not-stack): both `markdown-rendering.md` copies (`skills/ts-plan/references/`, `skills/ts-brainstorm/references/`), the CONCEPTS.md KTD entries, `docs/solutions/behavioral-ktd-verification.md` examples, `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md` §3, and `scripts/extract-ktds.py --help`.
- R6. `ts-plan`'s SKILL.md authoring instructions (the Phase 4.2 KTD-writing step and the 5.1 checklist entry) state the literal entry format `### KTDn [literal|behavioral]. Title.`, require the marker on every KTD written, and name the classification test — byte-compatible with what the extractor parses — so an author following only `ts-plan` instructions emits correct entries (closes #131).

### Extractor rewrite (closes #121)

- R7. `scripts/extract-ktds.py` parses the heading contract via a shared grammar module: KTD H3 entries extract `{id, type, title, spec, files}` with `spec` ending at a line starting `Rationale:` for `[literal]` KTDs and spanning the whole body for `[behavioral]` KTDs; spec text never includes D-entry H4 bodies.
- R8. D-entry H4 headings extract into a separate top-level `dentries` array (`{id, parent, title, status}`) — never inside `ktds[]`; `parent` tolerates non-KTD prefixes (plan-wide entries such as `Global.D1`); superseded (struck-through) entries carry their status; dangling parents are reported as warnings, not dropped. `count` continues to mean the number of `ktds[]` entries.
- R9. No legacy parsing exists — the extractor recognizes only the heading contract. Content inside the Key Technical Decisions section that is not a KTD H3, D-entry H4, or intro prose is not extracted: each such span produces a stderr warning and a structured `warnings`-array entry in the JSON output (kind `unrecognized-content`, with position); a section that yields zero entries warns; exit codes and error shapes are unchanged from the current contract; marker matching is match-then-judge — an unknown marker value or malformed heading warns rather than silently dropping the entry.
- R10. The fleet `--help` contract is preserved: `--help`/`-h` answered before argument validation, `Usage` on stdout, nothing on stderr, documented exit codes, executable bit — warnings never fire during `--help`.

### Enforcement (closes #131 enforcement half)

- R11. A new Python validation script (validate-*.py pattern) checks a plan document against the shared grammar: unmarked or malformed heading-form KTD, non-H2 KTD section, any heading inside the section that is not a KTD H3 or a D-entry H4 (KTD9's closed structure), non-heading-form KTD content, and dangling D-entry parent each fail validation; D-entries are exempt from the marker requirement; a document with no Key Technical Decisions section validates clean (exit 0, empty violations, a note mirroring the extractor's no-section shape); output is JSON on stdout with exit 0/1.
- R12. Validation is wired into every surface that finalizes or mutates a plan document: `ts-plan` Phase 5.2 (immediately after write), the 5.3.9 settle point (post-doc-review), and Phase 0.1 editing sessions that touch the KTD section; `ts-doc-review`'s Apply safe_auto pass, end-of-walk-through batch, and bulk-preview end-of-batch pass. All invocations use the `${CLAUDE_PLUGIN_ROOT}` guarded pattern with a visible error and a defined manual fallback (agent checks the KTD section against the `plan-sections.md` contract, recorded as an advisory). Each doc-review mutation pass runs the validator once before its edits (baseline) and once after. A baseline that fails on non-heading-form KTD content triggers the conversion fallback before the pass edits: the surface reads the section and rewrites every non-conforming entry into heading form — title, spec, and rationale preserved as written; marker assigned per the classification test, uncertain assignments flagged to the user rather than silently defaulted — then re-runs validation and proceeds only once clean. Any warning or violation present after the pass but absent in the post-conversion baseline fails the pass and is repaired in-pass. Every KTD `ts-doc-review` creates or modifies carries the heading form and an explicit marker (#135 Q4).

### Tests and alignment

- R13. `tests/scripts/test_extract_ktds.py` is extended for the rewrite — including the tests whose pinned premises flip (non-D-entry H4 append behavior, list-KTD-after-D-entry extraction, legacy-list recognition — inverted to unrecognized-content warnings) — plus dedicated suites for the validation script and the grammar module (`test_ktd_contract.py`), the new script added to the `test-fleet-help.sh` fleet list, and `detect-coverage-gaps.sh` reporting no gap for either script.
- R14. The three extractor consumers (`ts-verify-implementation`, `ts-work`, `ts-pr-fix-findings`) each gain one sentence instructing what a warning means, with the zero-KTDs warning changing consumer behavior (surface the malformation instead of silently skipping verification); `ts-verify-implementation`'s structured re-emission format compacts multi-paragraph specs (title plus first sentence plus pointer) instead of assuming line-shaped specs, and its example rewrites to un-hyphenated `KTD<n>` IDs (e.g. `KTD3 [type]: ...`), removing the retired `KTD-N` notation from the file.
- R15. `docs/plans/2026-12-04-001-fix-doc-review-read-enforcement-plan.md` U3's shape-set dependency (it pins the old bold-form KTD example and mirrors the extractor's recognized shapes for `extract-gloss-map.py`) is amended per the D-entry amendment contract — KTD5's text and the U3 shape list updated in place to the heading contract, the D-entry appended, glossed pointers at both sites — so the not-yet-implemented gloss-map work inherits the new grammar.

#### Requirements.D1. Round-1 review amendments to Enforcement and Tests requirements

**Decision:** R11 (validation script) scopes its failure set to heading-form entries with recognized legacy forms warning during the transition, generalizes the stray-heading rule to KTD9's closed structure, and pins the absent-section clean-exit case; R12 (mutation-site wiring) specifies the pre/post-pass baseline mechanism; R13 (test coverage) enumerates the grammar-module suite; R14 (consumer alignment) rewrites the re-emission example to `KTD<n>` IDs; R15 (cross-plan amendment) requires the in-place text update with pointers, not append-only.

**Why:** Each requirement as written either contradicted its own unit's pinned tests, promised a mechanism or guard nothing built, or left the requirement-to-deliverable trace incomplete — an implementer coding from the requirement alone would under-deliver or fail their own verification.

**Source:** user, 2026-12-07 approved review agent Coherence, Feasibility, Test-documentation, Scope-guardian, and Documentation proposals in the round-1 doc-review walk-through

#### Requirements.D2. Legacy parsing removed; conversion on encounter; R6 verb spelled out

**Decision:** No script or prose recognizes legacy KTD shapes. The extractor parses the heading contract only and reports all other section content as unrecognized (R9); the validator flags non-heading-form content as a violation (R11); a mutation or finalization surface that meets non-conforming entries runs the conversion fallback — read the section, rewrite every entry to heading form with content preserved and markers assigned per the classification test, revalidate, proceed only clean (R12). R6 now names its exact behavior: `ts-plan` SKILL.md's Phase 4.2 step and 5.1 checklist entry state the literal entry format, the required marker, and the classification test. Supersedes the legacy-carve-out clause of Requirements.D1; its remaining decisions stand.

**Why:** Legacy shapes exist only in one or two in-flight plans and will never appear again — recognition logic in scripts and prose permanently prices a transition that ends almost immediately. "Teaches" named no inspectable behavior; an implementer needs the instruction sites and their literal content.

**Source:** user, 2026-12-07 direct instruction during plan read-through

---

## Key Technical Decisions

### KTD1 [behavioral]. KTD heading contract shape

The contract, stated once in `skills/ts-plan/references/plan-sections.md`, is: H3 heading matching `### KTDn [literal|behavioral]. Title.` inside an H2 `## Key Technical Decisions` section; marker required; IDs `KTD<n>`.

Rationale: matches the Implementation Units precedent (`### U1. Title`) for discrete, titled, anchor-linkable entries; an H2 section pins the boundary the H3 entries would otherwise terminate; the marker-after-ID position matches what `extract-ktds.py` already parses. User decision, 2026-12-07 (#135 ratification).

### KTD2 [behavioral]. Spec boundary rule

For `[literal]` KTDs, `spec` is the body prose up to the first line starting with `Rationale:` (or the next heading if none); for `[behavioral]` KTDs, `spec` is the whole body.

Rationale: rationale prose inside a literal spec guarantees exact-match false failures; the `Rationale:` keyword is prose surviving plans already write; a blank-line split would cut multi-paragraph specs and fenced code blocks. User decision, 2026-12-07.

#### KTD2.D1. Spec-boundary refinement deferred to #135

**Decision:** KTD2 ships as ratified. The proposed refinements — a uniform `Rationale:` boundary across both lanes, prose clarifying the extraction-fence reading, or a separate `rationale` output field — are deferred to the #135 re-examination, which now rides Plan B (epic #247). Plan A makes no marker-specific changes beyond the ratified contract.

**Why:** The `spec` field's only machine consumer is `verify-ktd-literal.py`, whose multi-line matching is consecutive exact lines — so every literal KTD carrying a prose spec (all of them in this plan) fails the byte-match, and the lane asymmetry is inert because behavioral `spec` has no byte consumer at all. Spec shape and marker terminology are one re-examination (#135), not piecemeal fixes here; the user also holds the scheme may be a past model-management workaround no longer necessary.

**Source:** user, 2026-12-07 direct instruction during plan read-through — "let's defer any updates that are specifically about literal/behavioral tags to that future plan/update"

#### KTD2.D2. Reclassification is conformance; all scheme work stays deferred

**Decision:** This plan's KTD1–KTD3 reclassify from `[literal]` to `[behavioral]` — applying the classification test the plan itself ratifies (rule prose that multiple implementations could satisfy is behavioral). No spec-shape rule, boundary change, terminology change, or keep/rename/retire decision lands here; all of that stays deferred to #135 on Plan B. Supersedes KTD2.D1's "Plan A makes no marker-specific changes" clause; D1's deferral of refinements stands.

**Why:** As authored, every literal KTD in this plan carried rule prose that fails `verify-ktd-literal.py`'s consecutive exact-line match — the plan's own corpus violated the classification test it teaches and would have reported false mismatches on itself. Reclassification conforms the corpus to the ratified test without touching the scheme.

**Source:** user, 2026-12-07 plan read-through — scope-creep ruling, corrected to "We're specifically leaving modifying the shape/behavior to Issue 135"

### KTD3 [behavioral]. Extractor output contract

Output gains a top-level `dentries` array (`{id, parent, title, status}`) and a `warnings` array; `ktds[]` entries keep `{id, type, title, spec, files}`; `count` stays the length of `ktds[]`; error shapes and exit codes are unchanged.

Rationale: D-entries inside `ktds[]` would feed decision-log prose to literal verification and unit inlining in all three consumers; a separate array is additive and ignorable; `warnings` in JSON lets skill consumers react where stderr lines only reach the transcript. D-entry extraction as its own type is a user decision, 2026-12-07 — an implementor may need why a decision was made.

### KTD4 [behavioral]. One shared grammar module

The heading grammar and marker validation live in `scripts/lib/ktd_contract.py`, consumed by both `extract-ktds.py` and the validation script, mirroring the `lib/index_common.py` precedent.

Rationale: two independent parsers of one contract are the drift machine this plan exists to kill; a shared module makes extractor and validator accept/reject identically by construction.

### KTD5 [behavioral]. Enforcement lives in the validator, not the extractor

The extractor never parses non-heading-form content — it warns (exit 0) on unrecognized spans; the validation script fails (exit 1) on contract violations at its wiring sites, where the conversion fallback resolves them.

Rationale: unrecognized-content warnings keep verification consumers informed instead of fed silently-empty output; enforcement as a separate wired gate follows the repo's "gate greps, suites assert" split — an exit-code change in the extractor would be a false green for consumers that check only the code. Conversion, not parsing tolerance, handles non-conforming plans. Warning-not-exit posture is a user decision, 2026-12-07; no-legacy-parsing is a user decision, 2026-12-07 (KTD7.D2).

### KTD6 [behavioral]. One canonical copy, pointers everywhere

`plan-sections.md` owns the contract; every other surface (both `markdown-rendering.md` copies, CONCEPTS.md, `behavioral-ktd-verification.md`, `skills-lack-plan-ktd-validation.md`, `--help`) carries a pointer or aligned example, and the old shape is deleted in place.

Rationale: the replace-not-stack learning — a stale copy keeps the retired reading live one paragraph away; the prior format-order run proved de-facto carriers survive per-file review.

### KTD7 [behavioral]. No legacy parsing; non-conforming sections convert on encounter

No legacy parsing exists — in scripts or prose. Implemented plans are obsolete the moment they ship: historical examples of past behavior, never canon, and never converted. The extractor recognizes only the heading contract; non-heading-form content in the section is reported, never parsed. When a mutation or finalization surface (R12) encounters non-conforming entries, the conversion fallback rewrites the section to the contract — content preserved, markers assigned per the classification test with uncertain assignments flagged — and the surface proceeds only once validation passes. Amended by KTD7.D1 (implemented plans not canon) and KTD7.D2 (no legacy parsing; conversion on encounter).

Rationale: user decision (epic #247 execution rule 5); migration is scope Plan A deliberately declines, and modify-converts gives convergence without a migration pass.

#### KTD7.D1. Legacy tolerance is transitional; implemented plans are not canon

**Decision:** Implemented plans are obsolete once shipped — examples of past behavior, never canon, since formatting and standards may have changed since. Legacy-form warnings exist only for not-yet-converted in-flight plans, which convert to the heading contract when next worked (user-directed per plan) or are redesigned.

**Why:** Treating shipped plans as canon would freeze old formats as precedent; the transition converges through per-plan conversion instead of a bulk migration pass.

**Source:** user, 2026-12-07 round-1 doc-review walk-through — replaces the "warnings forever" reading of this KTD's original rationale

#### KTD7.D2. No legacy parsing; conversion on encounter

**Decision:** No script or prose recognizes legacy KTD shapes. The extractor parses the heading contract only and reports everything else in the section as unrecognized content; the validator flags it as a violation; a mutation or finalization surface that meets it runs the conversion fallback (read the section, rewrite every entry to heading form — content preserved, markers assigned per the classification test, uncertain assignments flagged to the user — revalidate, proceed only clean). Supersedes KTD7.D1's legacy-warning clause; the canon principle stands.

**Why:** Legacy shapes exist only in one or two in-flight plans and will never appear again — recognition logic in scripts and prose permanently prices a transition that ends almost immediately. Conversion-on-encounter retires the shapes the moment they are met.

**Source:** user, 2026-12-07 direct instruction during plan read-through

### KTD8 [behavioral]. Validation wiring spans every plan-mutation site

Sites: `ts-plan` 5.2 write boundary, 5.3.9 settle, Phase 0.1 editing sessions touching the KTD section; `ts-doc-review` Apply safe_auto, end-of-walk-through batch, bulk-preview end-of-batch.

Rationale: any pass that can leave a plan non-conformant must re-check it — 5.3.9 exists because doc-review edits land after the write; the 0.1 edit path never passes 5.2 at all; bulk-preview runs its own batch. Enforcement in both skills is a user decision, 2026-12-07.

### KTD9 [behavioral]. The KTD section's internal structure is closed

Inside the Key Technical Decisions section: intro prose, KTD H3 entries, D-entry H4 blocks, bold inline group headers. Any other heading is a validation failure.

Rationale: a stray H3 inside the section would silently terminate or corrupt spec extraction; declaring the structure closed makes the validator the guard rather than the extractor's tolerance.

---

## Scope Boundaries

- Bulk legacy-plan migration — declined; implemented plans are obsolete, non-canon historical examples and stay as-is, never converted. In-flight plans convert automatically when a mutation or finalization surface encounters their KTD section (R12 conversion fallback); no legacy parsing or legacy-support prose ships anywhere (KTD7.D2).
- Plan B (verification-script alignment: #153, #155, #154, #208, plus the #135 marker re-examination) and Plan C (test-debt remainder) — tracked by epic #247 as separate plans.
- `scripts/extract-gloss-map.py` implementation — owned by the 2026-12-04 read-enforcement plan; this plan only amends that plan's U3 dependency text.
- Repairing the pre-existing drift between the two `markdown-rendering.md` copies beyond the KTD anatomy line (ts-brainstorm's copy lacks unrelated rules) — recorded as a residual, not fixed here.
- `verify-ktd-literal.py` and the normalization policy — untouched (Plan B).

### Deferred to Follow-Up Work

- A ts-compound-refresh pass over the KTD-related solutions documents after Plans A–C land, to re-sync learnings with the new contract.
- Marker re-examination (#135): literal/behavioral terminology, `spec`-field shape rules (prose specs cannot pass consecutive exact-line matching), and whether the marker mechanism is a retired model-management workaround — keep / rename / retire all live. Rides Plan B (KTD2.D1).

---

## Risks & Dependencies

- Two-parser drift re-emerges if either script grows format logic outside `scripts/lib/ktd_contract.py` — mitigated by KTD4 and by cross-fixtures asserting both scripts agree on the same corpus.
- The 2026-12-04 read-enforcement implementation (not yet started) sequences against this plan: if it lands after Plan A, its `extract-gloss-map.py` work inherits the amended U3 text; if before, it needs a one-line alignment to the new shape set. The U3 amendment (R15) is the same change either way.
- Unrecognized-content warnings appear only on not-yet-converted in-flight plans and disappear as each converts on encounter (KTD7.D2) — consumers' one-sentence warning handling (R14) keeps them signal, not spam.
- `ts-brainstorm`'s `markdown-rendering.md` copy diverges from `ts-plan`'s beyond the KTD line; editing only the KTD anatomy line leaves the drift visible but contained.
- Plans authored before #135 resolves can still carry prose-spec `[literal]` KTDs — the classification test is taught (R6) but unenforced (the validator checks form only), so literal verification against such plans reports false mismatches. Known and deferred (#135 rides Plan B; KTD2.D1/KTD2.D2); verifiers treat script-fail on prose-spec `[literal]` KTDs as expected, not as findings. In-flight plans converting on encounter are covered — R12 assigns markers per the classification test.

---

## System-Wide Impact

- Cross-skill propagation: `ts-brainstorm` (markdown-rendering copy), `ts-doc-review` (three edit passes gain validation wiring), `ts-verify-implementation` / `ts-work` / `ts-pr-fix-findings` (warning handling, re-emission compaction) — consumer declarations in `plan-sections.md` and `markdown-rendering.md` must name every cross-reading skill whose behavior this changes.
- Pre-commit and CI unchanged mechanically (no new hooks; the validation script is skill-invoked, not gate-wired) — but `verify-script-refs.sh` will gate every new `${CLAUDE_PLUGIN_ROOT}` invocation this plan adds, so references must be guarded from the first edit.

---

## Acceptance Examples

- AE1. A plan whose Key Technical Decisions section exists but contains only intro prose: extraction returns `count: 0`, a warnings-array entry and stderr line naming the empty section, exit 0 — not silent emptiness.
- AE2. A plan mixing a heading-form KTD3 with a non-heading-form entry: the non-conforming entry is not extracted — a warning names it with its position; `count` counts heading-form entries only. A mutation surface encountering this plan converts the section per R12's fallback before proceeding.
- AE3. A superseded D-entry (`#### ~~KTD2.D1.~~ Old ruling` with `Status:` first line): extracts into `dentries` with `status: superseded`, its body excluded from KTD2's spec, its replacement resolvable via the status pointer.
- AE4. `ts-doc-review` opens an in-flight plan whose KTD section still uses non-heading-form entries: the pre-pass baseline fails validation naming them; the conversion fallback rewrites the whole section to heading form (content preserved, uncertain markers flagged to the user); re-validation passes; the pass proceeds and its own edits stay conformant.
- AE5. A converting plan's prose-spec KTD entry (no marker, rule-prose body) converts to heading form with the `[behavioral]` marker per the classification test; a byte-block entry (regex, snippet, exact string) converts with `[literal]`; uncertain assignments flag to the user rather than defaulting.

---

## High-Level Technical Design

```mermaid
flowchart TB
  subgraph contract["Contract (single owner)"]
    PS["plan-sections.md<br/>(heading grammar + boundary test)"]
  end
  subgraph consumers["Shared tooling"]
    LIB["scripts/lib/ktd_contract.py"]
    EXT["extract-ktds.py<br/>(extract + warn)"]
    VAL["validate-ktd-format.py<br/>(enforce, exit 0/1)"]
  end
  subgraph sinks["JSON consumers"]
    VI["ts-verify-implementation"]
    WO["ts-work"]
    PF["ts-pr-fix-findings"]
  end
  subgraph mutation["Plan-mutation sites"]
    TP["ts-plan 5.2 / 5.3.9 / 0.1-edit"]
    DR["ts-doc-review safe_auto /<br/>walk-through / bulk-preview"]
  end
  PS --> LIB
  LIB --> EXT
  LIB --> VAL
  EXT -->|"ktds, dentries, warnings"| VI & WO & PF
  VAL -->|"pass/fail"| TP & DR
  TP -->|"writes/edits plan"| PLANDOC[(plan document)]
  DR -->|"edits plan (conversion fallback)"| PLANDOC
  PLANDOC --> EXT & VAL
```

The grammar flows one way — contract text to shared module to both tools — and every mutation site re-validates the document it touched.

---

## Implementation Units

### U1. Canonical contract and durable definitions

**Goal:** `plan-sections.md` owns the full KTD heading contract (KTD1 shape, KTD2 spec boundary, H2 pin, closed internal structure, bold-header grouping, D-entry exemption) and the KTD/Requirement boundary test (R2, R3); CONCEPTS.md gains the Requirement entry and updated KTD entries (R1); consumer declarations updated for every cross-reading skill.
**Requirements:** R1 (Requirement entry in CONCEPTS.md), R2 (boundary test), R3 (boundary scope clause), R4 (heading contract ownership).
**Dependencies:** none.
**Files:** `skills/ts-plan/references/plan-sections.md`, `CONCEPTS.md`.
**Approach:** Rewrite the KTD guidance in place (replace-not-stack, KTD6); the boundary test cites `docs/solutions/behavioral-ktd-verification.md` for authoring rules rather than restating them; CONCEPTS.md entries stay glossary-shaped with ownership pointers (no implementation detail).
**Patterns to follow:** Existing `*Consumed by ts-doc-review*` declaration lines in `plan-sections.md`; the D-entry contract section's owner-with-pointers shape.
**Test scenarios:** None — markdown guidance; conformance is enforced downstream by U3/U4 tooling.
**Verification:** No surface in the repo states, recognizes, or tolerates a non-heading-form KTD entry — unrecognized content is reported, never parsed; the boundary test appears in `plan-sections.md` (single owner). CONCEPTS.md entries stay high-level per its charter — implementation detail belongs in `docs/` standards documents, so no boundary-test pointer is added there.

#### U1.D1. CONCEPTS.md stays high-level — no boundary-test pointer

**Decision:** U1's (canonical contract) verification no longer requires a boundary-test pointer in CONCEPTS.md; `plan-sections.md` is the single owner. CONCEPTS.md carries concepts only; implementation detail that needs documenting lands in a standards document under `docs/`.

**Why:** The Requirement entry is conceptual; a pointer to a skill-reference contract in the glossary would drag implementation navigation into a concepts file.

**Source:** user, 2026-12-07 round-1 doc-review walk-through — redirect of review agent Coherence's proposal (finding 10)

### U2. Secondary format surfaces aligned

**Goal:** Every non-owner surface states the new contract by pointer or aligned example with the old shape deleted in place; the ts-plan markdown-rendering copy's consumer declaration names every cross-reading skill whose KTD behavior this plan changes.
**Requirements:** R5 (format surfaces aligned by pointer), R6 (ts-plan SKILL.md authoring instructions for the marker).
**Dependencies:** U1 (canonical contract text to point at).
**Files:** `skills/ts-plan/references/markdown-rendering.md`, `skills/ts-brainstorm/references/markdown-rendering.md`, `docs/solutions/behavioral-ktd-verification.md`, `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md`, `skills/ts-plan/SKILL.md` (Phase 4.2 deferral text and 5.1 checklist entry for the marker requirement, R6).
**Approach:** The ts-plan markdown-rendering copy's "Key Technical Decisions" anatomy bullet becomes the H3 contract pointer; the ts-brainstorm copy keeps its documented bold-plus-rationale shape (brainstorm Key Decisions are outside the contract per R3) and gains a pointer noting the H3 contract governs plan documents only; the ts-plan copy's `*Consumed by*` declaration is updated to name the validator-wired, warning-handling skills; `behavioral-ktd-verification.md` examples rewritten and connected to the one-marker-per-heading rule (mixed KTDs split at authoring — now mechanically forced); `skills-lack-plan-ktd-validation.md` §3 superseded to describe unrecognized-content warnings (no legacy parsing exists); `ts-plan` SKILL.md's Phase 4.2 step and 5.1 checklist entry state the literal entry format, the required marker, and the classification test per R6.
**Patterns to follow:** The consumer-declaration + guarded-cross-read pattern from the section-order rule.
**Test scenarios:** None — guidance surfaces; verified by the U6 enumeration sweep.
**Verification:** Repo-wide grep for KTD format enumerations (`**KTD`, `- KTD`, `KTD-N`, bold-heading examples) returns only owner text and historical plan bodies; the ts-plan markdown-rendering consumer declaration names every cross-reading skill this plan changes.

#### U2.D1. Brainstorm copy keeps its shape; declaration ownership assigned

**Decision:** The ts-brainstorm markdown-rendering copy's KTD anatomy bullet keeps the documented bold-plus-rationale shape with a plan-documents-only pointer (R3's carve-out); the ts-plan copy's consumer-declaration update is assigned to U2 (secondary format surfaces).

**Why:** Uniformly pointing both copies at the plan H3 contract would teach brainstorm authors a marked-heading shape on a surface the boundary test excludes; the declaration edit otherwise falls between U1's reach and U2's scope, invisible to every later gate.

**Source:** user, 2026-12-07 approved review agent Documentation's and Feasibility's proposals (findings 3, 12) in the round-1 walk-through

### U3. Shared grammar module and extractor rewrite

**Goal:** `scripts/lib/ktd_contract.py` implements the heading grammar once; `extract-ktds.py` is rewritten onto it, gaining `dentries`, `warnings`, the `Rationale:` spec boundary, match-then-judge markers, and the empty-section warning while preserving the CLI/exit/error contract.
**Requirements:** R7 (heading parse and spec boundary), R8 (dentries array), R9 (unrecognized-content warnings, no silent zeros), R10 (fleet help contract), R5 (--help contract pointer), R13 (test coverage).
**Dependencies:** U1 (contract text is the grammar's specification).
**Files:** `scripts/lib/ktd_contract.py` (new), `scripts/extract-ktds.py`, `tests/scripts/test_extract_ktds.py`, `tests/scripts/test_ktd_contract.py` (new).
**Approach:** Grammar module holds the heading regexes, marker/ID judgment, and unrecognized-content classification; the rewritten `--help` states the heading contract by pointer (R5) — no legacy forms appear anywhere in it; extractor keeps `find_ktd_section` (H2-pinned per KTD1), stops spec at `Rationale:`/next-heading for literal KTDs, bounds D-entry bodies at headings (killing the blank-line-bullet fabrication defect parked under #135), reports all non-heading-form section content as unrecognized — never parsing it (KTD7.D2) — and emits both stderr warnings and the JSON `warnings` array.
**Execution note:** Extend the existing suite in place; explicitly update the pinned tests that flip — non-D-entry H4 append behavior, list-KTD-after-D-entry extraction, and legacy-list recognition (inverted: legacy entries now warn as unrecognized content instead of parsing) — so the implementer treats those flips as planned, not regressions.
**Patterns to follow:** `scripts/lib/index_common.py` (shared-lib shape), `tests/scripts/test_update_indexes.py` (importlib bootstrap), the fleet-help contract in `tests/scripts/test-fleet-help.sh`.
**Test scenarios:** Heading-form KTD literal with `Rationale:` split (spec excludes rationale) and without (spec runs to next heading); behavioral whole-body spec; multi-paragraph and fenced-code-block literal specs; D-entry extraction (`{id, parent, title, status}`) with superseded struck-through headings and non-KTD parents; D-entry body excluded from parent spec; non-heading-form KTD entry is not extracted and warns as unrecognized content with position; unknown marker value (`[behavioural]` typo) warns and defaults rather than dropping; missing title or trailing period warns rather than drops; empty section warns with `count: 0`; no section keeps the `note` shape exit 0; `--help`/`-h` before argument validation, `Usage` stdout, empty stderr; missing argv and unreadable-file error shapes unchanged; `count` counts `ktds[]` only; blank-line bullet inside a D-entry body does not fabricate a KTD; mixed document per AE2 — a non-heading-form entry beside a heading-form KTD3: only the heading-form entry extracts, the other warns as unrecognized, `count` counts heading-form entries only; dangling D-entry parent (parent KTD absent from the document) extracts into `dentries` with a warning, not dropped.
**Verification:** Full pytest run green; every plan currently in `docs/plans/` extracts without silent zeros (unrecognized-content warnings expected on not-yet-converted plans); fleet-help suite green.

#### U3.D1. --help ownership and two added scenarios

**Decision:** U3 (extractor rewrite) owns the `--help` contract-pointer surface (R5), and its test list gains the AE2 mixed-document scenario and the dangling-parent warn scenario.

**Why:** The `--help` deliverable fell between U2 (no script files) and U3 (file already in scope); the two scenarios are the only pinning of AE2's and R8's warn-not-drop behavior, which an extractor matching one form and stopping would otherwise fail silently.

**Source:** user, 2026-12-07 approved review agent Coherence's and Test-documentation's proposals (findings 8, 11) in the round-1 walk-through

### U4. Validation script and ts-plan wiring

**Goal:** `scripts/validate-ktd-format.py` enforces the contract via the shared grammar; `ts-plan` invokes it at 5.2 (immediately after write, before the "Plan written" confirmation), 5.3.9, and Phase 0.1 editing sessions touching the KTD section.
**Requirements:** R11 (validation script), R12 (mutation-site wiring, ts-plan half), R13 (test coverage).
**Dependencies:** U3 (shared grammar module).
**Files:** `scripts/validate-ktd-format.py` (new), `tests/scripts/test_validate_ktd_format.py` (new), `tests/scripts/test-fleet-help.sh` (fleet list), `skills/ts-plan/SKILL.md`, `skills/ts-plan/references/plan-handoff.md`.
**Approach:** Validator takes a document path, outputs JSON on stdout (violations with rule names, line numbers, repo-relative path), exits 0 conformant/1 violations, file errors per the extractor precedent; D-entries marker-exempt; guarded `${CLAUDE_PLUGIN_ROOT}` invocation with visible error and manual fallback (eyeball against the `plan-sections.md` contract, recorded as advisory); fix-and-revalidate loop pinned at 5.2 — non-heading-form violations resolve via the R12 conversion fallback, then revalidate.
**Patterns to follow:** `scripts/validate-index-standards.py` (channel and exit semantics), gate wiring language in `plan-handoff.md` 5.3.9.
**Test scenarios:** Conformant heading-form section passes (exit 0); unmarked heading-form KTD, malformed heading, H3-level KTD section, stray heading of any level that is not a KTD H3 or D-entry H4, dangling D-entry parent each fail with rule-named violation; D-entry without marker passes; absent Key Technical Decisions section and intro-only section validate clean (exit 0 with note); a section containing non-heading-form KTD content fails with rule-named violations (at wiring sites the R12 conversion fallback resolves them, then revalidates clean); missing document → JSON error exit 1; shared fixture corpus over which `extract-ktds.py` and `validate-ktd-format.py` are asserted to accept/reject identically (two-parser drift guard); `--help` contract per fleet standards; INDEX regeneration leaves `scripts/INDEX.md` accurate (auto via pre-commit).
**Verification:** `detect-coverage-gaps.sh` reports no gap; suite and fleet-help green; `ts-plan` SKILL.md names all three invocation sites.

#### U4.D1. Validator nil case, generalized stray-heading rule, cross-fixture guard

**Decision:** The validator exits 0 with a note on documents with no Key Technical Decisions section (and intro-only sections), the stray-heading failure generalizes to any heading that is not a KTD H3 or D-entry H4, and U4's (validation wiring) tests gain a shared fixture corpus asserting extractor and validator agree.

**Why:** The absent section is the validator's most common input (Lightweight plans) and a false red there is unrepairable by the fix loop; KTD9's closed structure was unguarded below H3 as enumerated; the Risks section promised a cross-fixture guard nothing built.

**Source:** user, 2026-12-07 approved review agent Test-documentation's, Feasibility's, and Coherence's proposals (findings 5-7) in the round-1 walk-through

### U5. ts-doc-review wiring and consumer alignment

**Goal:** `ts-doc-review`'s three edit passes validate, run the conversion fallback on non-conforming sections, and apply modify-converts (#135 Q4); the three extractor consumers handle warnings; `ts-verify-implementation` compacts multi-paragraph specs in its re-emission format.
**Requirements:** R12 (mutation-site wiring, ts-doc-review half), R14 (consumer warning handling and re-emission compaction).
**Dependencies:** U4 (validator exists), U2 (surfaces state the contract).
**Files:** `skills/ts-doc-review/references/synthesis-and-presentation.md`, `skills/ts-doc-review/references/walkthrough.md`, `skills/ts-doc-review/references/bulk-preview.md`, `skills/ts-verify-implementation/SKILL.md`, `skills/ts-work/SKILL.md`, `skills/ts-pr-fix-findings/SKILL.md`.
**Approach:** Each mutation pass runs guarded validation before its edits (baseline) and again at its end — a baseline failing on non-heading-form content triggers the R12 conversion fallback first (section rewritten to heading form, uncertain markers flagged to the user, revalidated clean), then any warning or violation newly present after the pass fails and is repaired in-pass; every KTD the pass creates or modifies is written in heading form with an explicit marker. Consumer skills get the one-sentence warning meaning, with zero-KTDs changing behavior (surface malformation, do not silently skip verification). Re-emission compaction: title plus first sentence plus pointer to the full spec; the example emits `KTD<n>` IDs per R4.
**Patterns to follow:** The `Source: user` conflict guard and D-entry emission wiring already in the safe_auto pass; existing `KTD obligations carry over` language in `walkthrough.md`.
**Test scenarios:** None — skill instruction text; verified by U6 dry-run.
**Verification:** Each of the three passes names the validation step, the conversion fallback, and the modify-converts rule; each consumer file carries the warning sentence.

#### U5.D1. Pre/post baseline mechanism; KTD-n re-emission IDs

**Decision:** Pass-introduced non-conformance is detected by a pre-pass baseline validation run differenced against the post-pass run; the re-emission example rewrites to `KTD<n>` IDs, removing the retired `KTD-N` token from ts-verify-implementation.

**Why:** A stateless shape validator cannot tell a pass-created legacy entry from a pre-existing one, so the modify-converts rule was undetectable as written; the hyphenated token would survive in the one consumer surface this plan edits and fail U2's own sweep.

**Source:** user, 2026-12-07 approved review agent Feasibility's, Scope-guardian's, and Documentation's proposals (findings 1, 9) in the round-1 walk-through

### U6. Cross-plan amendment and end-to-end verification

**Goal:** Amend the 2026-12-04 read-enforcement plan's U3 shape-set dependency; run the enumeration sweep and an end-to-end dry run proving the whole chain.
**Requirements:** R15 (cross-plan amendment).
**Dependencies:** U1–U5 (all prior units — the sweep verifies their combined output).
**Files:** `docs/plans/2026-12-04-001-fix-doc-review-read-enforcement-plan.md`, this plan (any D-entries from execution).
**Approach:** Amend that plan per the D-entry amendment contract — update KTD5's text and its U3 Approach shape list in place to the heading contract, append the D-entry (plans are mutable, D-entries append as decisions arrive), add glossed pointers at KTD5 and U3. Then: repo-wide grep sweep for retired-format enumerations (per U2 verification); extract-and-validate dry run over every plan currently in `docs/plans/` recording warnings (implemented plans are historical examples, not canon — unrecognized-content warnings expected on not-yet-converted plans; the dry run reports and never converts — conversion happens only at mutation sites, per KTD7.D2); a simulated doc-review pass on a plan with non-conforming entries exercising the conversion fallback, re-validated clean.
**Patterns to follow:** KTD5.D1 in the 2026-12-04 plan (established amendment pattern).
**Test scenarios:** None — verification unit.
**Verification:** Sweep returns only owner/historical hits; dry run produces no silent zeros; conversion-fallback simulation validates clean; amendment D-entry present with Source and Why; KTD5 text and the U3 shape list carry the heading contract with glossed pointers at both sites.

#### U6.D1. Amendment lands in place; dry run treats plans as historical

**Decision:** The 2026-12-04 amendment updates KTD5's text and the U3 shape list in place with pointers (not append-only), and the dry run treats plans as historical examples rather than canon.

**Why:** An append-only amendment leaves the retired shapes live in the text implementers actually read; shipped plans reflect past standards and must not gate or define current behavior.

**Source:** user, 2026-12-07 approved review agent Documentation's proposal (finding 2) with the user's canon rule (finding 6 rider) in the round-1 walk-through

#### Units.D1. Requirement-to-unit trace completed

**Decision:** U2 (secondary format surfaces) claims R6 (ts-plan SKILL.md marker teaching) on its Requirements line; U3 (extractor rewrite) and U4 (validation script and ts-plan wiring) each claim R13 (test coverage), mirroring how R12 (mutation-site wiring) already spans U4 and U5.

**Why:** The per-unit Requirements lines read as exhaustive; R6 and R13 were implemented by unit Files lists but assigned to no unit, so the trace looked like deliberate scope cuts rather than omissions.

**Source:** review agent Coherence, 2026-12-07 round-1 doc review

---

## Sources & Research

- #135 decision comment (2026-12-07) — the ratified scheme this plan implements; #245, #246, #131, #121 (work items); epic #247 (sequencing rules); #239 plan U3/KTD5 (gloss-map dependency).
- `docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md` — one-canonical-copy ownership, replace-not-stack, de-facto carrier sweep (KTD6, U2, U6).
- `docs/solutions/architecture-patterns/doc-review-gloss-rule-dentry-emission.md` — D-entry boundary: separate type, body never leaks into parent spec, ledger suppression (marker exemption).
- `docs/solutions/tooling-decisions/compliance-gate-scope-classification.md` — "gate greps, suites assert"; false-green/false-red resolution behind KTD5's enforcement split.
- `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md` — extractor's founding contract and consumers; §3 supersession scope.
- `docs/solutions/tooling-decisions/claude-code-plugin-script-path-resolution.md` — `${CLAUDE_PLUGIN_ROOT}` guarded-invocation tier for all new skill-side references.
- `docs/standards/script-standards.md`, `docs/standards/testing-standards.md` — script tiers, fleet-help contract, test naming and coverage rules for U3/U4.
- `docs/pull_requests/229_002-remediation-plan.md` — the parked blank-line-bullet fabrication defect U3's heading-bounded D-entry bodies fix.
