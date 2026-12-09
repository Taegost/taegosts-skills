---
title: "fix: KTD heading contract, Requirement definition, and extractor rewrite"
type: fix
date: 2026-12-07
---

# fix: KTD heading contract, Requirement definition, and extractor rewrite

## Summary

Implements the authoring-side half of the #135 decisions — the morning ratification (heading contract, KTD/Requirement boundary, extractor rewrite) as amended by the evening ruling that removes the `[literal]`/`[behavioral]` tag scheme entirely (Global.D1): KTD plan entries become markerless H3 headings `### KTDn. Title`, owned by one canonical contract, "Requirement" gains a durable definition and a pinned KTD/Requirement boundary, the KTD extractor is rewritten onto a shared heading grammar (with D-entries as their own entry type and loud warnings replacing silent zeros), and the heading contract is enforced by a validation gate wired into every surface that finalizes or mutates plan content (status-only updates exempt). Legacy parsing is removed outright: non-heading-form entries are reported, never parsed, and a conversion fallback rewrites a non-conforming section when a surface encounters it. Closes #245, #246, #131, #121.

---

## Problem Frame

The #135 decisions (2026-12-07) changed the KTD authoring contract: the morning ratification settled the H3 heading contract, the KTD/Requirement boundary, and the extractor rewrite; the evening ruling removed the `[literal]`/`[behavioral]` tag scheme entirely — no marker slot, no type field, single-lane verification (Global.D1). Today nothing implements either: KTD entries appear in multiple incompatible shapes across surviving plans (list forms with and without markers, hyphenated IDs, bold-paragraph headings, colon form), the authoring guidance in `skills/ts-plan/references/plan-sections.md` states an entry shape no plan uses, and `scripts/extract-ktds.py` accretes regex alternatives chasing the drift — failing silently (empty output, no warning) on unmatched forms (#121) while its marker parsing targets a scheme that no longer exists (#131's marker parsing — dissolved by the removal; its enforcement half closes via the validation gate). CONCEPTS.md defines KTD three ways but never defines Requirement, the concept that names a plan's acceptance surface. The decisions also bind `ts-doc-review`: its fix pass edits plans, so every KTD it touches must carry the contract — today it has no such instruction and no check.

---

## Requirements

**In short:** Fifteen requirements in five groups — Requirement/KTD boundary definitions (#246), the markerless heading contract (#245), the extractor rewrite with loud warnings (#121), the wired validation gate (#131), and tests/consumer alignment — amended across five review rounds by a sixteen-entry decision ledger.

### Definitions and boundary (closes #246)

- R1. CONCEPTS.md carries a Requirement entry — stakeholder-owned, states what must be true after the work ships, carries no rationale, verified against the shipped result — and an updated KTD entry naming planner ownership and the decision-plus-rationale-plus-rejected-alternatives shape, with the tag scheme's vocabulary removed; the Literal KTD and Behavioral KTD entries are deleted (#135 evening ruling). The "unmarked KTDs default to `[literal]`" sentence is replaced, not annotated. The Normalization Policy entry rides its doc's deletion in Plan B.
- R2. `skills/ts-plan/references/plan-sections.md` states the KTD/Requirement boundary test — reviewer-checkable end state demanded by the stakeholder → Requirement; choice among alternatives the implementer must not revisit → KTD; both → split into two entries — cross-referencing `docs/solutions/behavioral-ktd-verification.md` for the detailed authoring rules instead of restating them.
- R3. The boundary test carries a scope clause: it governs plan documents' Requirements and KTD sections only; brainstorm Key Decisions (a separate bold, unmarked surface) are outside it.

### Heading contract (closes #245 format scope)

- R4. `plan-sections.md` is the single canonical owner of the KTD entry contract: every KTD is an H3 heading `### KTDn. Title` inside an H2 Key Technical Decisions section; no marker slot exists (#135 evening ruling — the `[literal]`/`[behavioral]` tags are removed entirely); IDs are `KTD<n>` (the hyphenated `KTD-1` form is retired); D-entries remain H4 headings; sub-grouping inside the section uses bold inline headers, never headings (H4 is reserved for D-entries).
- R5. Every other format-carrying surface states the contract by pointer or alignment, with the old shape removed in place (replace-not-stack): both `markdown-rendering.md` copies (`skills/ts-plan/references/`, `skills/ts-brainstorm/references/`), the CONCEPTS.md KTD entries, `docs/solutions/behavioral-ktd-verification.md` examples, `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md` §3 and §5 (its lane-based consumer descriptions aligned to the single-lane contract), `scripts/extract-ktds.py --help`, and `scripts/build-pr-body.sh`'s KTD collection block (with `tests/scripts/test-build-pr-body.sh` fixtures).
- R6. `ts-plan`'s SKILL.md authoring instructions (the Phase 4.2 KTD-writing step and the 5.1 checklist entry) state the literal entry format `### KTDn. Title` — byte-compatible with what the extractor parses — so an author following only `ts-plan` instructions emits correct entries. The marker-and-classification-test teaching this requirement originally carried is removed with the tag scheme; #131's marker-teaching dissolves — no marker convention remains to teach (#135 evening ruling) — and its enforcement half closes via the validation gate (R11, R12).

### Extractor rewrite (closes #121)

- R7. `scripts/extract-ktds.py` parses the heading contract via a shared grammar module: KTD H3 entries extract `{id, title, spec, files}` — no `type` field, no marker parsing, no unmarked-KTD default (#135 evening ruling) — with `spec` spanning the whole body (reserved-shape spans excepted — they warn per R9, never join the spec); spec text never includes D-entry H4 bodies.
- R8. D-entry H4 headings extract into a separate top-level `dentries` array (`{id, parent, title, status, superseded_by}`) — never inside `ktds[]`; the scan is document-wide: D-entry H4 headings are collected from the whole plan document, not only inside the Key Technical Decisions section — section-local entries (`Requirements.D*`, `Units.D*`) live under the sections they amend — outside the Key Technical Decisions section — and plan-wide entries (`Global.D1`) live in the KTD section per the placement convention; all of them extract into `dentries`, so every permitted `superseded_by` target is present and resolvable, while KTD H3 extraction stays scoped to the Key Technical Decisions section (`find_ktd_section`, fence-aware — Requirements.D15); `parent` tolerates non-KTD prefixes (plan-wide entries such as `Global.D1`); `status` carries the Status line's normalized kind, and superseded (struck-through) entries carry a `superseded_by` pointer parsed from the Status line (null on active entries), keeping the replacement resolvable; dangling parents are reported as warnings, not dropped. `count` continues to mean the number of `ktds[]` entries.
- R9. No legacy parsing exists — the extractor recognizes only the heading contract. Content inside the Key Technical Decisions section that is not a KTD H3, D-entry H4, or intro prose is not extracted: each such span produces a stderr warning and a structured `warnings`-array entry in the JSON output (kind `unrecognized-content`, with position); inside the section, a non-heading line whose first content token — after an optional list marker (`-`/`*`) or bold marker (`**`) — is `KTD<n>` immediately followed by a separator (`.`, `:`, `—`) and then whitespace, a closing bold marker, or end of line is unrecognized content of kind `legacy-shaped` (a `KTD<n>.D<m>` D-entry reference is not the reserved shape — the separator is followed by more ID text, not whitespace; lines inside fenced code blocks are never classified — fenced bodies stay part of the enclosing spec, Requirements.D13) — it warns and is never extracted, never counted as intro prose, and never absorbed into a preceding heading's `spec` (spec lists are preserved as spec whenever no list item begins with that reserved shape); a section that yields zero entries warns; exit codes and error shapes are unchanged from the current contract; a malformed heading (missing title, non-`KTD<n>` ID) warns rather than silently dropping the entry.
- R10. The fleet `--help` contract is preserved: `--help`/`-h` answered before argument validation, `Usage` on stdout, nothing on stderr, documented exit codes, executable bit — warnings never fire during `--help`.

### Enforcement (closes #131 enforcement half)

- R11. A new Python validation script (validate-*.py pattern) checks a plan document against the shared grammar: malformed heading-form KTD, non-H2 KTD section, any heading inside the section that is not a KTD H3 or a D-entry H4 (KTD9's closed structure; headings inside fenced code blocks excepted — fenced content is spec, never section structure, Requirements.D15), non-heading-form KTD content, and dangling D-entry parent (a `KTD<n>`-prefixed parent with no matching KTD H3; plan-wide prefixes such as `Global.D1` never dangle; the check runs over the same document-wide D-entry set R8 collects — same grammar module, KTD4 — so extractor and validator agree on scan scope) each fail validation, each violation carrying a class — convertible (non-heading-form content, malformed heading-form entries) or structural (non-H2 section, stray heading, dangling parent); a document with no Key Technical Decisions section validates clean (exit 0, empty violations, a note mirroring the extractor's no-section shape); output is JSON on stdout with exit 0/1.
- R12. Validation is wired into every skill surface that finalizes or mutates a plan document: `ts-plan` Phase 5.2 (immediately after write), the 5.3.9 settle point (post-doc-review), and Phase 0.1 content-editing sessions — every edit session, whatever it touches (Requirements.D14; status-only mutations stay exempt per the clause below); `ts-doc-review`'s Apply safe_auto pass, walk-through Defer append, end-of-walk-through batch, and bulk-preview end-of-batch pass (Requirements.D16). Status-only mutations — a pass that changes nothing in the plan document except its `status` field (`ts-work` or `ts-do-work-loop` marking a plan completed) — are exempt from validation wiring; content mutations by any surface remain covered. Wiring at each site is one guarded `${CLAUDE_PLUGIN_ROOT}` invocation (visible error and defined manual fallback: agent checks the KTD section against the `plan-sections.md` contract, recorded as an advisory) plus one instruction — act on the validator's classification. Convertible violations trigger the conversion fallback: the surface reads the section and rewrites every non-conforming entry into heading form — title, spec, and rationale preserved as written when possible — then re-runs validation and proceeds only once clean. When one validation run reports both classes, the surface applies the conversion fallback for all convertible violations and re-runs validation *before* evaluating structural violations; only structural violations that remain after conversion surface as the visible blocking error (a dangling parent whose parent H3 the conversion creates is cleared, never blocked). Structural violations surface as a visible blocking error to the user instead of looping; doc-review passes record pre-existing structural violations rather than failing the pass on them. Each doc-review mutation pass runs the validator once before its edits and once after; any warning or violation newly present after the pass is repaired in-pass. Every KTD `ts-doc-review` creates or modifies carries the heading form (#135 Q4). Resolution logic lives in the validator's classification, not in per-site skill prose.

### Tests and alignment

- R13. `tests/scripts/test_extract_ktds.py` is extended for the rewrite — including the tests whose pinned premises flip (non-D-entry H4 append behavior, list-KTD-after-D-entry extraction, legacy-list recognition — inverted to unrecognized-content warnings) — plus dedicated suites for the validation script and the grammar module (`test_ktd_contract.py`), the new script added to the `test-fleet-help.sh` fleet list, and `detect-coverage-gaps.sh` reporting no gap for either script.
- R14. The three extractor consumers (`ts-verify-implementation`, `ts-work`, `ts-pr-fix-findings`) each gain one sentence instructing what a warning means, with the zero-KTDs warning changing consumer behavior (surface the malformation instead of silently skipping verification); `ts-verify-implementation`'s structured re-emission format compacts multi-paragraph specs (title plus first sentence plus pointer) instead of assuming line-shaped specs, and its example rewrites to un-hyphenated `KTD<n>` IDs (e.g. `KTD3: ...`), removing the retired `KTD-N` notation from the file. Its lane-classification block and literal-script verification step are deleted in the same edit, along with ts-work's marker-classification block (the `ktds` type-marker sentence, literal/behavioral handling rules, and no-marker-defaults-to-literal line) and the lane instructions in ts-verify-implementation's four reference files (`references/agents/completeness-verifier.md`, `references/agents/correctness-verifier.md`, `references/agents/scope-verifier.md`, `references/subagent-template.md`) — the extractor no longer emits `type`, so every KTD is verified by subagent judgment (single lane, #135 evening ruling); deleting the script and policy files themselves rides Plan B.
- R15. `docs/plans/2026-12-04-001-fix-doc-review-read-enforcement-plan.md` U3's shape-set dependency (it pins the old bold-form KTD example and mirrors the extractor's recognized shapes for `extract-gloss-map.py`) is amended per the D-entry amendment contract — KTD5's text, the U3 shape list, and the U3 test scenarios updated in place to the heading contract (retired-form recognition cases inverted to unrecognized-content warnings so Approach and scenarios agree), the D-entry appended, glossed pointers at both sites — so the not-yet-implemented gloss-map work inherits the new grammar.

#### Requirements.D1. Round-1 review amendments to Enforcement and Tests requirements

**Decision:** R11 (validation script) scopes its failure set to heading-form entries with recognized legacy forms warning during the transition, generalizes the stray-heading rule to KTD9's closed structure, and pins the absent-section clean-exit case; R12 (mutation-site wiring) specifies the pre/post-pass baseline mechanism; R13 (test coverage) enumerates the grammar-module suite; R14 (consumer alignment) rewrites the re-emission example to `KTD<n>` IDs; R15 (cross-plan amendment) requires the in-place text update with pointers, not append-only.

**Why:** Each requirement as written either contradicted its own unit's pinned tests, promised a mechanism or guard nothing built, or left the requirement-to-deliverable trace incomplete — an implementer coding from the requirement alone would under-deliver or fail their own verification.

**Source:** user, 2026-12-07 approved review agent Coherence, Feasibility, Test-documentation, Scope-guardian, and Documentation proposals in the round-1 doc-review walk-through

#### Requirements.D2. Legacy parsing removed; conversion on encounter; R6 verb spelled out

**Decision:** No script or prose recognizes legacy KTD shapes. The extractor parses the heading contract only and reports all other section content as unrecognized (R9); the validator flags non-heading-form content as a violation (R11); a mutation or finalization surface that meets non-conforming entries runs the conversion fallback — read the section, rewrite every entry to heading form with content preserved and markers assigned per the classification test, revalidate, proceed only clean (R12). R6 now names its exact behavior: `ts-plan` SKILL.md's Phase 4.2 step and 5.1 checklist entry state the literal entry format, the required marker, and the classification test. Supersedes the legacy-carve-out clause of Requirements.D1; its remaining decisions stand.

**Why:** Legacy shapes exist only in one or two in-flight plans and will never appear again — recognition logic in scripts and prose permanently prices a transition that ends almost immediately. "Teaches" named no inspectable behavior; an implementer needs the instruction sites and their literal content.

**Source:** user, 2026-12-07 direct instruction during plan read-through

#### Requirements.D3. Validator classifies violations; wiring prose stays minimal

**Decision:** R11's (validation script) validator emits a class with every violation — convertible (non-heading-form content, malformed heading-form entries) or structural (non-H2 section, stray heading, dangling parent) — and R12's (mutation-site wiring) wiring at each site is one guarded invocation plus one instruction: act on the classification (convertible triggers the conversion fallback; structural surfaces as a visible blocking error, recorded as pre-existing by doc-review passes).

**Why:** R12 as written embedded resolution logic in skill prose — heavy token cost for mechanical judgments — and defined no path for structural violations, so the 5.2 fix-and-revalidate loop could deadlock; scripts carry mechanical correctness, skills use them as guidance.

**Source:** user, 2026-12-07 round-2 walk-through — reformulated per user clarification: "There should be one or more scripts that check each section for mechanical correctness against the standards"

#### Requirements.D4. Lane deletion extends to ts-work and the verifier contracts

**Decision:** R14 (consumer alignment) and U5 (ts-doc-review wiring) delete ts-work's marker-classification block and the lane instructions in ts-verify-implementation's four reference files (completeness-verifier, correctness-verifier, scope-verifier, subagent-template) in the same edit as SKILL.md's lane wiring; U5's verification gates their absence.

**Why:** The rewritten extractor emits no `type`, so surviving lane instructions route KTDs to the retired exact-match lane on every execution — Global.D1's (evening ruling) markerless decision must land on every surface that teaches it.

**Source:** user, 2026-12-07 approved review agent Feasibility's, Scope-guardian's, and Documentation's proposals (findings 5, 6) in the round-2 walk-through

#### Requirements.D5. Dangling means KTD-prefixed parent with no matching KTD H3

**Decision:** A D-entry is dangling only when its parent prefix is `KTD<n>` and no KTD H3 with that ID exists; plan-wide prefixes (`Global.D1`, `Units.D1`, `Requirements.D1`) record as-is and never dangle — R11 and U4's tests pin this, matching R8's (dentries array) extraction tolerance.

**Why:** Plan-wide D-entries name no KTD H3 anywhere, so a "parent not found means dangling" reading failed this plan's own ledger at the 5.2 fix loop with no repair but deleting valid entries.

**Source:** user, 2026-12-07 approved review agent Adversarial's proposal (finding 7) in the round-2 walk-through

#### Requirements.D6. #131 splits: marker teaching dissolves, enforcement half closes via the gate

**Decision:** R6 (ts-plan SKILL authoring) and the Problem Frame scope #131's dissolution to the marker teaching/parsing; its enforcement half closes via the validation gate (R11, R12), matching the Summary and Enforcement header.

**Why:** The document gave two conflicting dispositions — close via the gate versus dissolved entirely — leaving an arbitrary ship-time closure decision.

**Source:** user, 2026-12-07 approved review agent Coherence's proposal (finding 8) in the round-2 walk-through

#### Requirements.D7. Cross-plan amendment extends to the inherited test scenarios

**Decision:** R15's (cross-plan amendment) and U6's amendment of the 2026-12-04 plan extends to its U3 test scenarios — retired-form recognition cases invert to unrecognized-content warnings — so the amended Approach and scenarios agree.

**Why:** Amending only the shape list left that plan contradicting itself: Approach stating heading-contract shapes while scenarios assert list-form recognition, forcing the future gloss-map implementation to fail its own tests or re-import banned legacy parsing.

**Source:** user, 2026-12-07 approved review agent Feasibility's and Coherence's proposals (merged finding 10) in the round-2 walk-through

#### Requirements.D8. Conversion preserves "as written when possible"

**Decision:** R12's conversion fallback preserves title, spec, and rationale "as written when possible" — no mapping pinned for titleless legacy entries.

**Why:** List-form legacy entries have no written title, so the absolute promise was unsatisfiable where conversion runs first; each legacy plan converts exactly once, so loose per-surface splits have no practical divergence window — consistent with the round-2 no-legacy-logic ruling on the R9 (unrecognized-content warnings) group-header finding.

**Source:** user, 2026-12-07 round-2 walk-through — user wording: "preserved as written when possible"

#### Requirements.D9. Wiring scope is every skill surface

**Decision:** R12 and KTD8 (wiring sites) scope validation wiring to "every skill surface that finalizes or mutates a plan document" — not a fixed site count — and ad-hoc edits outside skill control are unenforceable by design.

**Why:** ts-work's prose already forbids plan modification while implementing, and ad-hoc edits through plain queries cannot be structurally enforced; the text must not promise a guarantee it does not deliver, but must also admit a future seventh site.

**Source:** user, 2026-12-07 round-2 walk-through — user direction: "every surface that finalizes or mutates a plan document within our control"

#### Requirements.D10. D-entry scan is document-wide

**Decision:** R8's (dentries array) collection scans the whole plan document, not only the Key Technical Decisions section; KTD H3 extraction stays section-scoped (`find_ktd_section`); R11's dangling-parent check uses the same document-wide set.

**Why:** Section-local D-entries (`Requirements.D*`, `Units.D*`) sit under the sections they amend — outside the Key Technical Decisions section — and plan-wide entries move to the KTD section only by placement convention, so a section-scoped scan made R8's own `superseded_by`-resolvable promise false and Requirements.D5's validator tolerance untestable.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BR8wI)

#### Requirements.D11. Reserved KTD-ID shape disambiguates spec lists from legacy entries

**Decision:** Inside the Key Technical Decisions section, a non-heading line whose first content token — after an optional list marker (`-`/`*`) or bold marker (`**`) — is `KTD<n>` immediately followed by a separator (`.`, `:`, `—`) and then whitespace, a closing bold marker, or end of line is unrecognized content of kind `legacy-shaped` (a `KTD<n>.D<m>` D-entry reference is not the reserved shape — the separator is followed by more ID text, not whitespace; lines inside fenced code blocks are never classified — fenced bodies stay part of the enclosing spec, Requirements.D13) — it warns, is never extracted, never counted as intro prose, and never absorbed into a preceding heading's `spec`; spec lists are preserved as spec whenever no list item begins with that reserved shape; the same classification feeds R11's convertible class.

**Why:** R7's whole-body spec and R9's warn-don't-parse contradicted each other on the identical line shape — a legacy list entry after a valid heading was silently absorbed as spec, the exact silent failure mode (#121) this plan exists to kill.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BR8wT)

#### Requirements.D12. Convert and revalidate before blocking on structural violations

**Decision:** When one validation run reports both classes, the surface applies the conversion fallback for all convertible violations and re-runs validation before evaluating structural violations; only structural violations that remain after conversion surface as the visible blocking error. Supersedes Requirements.D3's unordered classification hand-off (D3's remaining decisions stand).

**Why:** A literal read of D3 blocked on the dangling parent before conversion created it — the 5.2 loop would deadlock on the exact plan the corpus contains.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BR8we)

#### Requirements.D13. Fenced code exempt from classification

**Decision:** Lines inside fenced code blocks are exempt from the reserved-shape rule and from unrecognized-content classification; fenced bodies remain part of the enclosing KTD's `spec`. Refines Requirements.D11 (D11's parenthetical amended in place; its remaining text stands).

**Why:** U3's scenarios promise fenced-code-block bodies extract as spec and R7 makes `spec` the whole body — the reserved-shape classifier as originally written would strip a fenced `- KTD5: example` from the spec and warn on it. The classifier must not reach inside fences.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BUuuC)

#### Requirements.D14. Phase 0.1 gate covers every content edit

**Decision:** R12's Phase 0.1 wiring covers every content-editing session, not only sessions that touch the Key Technical Decisions section; status-only mutations stay exempt (KTD8.D1). Supersedes the touch-scoped 0.1 clause of R12 and KTD8's site list (their remaining text stands).

**Why:** KTD8's premise — any pass that can leave a plan non-conformant must re-check it — cuts against the touch-scoped clause: a 0.1 session editing elsewhere in a plan with a legacy KTD section leaves it non-conformant, while every other wired site (5.2 per write, doc-review per pass) is already edit-target-independent.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BUuuM)

#### Requirements.D15. Fence-aware section discovery

**Decision:** KTD section discovery is fence-aware — H1/H2 lines inside fenced code blocks never terminate the Key Technical Decisions section; headings outside fences keep their current termination behavior. Extends Requirements.D13's fenced-code exemption from classification to section termination and to the validator's structural heading check — a heading inside a fenced code block is content, never a stray structural heading (R11, KTD9, U4).

**Why:** `find_ktd_section` ends the section at any H1/H2 line — a fenced `## Example` inside a KTD spec would cut the section before the classifier ever sees the fenced body, dropping the spec tail and every later KTD from extraction and `count`. D13's fenced-bodies-stay-in-spec promise is unreachable unless discovery skips fences too.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BZbvX)

#### Requirements.D16. Walk-through Defer append is a gated site

**Decision:** The walk-through Defer append — an entry written to the plan document the moment a finding is deferred, not batched to the end-of-walk-through pass — is a gated site under R12, using the same guarded invocation and classification rule as the other `ts-doc-review` sites. Extends KTD8's site list; the status-only exemption (KTD8.D1) is unchanged.

**Why:** The Defer append is an immediate plan mutation outside the three listed `ts-doc-review` passes — a session that records only Defers and is interrupted before the batch would mutate the plan with no gate running, leaving a legacy KTD section unconverted.

**Source:** user, 2026-12-08 PR #249 review — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BZbvd)

#### Requirements.D17. Dangling-parent failure outranks the no-section clean exit

**Decision:** R11's no-section clean-exit clause holds only when no other violation exists; the dangling-parent check is document-wide and independent of section presence, so a sectionless document carrying a `KTD<n>`-prefixed D-entry H4 with no matching KTD H3 anywhere fails validation with `dangling-dentry-parent` (structural). Refines R11's clean-exit clause; its remaining text stands.

**Why:** R11 stated both "no section validates clean" and "dangling D-entry parent fails validation" with no precedence — a sectionless document with a KTD-prefixed D-entry satisfies both antecedents, leaving the validator's verdict undefined on exactly the shape the document-wide D-entry scan (Requirements.D10) makes reachable.

**Source:** user, 2026-12-09 PR #249 review round 5 — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7Bbi2a)

#### Requirements.D18. Guarded invocation tries path resolution before the manual fallback

**Decision:** R12's "guarded `${CLAUDE_PLUGIN_ROOT}` invocation" means a resolution chain, not a two-way switch: when the variable arrives unresolvable, the site first resolves the script from the loaded skill directory (`<skill-dir>/../../scripts/`) or from a taegosts-skills checkout (the tiers in `docs/solutions/tooling-decisions/claude-code-plugin-script-path-resolution.md`), and only when still unresolvable falls back to the visible-error-plus-manual-advisory path. Applies at every validation wiring site.

**Why:** The guards as written jumped from "variable unset" straight to the manual advisory, skipping the documented fallback tiers — on every non-Claude-Code platform the gate degraded to an advisory even though the script was resolvable one directory hop away.

**Source:** user, 2026-12-09 PR #249 review round 5 — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7Bfyyq)

---

## Key Technical Decisions

**In short:** Eight decisions own the contract — the ninth entry, KTD2, records the removed spec-boundary rule: heading shape (KTD1), extractor output with a separate dentries lane (KTD3), one shared grammar module (KTD4), warn-don't-enforce split (KTD5), single canonical owner (KTD6), conversion on encounter (KTD7), gate wiring scope (KTD8) over a closed section structure (KTD9).

### KTD1. KTD heading contract shape

The contract, stated once in `skills/ts-plan/references/plan-sections.md`, is: H3 heading matching `### KTDn. Title` inside an H2 `## Key Technical Decisions` section; no marker slot (#135 evening ruling, Global.D1); IDs `KTD<n>`.

Rationale: matches the Implementation Units precedent (`### U1. Title`) for discrete, titled, anchor-linkable entries; an H2 section pins the boundary the H3 entries would otherwise terminate. User decision, 2026-12-07 (#135 morning ratification; marker slot removed by the evening ruling).

#### KTD1.D1. Trailing period removed from the heading contract

**Decision:** Canonical heading `### KTDn. Title`; trailing period not required; the ID-separating period remains; titles may end in a period when their own punctuation calls for it. Supersedes the trailing-period clauses of R4 (heading contract), R6 (ts-plan authoring format), R9's malformed list, KTD1, and the U3 test expectation as originally written.

**Why:** The ratified text contradicted the plan's own corpus (all nine KTD headings omit the period — the planned extractor would warn and return zero KTDs on this plan), and the maintainer prefers no trailing periods in titles and lists.

**Source:** user, 2026-12-08 PR #249 review — "I'd like to change the contract, I don't like trailing periods in titles or lists."

### KTD2. Spec boundary rule (removed)

Removed by the #135 evening ruling (Global.D1): with the tag scheme gone there is a single verification lane and no byte-match consumer, so `spec` is the whole body for every KTD — there is no literal lane to fence rationale prose out of. The `Rationale:` keyword becomes ordinary prose plans may write; the extractor no longer treats it as a boundary. History: KTD2.D1, KTD2.D2.

#### KTD2.D1. Spec-boundary refinement deferred to #135

**Decision:** KTD2 ships as ratified. The proposed refinements — a uniform `Rationale:` boundary across both lanes, prose clarifying the extraction-fence reading, or a separate `rationale` output field — are deferred to the #135 re-examination, which now rides Plan B (epic #247). Plan A makes no marker-specific changes beyond the ratified contract.

**Why:** The `spec` field's only machine consumer is `verify-ktd-literal.py`, whose multi-line matching is consecutive exact lines — so every literal KTD carrying a prose spec (all of them in this plan) fails the byte-match, and the lane asymmetry is inert because behavioral `spec` has no byte consumer at all. Spec shape and marker terminology are one re-examination (#135), not piecemeal fixes here; the user also holds the scheme may be a past model-management workaround no longer necessary.

**Source:** user, 2026-12-07 direct instruction during plan read-through — "let's defer any updates that are specifically about literal/behavioral tags to that future plan/update"

#### KTD2.D2. Reclassification is conformance; all scheme work stays deferred

**Decision:** This plan's KTD1–KTD3 reclassify from `[literal]` to `[behavioral]` — applying the classification test the plan itself ratifies (rule prose that multiple implementations could satisfy is behavioral). No spec-shape rule, boundary change, terminology change, or keep/rename/retire decision lands here; all of that stays deferred to #135 on Plan B. Supersedes KTD2.D1's "Plan A makes no marker-specific changes" clause; D1's deferral of refinements stands.

**Why:** As authored, every literal KTD in this plan carried rule prose that fails `verify-ktd-literal.py`'s consecutive exact-line match — the plan's own corpus violated the classification test it teaches and would have reported false mismatches on itself. Reclassification conforms the corpus to the ratified test without touching the scheme.

**Source:** user, 2026-12-07 plan read-through — scope-creep ruling, corrected to "We're specifically leaving modifying the shape/behavior to Issue 135"

### KTD3. Extractor output contract

Output gains a top-level `dentries` array (`{id, parent, title, status, superseded_by}`) and a `warnings` array; `ktds[]` entries carry `{id, title, spec, files}` — no `type` field (#135 evening ruling, Global.D1); `count` stays the length of `ktds[]`; error shapes and exit codes are unchanged. Amended by KTD3.D1 (status kind plus superseded_by pointer).

Rationale: D-entries inside `ktds[]` would feed decision-log prose to verification consumers and unit inlining in all three consumers; a separate array is additive and ignorable; `warnings` in JSON lets skill consumers react where stderr lines only reach the transcript. D-entry extraction as its own type is a user decision, 2026-12-07 — an implementor may need why a decision was made.

#### KTD3.D1. dentries carry a superseded_by pointer; status is the normalized kind

**Decision:** The dentries record is `{id, parent, title, status, superseded_by}` — `status` carries the Status line's normalized kind, and superseded entries carry a `superseded_by` pointer parsed from the Status line (null on active entries); R8 (dentries array), AE3, and U3's (extractor rewrite) superseded-entry scenario align to the same shape.

**Why:** The four-field record never emitted the Status-line text where the replacement pointer lives, so AE3's "replacement resolvable via the status pointer" was false for every JSON consumer and untestable as specified; additive output is ignorable by consumers per this KTD's own rationale.

**Source:** user, 2026-12-07 approved review agent Test-documentation's and Coherence's proposals (merged finding 1) in the round-2 walk-through

### KTD4. One shared grammar module

The heading grammar lives in `scripts/lib/ktd_contract.py`, consumed by both `extract-ktds.py` and the validation script, mirroring the `lib/index_common.py` precedent.

Rationale: two independent parsers of one contract are the drift machine this plan exists to kill; a shared module makes extractor and validator accept/reject identically by construction.

### KTD5. Enforcement lives in the validator, not the extractor

The extractor never parses non-heading-form content — it warns (exit 0) on unrecognized spans; the validation script fails (exit 1) on contract violations at its wiring sites, where the conversion fallback resolves them.

Rationale: unrecognized-content warnings keep verification consumers informed instead of fed silently-empty output; enforcement as a separate wired gate follows the repo's "gate greps, suites assert" split — an exit-code change in the extractor would be a false green for consumers that check only the code. Conversion, not parsing tolerance, handles non-conforming plans. Warning-not-exit posture is a user decision, 2026-12-07; no-legacy-parsing is a user decision, 2026-12-07 (KTD7.D2).

### KTD6. One canonical copy, pointers everywhere

`plan-sections.md` owns the contract; every other surface (both `markdown-rendering.md` copies, CONCEPTS.md, `behavioral-ktd-verification.md`, `skills-lack-plan-ktd-validation.md`, `--help`) carries a pointer or aligned example, and the old shape is deleted in place.

Rationale: the replace-not-stack learning — a stale copy keeps the retired reading live one paragraph away; the prior format-order run proved de-facto carriers survive per-file review.

### KTD7. No legacy parsing; non-conforming sections convert on encounter

No legacy parsing exists — in scripts or prose. Implemented plans are obsolete the moment they ship: historical examples of past behavior, never canon, and never converted. The extractor recognizes only the heading contract; non-heading-form content in the section is reported, never parsed. When a mutation or finalization surface (R12) encounters non-conforming entries, the conversion fallback rewrites the section to the contract — content preserved — and the surface proceeds only once validation passes. Amended by KTD7.D1 (implemented plans not canon) and KTD7.D2 (no legacy parsing; conversion on encounter; marker-assignment clause superseded by Global.D1).

Rationale: user decision (epic #247 execution rule 5); migration is scope Plan A deliberately declines, and modify-converts gives convergence without a migration pass.

#### KTD7.D1. Legacy tolerance is transitional; implemented plans are not canon

**Decision:** Implemented plans are obsolete once shipped — examples of past behavior, never canon, since formatting and standards may have changed since. Legacy-form warnings exist only for not-yet-converted in-flight plans, which convert to the heading contract when next worked (user-directed per plan) or are redesigned.

**Why:** Treating shipped plans as canon would freeze old formats as precedent; the transition converges through per-plan conversion instead of a bulk migration pass.

**Source:** user, 2026-12-07 round-1 doc-review walk-through — replaces the "warnings forever" reading of this KTD's original rationale

#### KTD7.D2. No legacy parsing; conversion on encounter

**Decision:** No script or prose recognizes legacy KTD shapes. The extractor parses the heading contract only and reports everything else in the section as unrecognized content; the validator flags it as a violation; a mutation or finalization surface that meets it runs the conversion fallback (read the section, rewrite every entry to heading form — content preserved, markers assigned per the classification test, uncertain assignments flagged to the user — revalidate, proceed only clean). Supersedes KTD7.D1's legacy-warning clause; the canon principle stands.

**Why:** Legacy shapes exist only in one or two in-flight plans and will never appear again — recognition logic in scripts and prose permanently prices a transition that ends almost immediately. Conversion-on-encounter retires the shapes the moment they are met.

**Source:** user, 2026-12-07 direct instruction during plan read-through

### KTD8. Validation wiring spans every plan-mutation site

Sites: `ts-plan` 5.2 write boundary, 5.3.9 settle, Phase 0.1 content-editing sessions (every edit session, whatever it touches — Requirements.D14); `ts-doc-review` Apply safe_auto, walk-through Defer append, end-of-walk-through batch, bulk-preview end-of-batch. Amended by Requirements.D9 (skill-surface scope): wiring covers every skill surface that finalizes or mutates a plan document — ad-hoc edits outside skill control are unenforceable by design. Amended by KTD8.D1 (status-only mutations exempt) and Requirements.D14 (Phase 0.1 gate covers every content-editing session) and Requirements.D16 (walk-through Defer append added as a gated site).

Rationale: any pass that can leave a plan non-conformant must re-check it — 5.3.9 exists because doc-review edits land after the write; the 0.1 edit path never passes 5.2 at all; bulk-preview runs its own batch. Enforcement in both skills is a user decision, 2026-12-07.

#### KTD8.D1. Status-only mutations exempt from the validation gate

**Decision:** The gate covers surfaces that finalize or mutate plan content; the status-only completion write (`ts-work`, direct `ts-do-work-loop` invocation) is exempt. Refines Requirements.D9's scope clause (D9's text stands as history).

**Why:** The status flip is the only plan change those surfaces may make and cannot deform a KTD section — gating it costs a validation run and a blocking-error path protecting nothing.

**Source:** user, 2026-12-08 PR #249 review — "Changing the plan status is the only change allowed by ts-work or the loop… amend this to include an exception for status-only mutations."

### KTD9. The KTD section's internal structure is closed

Inside the Key Technical Decisions section: intro prose, KTD H3 entries, D-entry H4 blocks, bold inline group headers. Any other heading is a validation failure. A heading inside a fenced code block is content, not structure — never a validation failure (Requirements.D15).

Rationale: a stray H3 inside the section would silently terminate or corrupt spec extraction; declaring the structure closed makes the validator the guard rather than the extractor's tolerance.

#### Global.D1. #135 evening ruling: tag scheme removed; plan folded to markerless contract

**Decision:** The #135 evening ruling (2026-12-07) removes the `[literal]`/`[behavioral]` tag scheme entirely. This plan folds to the markerless contract: heading grammar `### KTDn. Title` (R4, KTD1); extractor without marker parsing, `type` field, or unmarked default (R7, KTD3, U3); `spec` is the whole body for every KTD (KTD2 removed — no literal lane to fence rationale out of); validator without marker checks (R11, U4); conversion without marker assignment (R12, KTD7); R6's marker teaching dropped with #131 dissolving; dogfood KTD markers deleted; `ts-verify-implementation`'s lane wiring deleted in U5 (the extractor no longer emits `type`). Plan B re-scopes to deleting the lane machinery (`verify-ktd-literal.py`, `ktd-normalization-policy.md`), de-laning `behavioral-ktd-verification.md` into the single criteria doc, and adding blocking-finding wording; #153/#155/#154 close as moot. Supersedes the marker clauses of Requirements.D2, KTD2.D1/D2, and KTD7.D2; everything else from the morning ratification and the round-1 review stands.

**Why:** The tags were a workaround for models that ignored mandates and never served that purpose — mandate KTDs failed the literal check by construction, usage had already collapsed, and the lane paid none of its keep (#135 evening comment: origin, structural mismatch, consumer report, cost).

**Source:** user, 2026-12-07 — confirms the #135 evening ruling (recorded in conversation with Hermes) as canonical: "this is the canonical direction, straight from the primary stakeholder"

---

## Scope Boundaries

- Bulk legacy-plan migration — declined; implemented plans are obsolete, non-canon historical examples and stay as-is, never converted. In-flight plans convert automatically when a mutation or finalization surface encounters their KTD section (R12 conversion fallback); no legacy parsing or legacy-support prose ships anywhere (KTD7.D2).
- Plan B (re-scoped by the #135 evening ruling: delete the lane machinery — `verify-ktd-literal.py`, `ktd-normalization-policy.md`, the Normalization Policy CONCEPTS entry — de-lane `behavioral-ktd-verification.md` into the single criteria doc, add blocking-finding wording to `ts-verify-implementation`; #153/#155/#154 close as moot) and Plan C (test-debt remainder) — tracked by epic #247 as separate plans.
- `scripts/extract-gloss-map.py` implementation — owned by the 2026-12-04 read-enforcement plan; this plan only amends that plan's U3 dependency text.
- Repairing the pre-existing drift between the two `markdown-rendering.md` copies beyond the KTD anatomy line (ts-brainstorm's copy lacks unrelated rules) — recorded as a residual, not fixed here.
- `verify-ktd-literal.py` and the normalization policy — deleted in Plan B (re-scoped), not here; Plan A leaves the files on disk unreferenced by any skill it touches (R14 deletes the lane wiring in `ts-verify-implementation`).

### Deferred to Follow-Up Work

- A ts-compound-refresh pass over the KTD-related solutions documents after Plans A–C land, to re-sync learnings with the new contract.
- The #135 marker re-examination is resolved (evening ruling — removal; folded here via Global.D1); no marker work remains deferred.

---

## Risks & Dependencies

- Two-parser drift re-emerges if either script grows format logic outside `scripts/lib/ktd_contract.py` — mitigated by KTD4 and by cross-fixtures asserting both scripts agree on the same corpus.
- The 2026-12-04 read-enforcement implementation (not yet started) sequences against this plan: if it lands after Plan A, its `extract-gloss-map.py` work inherits the amended U3 text; if before, it needs a one-line alignment to the new shape set. The U3 amendment (R15) is the same change either way.
- Unrecognized-content warnings appear only on not-yet-converted in-flight plans and disappear as each converts on encounter (KTD7.D2) — consumers' one-sentence warning handling (R14) keeps them signal, not spam.
- `ts-brainstorm`'s `markdown-rendering.md` copy diverges from `ts-plan`'s beyond the KTD line; editing only the KTD anatomy line leaves the drift visible but contained.
- Between Plan A and Plan B, `verify-ktd-literal.py` and `ktd-normalization-policy.md` remain on disk unreferenced by any skill this plan touches — fleet-help and INDEX still list them in the interim; Plan B deletes them and closes #153/#155/#154 as moot.

---

## System-Wide Impact

- Cross-skill propagation: `ts-brainstorm` (markdown-rendering copy), `ts-doc-review` (its three edit passes and the walk-through Defer append gain validation wiring — Requirements.D16), `ts-verify-implementation` / `ts-work` / `ts-pr-fix-findings` (warning handling, re-emission compaction) — consumer declarations in `plan-sections.md` and `markdown-rendering.md` must name every cross-reading skill whose behavior this changes.
- Pre-commit and CI unchanged mechanically (no new hooks; the validation script is skill-invoked, not gate-wired) — but `verify-script-refs.sh` will gate every new `${CLAUDE_PLUGIN_ROOT}` invocation this plan adds, so references must be guarded from the first edit.

---

## Acceptance Examples

- AE1. A plan whose Key Technical Decisions section exists but contains only intro prose: extraction returns `count: 0`, a warnings-array entry and stderr line naming the empty section, exit 0 — not silent emptiness.
- AE2. A plan mixing a heading-form KTD3 with a non-heading-form entry: the non-conforming entry is not extracted — a warning names it with its position; `count` counts heading-form entries only. A mutation surface encountering this plan converts the section per R12's fallback before proceeding. The non-heading-form entry warns even when it directly follows a valid KTD H3's body — position after a heading never converts a legacy-shaped line into spec text.
- AE3. A superseded D-entry (`#### ~~KTD2.D1.~~ Old ruling` with `Status:` first line): extracts into `dentries` with `status: superseded` and `superseded_by: KTD2.D2`, its body excluded from KTD2's spec, its replacement resolvable via the `superseded_by` pointer.
- AE4. `ts-doc-review` opens an in-flight plan whose KTD section still uses non-heading-form entries: the pre-pass baseline fails validation naming them; the conversion fallback rewrites the whole section to markerless heading form (content preserved); re-validation passes; the pass proceeds and its own edits stay conformant.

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
    DR["ts-doc-review safe_auto / Defer /<br/>walk-through / bulk-preview"]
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

**Goal:** `plan-sections.md` owns the full KTD heading contract (KTD1 shape, H2 pin, closed internal structure, bold-header grouping, D-entry exemption) and the KTD/Requirement boundary test (R2, R3); CONCEPTS.md gains the Requirement entry, the updated KTD entry, and the Literal/Behavioral entry deletions (R1); consumer declarations updated for every cross-reading skill.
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
**Requirements:** R5 (format surfaces aligned by pointer), R6 (ts-plan SKILL.md authoring instructions).
**Dependencies:** U1 (canonical contract text to point at).
**Files:** `skills/ts-plan/references/markdown-rendering.md`, `skills/ts-brainstorm/references/markdown-rendering.md`, `docs/solutions/behavioral-ktd-verification.md`, `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md`, `scripts/build-pr-body.sh`, `tests/scripts/test-build-pr-body.sh`, `skills/ts-plan/SKILL.md` (Phase 4.2 deferral text and 5.1 checklist entry, R6).
**Approach:** The ts-plan markdown-rendering copy's "Key Technical Decisions" anatomy bullet becomes the H3 contract pointer; the ts-brainstorm copy keeps its documented bold-plus-rationale shape (brainstorm Key Decisions are outside the contract per R3) and gains a pointer noting the H3 contract governs plan documents only; the ts-plan copy's `*Consumed by*` declaration is updated to name the validator-wired, warning-handling skills; `behavioral-ktd-verification.md` examples rewritten to the markerless heading form (full de-laning of the doc rides Plan B); `skills-lack-plan-ktd-validation.md` §3 superseded to describe unrecognized-content warnings (no legacy parsing exists) and §5's lane-based consumer descriptions aligned to the single-lane contract in the same edit; `build-pr-body.sh`'s KTD collection block rewritten to the heading contract with its test fixtures updated; `ts-plan` SKILL.md's Phase 4.2 step and 5.1 checklist entry state the literal entry format `### KTDn. Title` per R6.
**Patterns to follow:** The consumer-declaration + guarded-cross-read pattern from the section-order rule.
**Test scenarios:** None — guidance surfaces; verified by the U6 enumeration sweep.
**Verification:** Repo-wide grep for KTD format enumerations (`**KTD`, `- KTD`, `KTD-N`, bold-heading examples) returns only owner text and plan documents (historical or not-yet-converted); the ts-plan markdown-rendering consumer declaration names every cross-reading skill this plan changes.

#### U2.D1. Brainstorm copy keeps its shape; declaration ownership assigned

**Decision:** The ts-brainstorm markdown-rendering copy's KTD anatomy bullet keeps the documented bold-plus-rationale shape with a plan-documents-only pointer (R3's carve-out); the ts-plan copy's consumer-declaration update is assigned to U2 (secondary format surfaces).

**Why:** Uniformly pointing both copies at the plan H3 contract would teach brainstorm authors a marked-heading shape on a surface the boundary test excludes; the declaration edit otherwise falls between U1's reach and U2's scope, invisible to every later gate.

**Source:** user, 2026-12-07 approved review agent Documentation's and Feasibility's proposals (findings 3, 12) in the round-1 walk-through

#### U2.D2. build-pr-body.sh rewired to the heading contract

**Decision:** `scripts/build-pr-body.sh`'s KTD collection block and its test fixtures join R5's (format surfaces) surface list and U2's Files, rewritten to the `### KTDn. Title` heading contract.

**Why:** The script matched only the retired bold `KTD-N` form, so new-contract plans silently yielded "No key technical decisions listed" in PR bodies — and U2's own sweep grep hit it with no owning unit.

**Source:** user, 2026-12-07 approved review agent Documentation's proposal (finding 4) in the round-2 walk-through

#### U2.D3. Sweep carve-out widened to plan documents

**Decision:** U2/U6 sweep expectations read "owner text and plan documents (historical or not-yet-converted)" instead of "owner text and historical plan bodies".

**Why:** The patterns match the executing plan's own retired-form mentions (R4's `KTD-1`, R14's `KTD-N`) and in-flight plans, none "historical" under KTD7.D1's (implemented plans not canon) shipped-only definition — the gate was unsatisfiable as written.

**Source:** user, 2026-12-07 approved review agent Coherence's proposal (finding 9) in the round-2 walk-through

#### U2.D4. Founding-doc supersession extends to section 5

**Decision:** U2's supersession of `skills-lack-plan-ktd-validation.md` extends from §3 to §5 — lane-based consumer descriptions replaced with the single-lane contract in the same edit.

**Why:** §5 still instructed literal-KTD verification via `verify-ktd-literal.py` one section below the rewritten §3 — KTD6's (one canonical copy) stale-copy failure mode landing in the doc being edited for that reason.

**Source:** user, 2026-12-07 approved review agent Feasibility's proposal (finding 11) in the round-2 walk-through

#### U2.D5. build-pr-body.sh fence tracking matches CommonMark

**Decision:** The KTD-collection fence tracker records the opening fence's character and length; a closing fence must use the same character, be at least as long, and carry only whitespace after it. A 4-backtick fence containing a ``` line no longer closes early, and tilde fences containing backtick runs no longer toggle the tracker.

**Why:** The tracker toggled on any 3+ backtick run, so a longer fence closed at its first inner ``` and a tilde-fenced block containing backticks flipped the tracker — in both states KTD collection read fenced content as structure or skipped real entries.

**Source:** user, 2026-12-09 PR #249 review round 5 — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BfyyV)

#### U2.D6. build-pr-body.sh heading anchors accept 0-3 leading spaces

**Decision:** The KTD-collection loop's section-heading match, section terminator, entry-collector regex, and title strip accept 0-3 leading spaces — mirroring U3.D4's grammar widening so an indented-heading plan yields the same KTD list in the PR body as in extraction.

**Why:** U3.D4 legalized indented headings in the shared grammar while the shell anchors stayed at column 0 — a CommonMark-valid plan with `  ### KTD2. Title` extracted cleanly yet rendered "No key technical decisions listed", and a `   ## Next` terminator failed to end collection.

**Source:** plan, 2026-12-09 PR #249 verification round 1 — correctness/standards finding (cross-tool divergence opened by U3.D4)

### U3. Shared grammar module and extractor rewrite

**Goal:** `scripts/lib/ktd_contract.py` implements the heading grammar once; `extract-ktds.py` is rewritten onto it, gaining `dentries`, `warnings`, and the empty-section warning while preserving the CLI/exit/error contract — no marker parsing, no `type` field, no unmarked default (#135 evening ruling).
**Requirements:** R7 (heading parse, whole-body spec), R8 (dentries array), R9 (unrecognized-content warnings, no silent zeros), R10 (fleet help contract), R5 (--help contract pointer), R13 (test coverage).
**Dependencies:** U1 (contract text is the grammar's specification).
**Files:** `scripts/lib/ktd_contract.py` (new), `scripts/extract-ktds.py`, `tests/scripts/test_extract_ktds.py`, `tests/scripts/test_ktd_contract.py` (new).
**Approach:** Grammar module holds the heading regexes, ID judgment, and unrecognized-content classification; the rewritten `--help` states the heading contract by pointer (R5) — no legacy forms and no marker forms appear anywhere in it; extractor keeps `find_ktd_section` (H2-pinned per KTD1, fence-aware per Requirements.D15 — H1/H2 lines inside fenced code blocks never terminate the section) — it pins only KTD H3 extraction, while the D-entry scan runs document-wide over the whole plan document (R8) — takes `spec` as the whole body (no `Rationale:` boundary — single lane, Global.D1), bounds D-entry bodies at headings (killing the blank-line-bullet fabrication defect parked under #135), reports all non-heading-form section content as unrecognized — never parsing it (KTD7.D2) — and emits both stderr warnings and the JSON `warnings` array.
**Execution note:** Extend the existing suite in place; explicitly update the pinned tests that flip — non-D-entry H4 append behavior, list-KTD-after-D-entry extraction, and legacy-list recognition (inverted: legacy entries now warn as unrecognized content instead of parsing) — so the implementer treats those flips as planned, not regressions.
**Patterns to follow:** `scripts/lib/index_common.py` (shared-lib shape), `tests/scripts/test_update_indexes.py` (importlib bootstrap), the fleet-help contract in `tests/scripts/test-fleet-help.sh`.
**Test scenarios:** Heading-form KTD with whole-body spec — multi-paragraph bodies, fenced-code-block bodies, and `Rationale:` prose included (single lane, no boundary keyword); D-entry extraction (`{id, parent, title, status, superseded_by}`) with superseded struck-through headings asserting the `superseded_by` pointer resolves the replacement, and non-KTD parents; D-entry body excluded from parent spec; non-heading-form KTD entry is not extracted and warns as unrecognized content with position; a marker-bearing heading (`### KTD3 [literal]. Title` — pre-removal authoring) is not extracted, warns as unrecognized content (the marker is inert text until conversion rewrites the entry, per the #135 evening ruling); missing title warns rather than drops; empty section warns with `count: 0`; no section keeps the `note` shape exit 0; `--help`/`-h` before argument validation, `Usage` stdout, empty stderr; missing argv and unreadable-file error shapes unchanged; `count` counts `ktds[]` only; blank-line bullet inside a D-entry body does not fabricate a KTD; mixed document per AE2 — a non-heading-form entry beside a heading-form KTD3: only the heading-form entry extracts, the other warns as unrecognized, `count` counts heading-form entries only; dangling D-entry parent (parent KTD absent from the document) extracts into `dentries` with a warning, not dropped; a plan-wide D-entry outside the Key Technical Decisions section (a `Global.D1` H4 under Requirements) extracts into `dentries`; a superseded entry whose `superseded_by` names a plan-wide D-entry resolves; a list-form `- KTD5: …` entry placed after a valid KTD H3's body warns as unrecognized and is excluded from that KTD's spec; a spec bullet list whose items do not begin with `KTD<n>` extracts as part of the spec, position after the heading included; a conforming spec paragraph beginning with a D-entry reference (`KTD2.D1 supersedes…`) and one containing a mid-prose `KTD<n>.D<m>` mention extract as ordinary spec with no warning; a fenced code block inside a KTD spec whose body contains `- KTD5: example` extracts as part of the spec with no warning (fenced lines are never classified, Requirements.D13); a fenced `## Example` heading inside a KTD spec does not terminate the section — the full spec and every later KTD still extract, `count` intact (Requirements.D15).
**Verification:** Full pytest run green; every plan currently in `docs/plans/` extracts without silent zeros (unrecognized-content warnings expected on not-yet-converted plans); fleet-help suite green.

#### U3.D1. --help ownership and two added scenarios

**Decision:** U3 (extractor rewrite) owns the `--help` contract-pointer surface (R5), and its test list gains the AE2 mixed-document scenario and the dangling-parent warn scenario.

**Why:** The `--help` deliverable fell between U2 (no script files) and U3 (file already in scope); the two scenarios are the only pinning of AE2's and R8's warn-not-drop behavior, which an extractor matching one form and stopping would otherwise fail silently.

**Source:** user, 2026-12-07 approved review agent Coherence's and Test-documentation's proposals (findings 8, 11) in the round-1 walk-through

#### U3.D2. Reserved shape covers the retired hyphenated ID and the marker-bearing content line

**Decision:** The reserved legacy-entry shape (Requirements.D11) recognizes the retired hyphenated ID (`KTD-<n>`, list and bold forms) and the marker-bearing content line (`KTD<n> [` after list/bold strip — pre-removal authoring, the content-line sibling of the marker-bearing heading) as `legacy-shaped` non-heading-form KTD content: they warn, never absorb into a preceding heading's `spec` (R9), and enter the validator's convertible class so the R12 conversion fallback triggers. A `KTD-<n>.D<m>` reference stays unreserved, same as `KTD<n>.D<m>`.

**Why:** D11's token list named `KTD<n>` only; hyphenated and marker-slot lines classified as ordinary prose and were silently absorbed into the enclosing spec — the silent-drop class this plan exists to kill, leaving R9's "each such span produces a warning" unmet for retired shapes the Problem Frame names.

**Source:** plan, 2026-12-08 post-verification fix to U3 — ts-verify-implementation correctness findings (hyphenated legacy forms validated clean)

#### U3.D3. Ordered-list marker joins the reserved-shape strip

**Decision:** The reserved-shape strip (Requirements.D11) also removes an optional ordered-list marker (1-9 digits then `.` or `)`) before testing the first content token — `1. KTD-3: Retry policy` and `2) KTD2 [literal]. Token format` classify as `legacy-shaped`, warn, and never join a preceding heading's spec.

**Why:** D11's marker strip named only unordered (`-`/`*`) and bold markers — a numbered legacy entry classified as ordinary prose and was silently absorbed into the enclosing spec, the exact silent-loss mode the contract exists to kill.

**Source:** user, 2026-12-09 PR #249 review round 5 — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7BfyyO)

#### U3.D4. Heading patterns accept up to three leading spaces

**Decision:** Every heading pattern in the grammar (ATX heading, KTD section H2, KTD H3, KTD-heading attempt, marker-bearing heading, D-entry H4) accepts 0-3 leading spaces per CommonMark; four or more leading spaces keep the line content (an indented code block) — never a heading, never section termination.

**Why:** The patterns anchored at column 0, so a legally indented `   ## Next` failed to terminate the Key Technical Decisions section and a legally indented `  ### KTD5. Title` parsed as prose — spec tails and entries silently mis-bounded on CommonMark-valid input.

**Source:** user, 2026-12-09 PR #249 review round 5 — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7Bfyyc)

#### U3.D5. A second Key Technical Decisions section is a structural violation

**Decision:** A non-fenced `## Key Technical Decisions` heading after the first is a `duplicate-ktd-section` structural violation — it still terminates the first section, but the validator fails on it and the extractor warns; discovery never silently prefers the first section over an unreported duplicate.

**Why:** find_ktd_section_span returns the first match and the rest of the document said nothing — a duplicated section (paste error, merged plan) silently dropped every KTD after the second heading from extraction and count with no warning, the silent-zero mode the rewrite exists to kill.

**Source:** user, 2026-12-09 PR #249 review round 5 — approved disposition of CodeRabbit's finding (thread PRRT_kwDOTCEv1c7Bfyyi)

#### U3.D6. Marker strip reaches a fixpoint — any marker order classifies

**Decision:** The reserved-shape strip (Requirements.D11, U3.D3) removes leading markers to a fixpoint — any combination of list (`-`/`*`), ordered-list (`1.`/`2)`), and bold (`**`) markers in any order, one or more rounds — so compound forms (`1. **KTD-3: Retry policy**`, `**1. KTD-3: entry**`, `- **1. KTD5:** nested`) classify as `legacy-shaped`.

**Why:** The single-pass chain applied each marker once in a fixed order, so ordered-then-bold compounds left the bold marker in front of the ID token and the line classified as prose — silently absorbed into the enclosing spec, the exact loss mode U3.D3 exists to kill.

**Source:** plan, 2026-12-09 PR #249 verification round 1 — completeness/correctness finding (ordered-bold fixture absent; compound shape unclassified)

### U4. Validation script and ts-plan wiring

**Goal:** `scripts/validate-ktd-format.py` enforces the contract via the shared grammar; `ts-plan` invokes it at 5.2 (immediately after write, before the "Plan written" confirmation), 5.3.9, and Phase 0.1 content-editing sessions (every edit session, Requirements.D14).
**Requirements:** R11 (validation script), R12 (mutation-site wiring, ts-plan half), R13 (test coverage).
**Dependencies:** U3 (shared grammar module).
**Files:** `scripts/validate-ktd-format.py` (new), `tests/scripts/test_validate_ktd_format.py` (new), `tests/scripts/test-fleet-help.sh` (fleet list), `skills/ts-plan/SKILL.md`, `skills/ts-plan/references/plan-handoff.md`.
**Approach:** Validator takes a document path, outputs JSON on stdout (violations with rule names, line numbers, repo-relative path, and class — convertible or structural), exits 0 conformant/1 violations, file errors per the extractor precedent; guarded `${CLAUDE_PLUGIN_ROOT}` invocation with visible error and manual fallback (eyeball against the `plan-sections.md` contract, recorded as advisory); fix-and-revalidate loop pinned at 5.2 — convertible violations (non-heading-form, malformed heading-form) resolve via the R12 conversion fallback, then revalidate; when one run reports both classes, conversion applies to all convertible violations and validation re-runs *before* structural violations are evaluated, so only structural violations remaining after conversion block (a dangling parent whose parent H3 the conversion creates is cleared, never blocked); structural violations (non-H2 section, stray heading, dangling `KTD<n>`-prefixed parent) surface as a visible blocking error instead of looping. Bound by Global.D1 (#135 evening ruling — the validator carries no marker checks).
**Patterns to follow:** `scripts/validate-index-standards.py` (channel and exit semantics), gate wiring language in `plan-handoff.md` 5.3.9.
**Test scenarios:** Conformant heading-form section passes (exit 0); malformed heading-form KTD, non-H2 KTD section, stray heading of any level that is not a KTD H3 or D-entry H4 (headings inside fenced code blocks excepted — Requirements.D15), dangling D-entry parent each fail with rule-named violation carrying its class (convertible vs structural); plan-wide D-entry prefixes (`Global.D1`) never dangle; absent Key Technical Decisions section and intro-only section validate clean (exit 0 with note); a section containing non-heading-form KTD content fails with rule-named violations (at wiring sites the R12 conversion fallback resolves them, then revalidates clean); missing document → JSON error exit 1; shared fixture corpus over which `extract-ktds.py` and `validate-ktd-format.py` are asserted to accept/reject identically (two-parser drift guard), extended with `plan-sections.md`'s stated KTD anatomy examples — the suite asserts the grammar module accepts what the prose shows and rejects the prose's counter-examples (prose-grammar lockstep); `--help` contract per fleet standards; INDEX regeneration leaves `scripts/INDEX.md` accurate (auto via pre-commit); a reserved-shape line after a valid KTD H3 fails validation as a convertible violation (non-heading-form KTD content), resolved by the R12 conversion fallback; combined case from the 2026-12-04 plan — a list-form `KTD5` entry plus a `KTD5.D1` H4 heading with no `KTD5` H3: conversion creates the `### KTD5. Title` heading, revalidation exits 0, no blocking error; a conforming paragraph with a line-initial `KTD<n>.D<m>` reference passes validation (not reserved-shaped); a fenced `- KTD5: example` inside a conforming KTD's spec body passes validation (fenced content is never classified, so never a convertible violation); a fenced `## Example` heading inside a KTD spec passes validation (fenced headings are content, never stray structure — Requirements.D15); a plan whose KTD section carries a legacy entry passes through a Phase 0.1 edit that touches only content outside the KTD section — the gate still runs and flags the convertible violation (Requirements.D14).
**Verification:** `detect-coverage-gaps.sh` reports no gap; suite and fleet-help green; `ts-plan` SKILL.md names all three invocation sites.

#### U4.D1. Validator nil case, generalized stray-heading rule, cross-fixture guard

**Decision:** The validator exits 0 with a note on documents with no Key Technical Decisions section (and intro-only sections), the stray-heading failure generalizes to any heading that is not a KTD H3 or D-entry H4, and U4's (validation wiring) tests gain a shared fixture corpus asserting extractor and validator agree.

**Why:** The absent section is the validator's most common input (Lightweight plans) and a false red there is unrepairable by the fix loop; KTD9's closed structure was unguarded below H3 as enumerated; the Risks section promised a cross-fixture guard nothing built.

**Source:** user, 2026-12-07 approved review agent Test-documentation's, Feasibility's, and Coherence's proposals (findings 5-7) in the round-1 walk-through

#### U4.D2. Prose anatomy joins the fixture corpus

**Decision:** `plan-sections.md`'s stated KTD anatomy examples join U4's shared fixture corpus — the suite asserts the grammar module accepts what the prose shows and rejects its counter-examples.

**Why:** The cross-fixture corpus pinned the script pair but not the owner prose; a later prose edit would silently desync the canonical owner from its two enforcers — KTD4's (shared grammar module) drift machine in prose form.

**Source:** user, 2026-12-07 approved review agent Adversarial's proposal (finding 13) in the round-2 walk-through

#### U4.D3. detect-coverage-gaps.sh joined U4's Files (underscore normalization)

**Decision:** U4's Files list gained `scripts/detect-coverage-gaps.sh`, fixed in-pass to also try underscore-normalized test filenames (`test_extract_ktds.py` for `extract-ktds.py`) alongside the hyphenated patterns.

**Why:** U4's verification requires detect-coverage-gaps.sh to report no gap, but the detector's hyphen-only patterns never matched this repo's underscore Python-test convention (cf. `test_update_indexes.py` for `update-indexes.py`) — a pre-existing blind spot that surfaced as a false gap the moment extract-ktds.py changed.

**Source:** plan, 2026-12-08 execution of U4 — verification gate demanded the fix; scripts/tests never out of scope

### U5. ts-doc-review wiring and consumer alignment

**Goal:** `ts-doc-review`'s three edit passes and its walk-through Defer append (Requirements.D16) validate, run the conversion fallback on non-conforming sections, and apply modify-converts (#135 Q4); the three extractor consumers handle warnings; `ts-verify-implementation` compacts multi-paragraph specs in its re-emission format.
**Requirements:** R12 (mutation-site wiring, ts-doc-review half), R14 (consumer warning handling and re-emission compaction).
**Dependencies:** U4 (validator exists), U2 (surfaces state the contract).
**Files:** `skills/ts-doc-review/references/synthesis-and-presentation.md`, `skills/ts-doc-review/references/walkthrough.md`, `skills/ts-doc-review/references/bulk-preview.md`, `skills/ts-verify-implementation/SKILL.md`, `skills/ts-verify-implementation/references/agents/completeness-verifier.md`, `skills/ts-verify-implementation/references/agents/correctness-verifier.md`, `skills/ts-verify-implementation/references/agents/scope-verifier.md`, `skills/ts-verify-implementation/references/subagent-template.md`, `skills/ts-work/SKILL.md`, `skills/ts-pr-fix-findings/SKILL.md`.
**Approach:** Each mutation pass runs guarded validation before its edits (baseline) and again at its end — a baseline failing on non-heading-form content triggers the R12 conversion fallback first (section rewritten to markerless heading form, revalidated clean), then any warning or violation newly present after the pass fails and is repaired in-pass; every KTD the pass creates or modifies is written in heading form. Consumer skills get the one-sentence warning meaning, with zero-KTDs changing behavior (surface malformation, do not silently skip verification); `ts-verify-implementation`'s lane-classification block and literal-script verification step are deleted here (R14), along with ts-work's marker-classification block and the lane instructions in the four ts-verify-implementation reference files — the extractor no longer emits `type`; every KTD is verified by subagent judgment (single lane). Re-emission compaction: title plus first sentence plus pointer to the full spec; the example emits `KTD<n>` IDs per R4. Bound by Global.D1 (#135 evening ruling — tag scheme removed; every KTD verified by judgment).
**Patterns to follow:** The `Source: user` conflict guard and D-entry emission wiring already in the safe_auto pass; existing `KTD obligations carry over` language in `walkthrough.md`.
**Test scenarios:** None — skill instruction text; verified by U6 dry-run.
**Verification:** Each of the three passes and the walk-through Defer append (Requirements.D16) names the validation step, the conversion fallback, and the modify-converts rule; each consumer file carries the warning sentence; ts-work's marker-classification block and the four verifier reference files' lane instructions are absent.

#### U5.D1. Pre/post baseline mechanism; KTD-n re-emission IDs

**Decision:** Pass-introduced non-conformance is detected by a pre-pass baseline validation run differenced against the post-pass run; the re-emission example rewrites to `KTD<n>` IDs, removing the retired `KTD-N` token from ts-verify-implementation.

**Why:** A stateless shape validator cannot tell a pass-created legacy entry from a pre-existing one, so the modify-converts rule was undetectable as written; the hyphenated token would survive in the one consumer surface this plan edits and fail U2's own sweep.

**Source:** user, 2026-12-07 approved review agent Feasibility's, Scope-guardian's, and Documentation's proposals (findings 1, 9) in the round-1 walk-through

### U6. Cross-plan amendment and end-to-end verification

**Goal:** Amend the 2026-12-04 read-enforcement plan's U3 shape-set dependency; run the enumeration sweep and an end-to-end dry run proving the whole chain.
**Requirements:** R15 (cross-plan amendment).
**Dependencies:** U1–U5 (all prior units — the sweep verifies their combined output).
**Files:** `docs/plans/2026-12-04-001-fix-doc-review-read-enforcement-plan.md`, this plan (any D-entries from execution).
**Approach:** Amend that plan per the D-entry amendment contract — update KTD5's text, its U3 Approach shape list, and its U3 test scenarios in place to the heading contract (retired-form recognition cases inverted to unrecognized-content warnings), append the D-entry (plans are mutable, D-entries append as decisions arrive), add glossed pointers at KTD5 and U3. Then: repo-wide grep sweep for retired-format enumerations (per U2 verification); extract-and-validate dry run over every plan currently in `docs/plans/` recording warnings (implemented plans are historical examples, not canon — unrecognized-content warnings expected on not-yet-converted plans; the dry run reports and never converts — conversion happens only at mutation sites, per KTD7.D2); a simulated doc-review pass on a plan with non-conforming entries exercising the conversion fallback, re-validated clean.
**Patterns to follow:** KTD5.D1 in the 2026-12-04 plan (established amendment pattern).
**Test scenarios:** None — verification unit.
**Verification:** Sweep returns only owner and plan-document hits; dry run produces no silent zeros; conversion-fallback simulation validates clean; amendment D-entry present with Source and Why; KTD5 text, the U3 shape list, and the U3 test scenarios carry the heading contract with glossed pointers at both sites.

#### U6.D1. Amendment lands in place; dry run treats plans as historical

**Decision:** The 2026-12-04 amendment updates KTD5's text and the U3 shape list in place with pointers (not append-only), and the dry run treats plans as historical examples rather than canon.

**Why:** An append-only amendment leaves the retired shapes live in the text implementers actually read; shipped plans reflect past standards and must not gate or define current behavior.

**Source:** user, 2026-12-07 approved review agent Documentation's proposal (finding 2) with the user's canon rule (finding 6 rider) in the round-1 walk-through

#### Units.D1. Requirement-to-unit trace completed

**Decision:** U2 (secondary format surfaces) claims R6 (ts-plan SKILL.md authoring instructions) on its Requirements line; U3 (extractor rewrite) and U4 (validation script and ts-plan wiring) each claim R13 (test coverage), mirroring how R12 (mutation-site wiring) already spans U4 and U5.

**Why:** The per-unit Requirements lines read as exhaustive; R6 and R13 were implemented by unit Files lists but assigned to no unit, so the trace looked like deliberate scope cuts rather than omissions.

**Source:** review agent Coherence, 2026-12-07 round-1 doc review

---

## Sources & Research

- #135 decisions (2026-12-07): the morning ratification (heading contract, boundary, extractor rewrite) and the evening removal ruling — the canonical direction this plan implements; #245, #246, #131, #121 (work items); epic #247 (sequencing rules); #239 plan U3/KTD5 (gloss-map dependency).
- `docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md` — one-canonical-copy ownership, replace-not-stack, de-facto carrier sweep (KTD6, U2, U6).
- `docs/solutions/architecture-patterns/doc-review-gloss-rule-dentry-emission.md` — D-entry boundary: separate type, body never leaks into parent spec, ledger suppression (marker exemption).
- `docs/solutions/tooling-decisions/compliance-gate-scope-classification.md` — "gate greps, suites assert"; false-green/false-red resolution behind KTD5's enforcement split.
- `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md` — extractor's founding contract and consumers; §3 supersession scope.
- `docs/solutions/tooling-decisions/claude-code-plugin-script-path-resolution.md` — `${CLAUDE_PLUGIN_ROOT}` guarded-invocation tier for all new skill-side references.
- `docs/standards/script-standards.md`, `docs/standards/testing-standards.md` — script tiers, fleet-help contract, test naming and coverage rules for U3/U4.
- `docs/pull_requests/229_002-remediation-plan.md` — the parked blank-line-bullet fabrication defect U3's heading-bounded D-entry bodies fix.
