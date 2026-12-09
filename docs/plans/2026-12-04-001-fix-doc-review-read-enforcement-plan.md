---
title: "fix: Enforce required reference reads and ID glosses in ts-doc-review and ts-plan (#239)"
type: fix
date: 2026-12-04
deepened: 2026-12-04
status: planning
---

# fix: Enforce required reference reads and ID glosses in ts-doc-review and ts-plan (#239)

## Summary

Make the reference reads that ts-doc-review and ts-plan prescribe mechanically enforceable instead of prose-only: a disk-state-armed AskUserQuestion gate declared in each skill's SKILL.md frontmatter that verifies Read-tool evidence in the session transcript, printed read receipts as the user-visible acknowledgment, a shared gloss-map extraction script writing a run-keyed file both skills read, and a precedence line asserting skill formats over brevity/style plugins. Prior fixes (#224, #229, #235, #236) were all prose-only and did not hold; this plan adds the enforcement layer, not another wording pass — contingent on U1's spike validating the hook mechanism. On a no-go outcome the spike reports its findings to the owner with a recommendation and the owner decides the next step; until a hook ships, receipts and the gloss script are the same forgeable prose-compliance class and the #239 failure mode stays live.

---

## Problem Frame

In a full interactive ts-doc-review run (issue #239, critical), the orchestrator never read `references/walkthrough.md` — it grepped the file and moved on. `references/synthesis-and-presentation.md` (48.9KB) was read via `cat` through Bash, truncated at the Bash tool's ~30,000-character output ceiling, and the run continued on the partial read. The Phase 1 ID-to-gloss map was never derived, so bare `U#`, `R#`, and KTD IDs reached the user. The prescribed per-finding question format and the fixed A–D routing question were replaced with improvised shapes, and the Phase 4 report was never printed. A session-level brevity hook (ADHD-mode style) compounded the format drift.

The root cause is structural, not editorial: content pulled in with `@./references/...` includes (three repo-wide) is always in context and always followed; prose-mentioned reads are skippable, and nothing verifies them. Every prior fix improved the content of files the orchestrator was not compelled to open — "an unread contract is an unenforced one" (`docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md`). ts-plan carries the same pattern: seven mandated reference loads are prose-only, and its SKILL.md already documents the failure mode at Phase 5.3.8 ("without it, the agent renders the post-generation menu... and stops without firing the routed action").

Origin: GitHub issue #239 with owner direction in comments — the hook is acceptable only if scoped to these skills' runs; the gloss map should come from a script that writes a file both skills read; ts-plan needs the same or similar treatment.

#### ProblemFrame.D1. Epigraph quote reattributed to canonical-rule doc

**Decision:** The "an unread contract is an unenforced one" citation now names `docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md` (its actual home, line 61) in the Problem Frame and Sources & Research; the gloss-rule doc keeps only the verified-handoff attribution it owns.

**Why:** The phrase appears nowhere in the gloss-rule doc; a reader tracing the epigraph landed in a file that does not contain it, and the sentence following the quote in its real home continues into the guarded-fallback rule U5's documentation pass rewrites.

**Source:** review agent documentation-reviewer, 2026-12-04

---

## Requirements

### Read enforcement (ts-doc-review)

- R1. After Phase 3 entry — immediately after the last dispatched reviewer returns (dispatch mode) or immediately after inline review work completes (no-dispatch/fallback mode), the KTD2.D2 definition — a run reads `skills/ts-doc-review/references/synthesis-and-presentation.md` and `skills/ts-doc-review/references/walkthrough.md` to EOF — Read tool only, `offset` continuation on `PARTIAL view` — before any gated question or synthesis output.
- R2. Each required read is acknowledged with a receipt line `<path> (<N> lines) read` where N matches the file's actual line count, printed before the first gated question.
- R3. While the gate is armed (the run's state file exists and is fresh), an AskUserQuestion is denied with a model-visible reason until the transcript's Read tool_use/tool_result pairs cover each required file to EOF at or after the state file's arming timestamp. Read-event path resolution:
  - Required files resolve against the active skill root — `<root>/skills/<skill>/references/<file>`, derived from the hook's own install location rather than guessed
  - The `skills/<skill>/references/<file>` suffix is the fallback when root resolution fails
  - A repo checkout sharing the suffix therefore cannot satisfy a plugin-cache gate
  - Cross-skill collisions (ts-plan and ts-brainstorm both ship `references/synthesis-summary.md`) stay excluded either way (KTD2.D4)

#### Requirements.D1. R3 read evidence names tool_use/tool_result pairs

**Decision:** R3's gate predicate reads "Read tool_use/tool_result pairs" (not "Read tool_use events"), matching KTD2, KTD3, U4, and the HTD flowchart.

**Why:** Read coverage to EOF is provable only from tool_result output; an implementer building the predicate from R3's wording alone under-verifies coverage.

**Source:** review agent coherence, 2026-12-04

### Format and gloss integrity

- R4. Per-finding questions carry the prescribed heading and the three labeled lines, and the routing question uses its count line, summary line, and fixed options A–D — format ownership stays in the reference files; this plan guarantees the files are read.
- R5. Every plan-item ID in question text and option labels carries its parenthetical gloss when the document under review — or the plan's origin document, for ts-plan — defines it; the hook denies only on positive evidence from the run's gloss-map file, so tokens no read document defines are never denied.
- R6. Behavior is identical with a session-level brevity/style hook active — enforced by the gate's format-presence check (per-skill named shape sets in frontmatter config, one shape per prescribed question form with its own discriminator and pattern list, keyed to the R13 marker), with the precedence line as defense-in-depth.

### Shared tooling

- R7. One shared script extracts ID-to-gloss pairs from plan and requirements documents — heading IDs and bullet-prefix IDs — to a run-keyed file both skills read (`plan-gloss-<run_id>.json`), replacing ad-hoc in-context derivation.
- R8. One hook script with one logic serves both skills; per-skill differences are configuration only (required-file list, gate tag, deny prefixes, format patterns (superseded by U4.D2's named `--shape` sets), staleness bound).
- R9. The hook fires only while the owning skill's run is active — declared in SKILL.md frontmatter, never in plugin-level `hooks/hooks.json`.

### ts-plan parity

- R10. ts-plan's mandated reference loads get the same read mechanics and receipts, and its gate covers every fixed-form question from Phase 2 onward — improvised Phase 2 clarifying questions pass with the KTD12 advisory (boundary recorded in U6) — dispatch or no dispatch.

### Constraints

- R11. Shared templates stay in separate reference files: nothing copied inline into SKILL.md, and label wording never duplicated into hook code.
- R12. Reference files are not split — Read-tool mechanics cover them (both gated files are well under the one-call limit).
- R13. Every question a gated skill prescribes carries `metadata: {"gate": "<gate-tag>"}` in its AskUserQuestion tool_input. The hook enforces fully on marker match; a shaped-but-unmarked question is denied once as missing-gate-marker without advancing the strike counter; an unmarked question matching no prescribed shape is allowed with a `systemMessage` advisory — the gate never denies an off-skill or improvised question that matches no prescribed shape; an off-skill question that shape-collides with a prescribed form receives the bounce and is the recorded residual (Requirements.D4, AE12).

#### Requirements.D2. Shape sets, provenance marker, and suffix pinned (walk-through round 2)

**Decision:** R3's path canonicalization is pinned to the `skills/<skill>/references/<file>` suffix (amended by Requirements.D4: active-root resolution first, suffix as fallback); R6 names per-skill shape sets keyed to a new R13 (gate marker in AskUserQuestion `metadata`, one no-strike bounce for shaped-but-unmarked questions, allow-plus-advisory for unmarked unknown shapes); AE4's denial clause is reworded to per-finding questions, AE7 to "past the staleness bound," and AE10/AE11 are added pinning the marker semantics.

**Why:** A flat format-pattern list denies the skills' own disjoint compliant shapes (routing vs. per-finding vs. menu); a two-segment suffix lets a sibling skill's same-named file satisfy the gate; and without a per-question provenance key the armed gate denies off-skill questions — the owner's hook-scoping constraint. The marker design approximates per-question keying as closely as the hook API allows.

**Source:** user, 2026-12-05 walk-through — approved review agents feasibility, adversarial, and product-lens's marker proposal (chosen over shape-allowlist-only and strict deny-unknown)

#### Requirements.D3. Read trigger defined for both dispatch and no-dispatch modes (walk-through round 3)

**Decision:** R1's read trigger and U5's SKILL.md:261 rewrite carry the KTD2.D2 both-mode definition — immediately after the last dispatched reviewer returns (dispatch mode) or immediately after inline review work completes (no-dispatch/fallback mode).

**Why:** R1's "After Phase 3 entry" and U5's "post-dispatch reads" wording read as a no-op on no-dispatch/fallback runs, where the reads are owed but no dispatch ever completes — the same under-coverage KTD2.D1 refactored out of the arming anchor.

**Source:** user, 2026-12-05 walk-through — approved review agent coherence's proposal

#### Requirements.D4. Active-root path matching, scoped never-deny guarantee, U# family (CodeRabbit review round 4)

**Decision:** R3's read-evidence path matching resolves required files against the active skill root (derived from the hook's own install location), with the two-segment suffix as fallback (amends Requirements.D2 and KTD2.D2 — KTD2.D4); R13's never-deny guarantee is scoped to off-skill and improvised questions matching no prescribed shape — a shape-colliding off-skill question receives the bounce and is the accepted residual (Risks, AE12, KTD12.D2); R7/KTD5's bullet-prefix families gain `U#` (KTD5.D3).

**Why:** A repo checkout and the installed plugin cache can both match the two-segment suffix while differing in content — suffix-only matching lets a read of the wrong copy satisfy the gate; R13's unscoped wording promised what the ratified bounce design cannot deliver (an off-skill question matching a discriminator is indistinguishable at the hook layer); and a requirements doc carrying `- U1.` bullets would leave U1 unmapped and pass bare.

**Source:** user, 2026-12-05 — approved CodeRabbit findings 2, 3, and 5 (fix)

#### Requirements.D5. R3 restructured; R8 supersession pointer (verification round 1)

**Decision:** R3 is restructured into the operative rule plus enumerated path-resolution conditions (content unchanged, per KTD12.D3); R8's config parenthetical gains a supersession pointer to U4.D2's `--shape` sets, with the matching pointer added at U4.D1 (U4.D5).

**Why:** Same one-pass-readability rationale as KTD12.D3; and an implementer configuring from R8 alone could build the flat pattern list U4.D2 explicitly rejected.

**Source:** user, 2026-12-05 — verification round 1 (ts-verify-implementation), findings 5 and 8 (fix)

---

## Key Technical Decisions

- KTD1. Enforcement is a PreToolUse hook on AskUserQuestion declared in each skill's SKILL.md frontmatter, not in plugin `hooks/hooks.json`. Plugin hooks register session-wide and would gate every skill's questions — the exact shotgun the owner rejected; frontmatter hooks register when the skill is invoked and deregister on exit (documented at code.claude.com/docs hooks reference). User constraint: hook acceptable only if scoped to these skills' runs. Rejected alternative — @-include: the two gated files (~49KB and ~46KB) stay hook-enforced rather than @-included because includes would load ~95KB into every invocation's context regardless of flow (early exits, Phase 0-only sessions, headless runs), while the gate forces the reads only when questions will actually fire — and receipts must exist as transcript evidence independent of context presence. The gate-versus-include decision rule is codified as a written standard (U5 writes `docs/standards/skill-reference-loading.md`) so future skill authors inherit the answer.
- KTD2. The gate predicate reads run state from disk, not transcript forensics, and passes on Read tool_use evidence. The skill writes a state file `${TMPDIR:-/tmp}/ts-gate-<gate-tag>-<session_id>-<run_id>.json` — carrying `{run_id, armed_at, gloss_file, required}` — at the phase boundary where read obligations begin: Phase 3 entry for ts-doc-review — the moment reviewer findings are complete: immediately after the last dispatched reviewer returns (dispatch mode) or immediately after inline review work completes (no-dispatch/fallback mode), in both modes before the R1 reads and synthesis output — and Phase 2 entry for ts-plan on full runs, or the Phase 0.1 resume short-circuit's entry into Phase 5.3 on resume runs. Both boundaries are reached on every run, dispatch or no dispatch, by construction. While the file exists and is fresh the gate enforces; the skill deletes it at run completion, and frontmatter deregistration on skill exit backstops it; an abandoned run's file goes stale by mtime against a coarse absolute bound (default 24h) — hours are defensible where event counts are a moving target. Read evidence stays transcript-honest: Read tool_use/tool_result pairs at or after `armed_at` must cover each required file to EOF — the timestamp anchors the window exactly, so no event-count recency parameter exists. `armed_at` is written in the timestamp format the transcript's event fields carry (pinned by U1 spike q3's verbatim schema recording); the hook performs no timezone conversion — a format mismatch at runtime is an internal error and fails open per KTD9. Read-event path matching resolves each required file against the active skill root — the hook derives `<root>/skills/<skill>/references/<file>` from its own install location — with the two-segment suffix as fallback when root resolution fails (KTD2.D4). At Phase 1, before proceeding, the run sweeps leftover `ts-gate-<gate-tag>-<session_id>-*.json` files for the session (aborted-run residue — see KTD2.D3). Receipt text is never gate evidence: it is forgeable by the same compliance failure the issue documents. User decision, 2026-12-04 review walk-through: sentinel arming, event-class scoping, and the recency window are refactored away — arming tied to agent dispatch both over-triggers (a dispatch does not mean a question is coming) and under-covers (a no-dispatch run still owes enforcement).
- KTD3. Receipts reuse the bootstrap-ack shape — one line per file, `<path> (<N> lines)` (extended with the ` read` suffix per R2's receipt literal: `<path> (<N> lines) read`) — as the user-visible acknowledgment and the headless run's evidence layer. Enforcement reads the transcript's Read tool_use/tool_result pairs (path, offset, coverage) to EOF; a receipt count that drifts from the on-disk line count is reported as a `systemMessage` advisory, not a denial — transcribed text is weaker evidence than the events the transcript already holds.
- KTD4. Read mechanics: the Read tool only (never `cat`/`head`/`sed`), `offset` continuation on `PARTIAL view` until an offset past the last line returns the line count. No file splits: Read returns up to 25,000 tokens per call and refuses only files over 256KB — both gated files fit in one call; the #239 truncation was the Bash tool's output ceiling. User decision, 2026-12-04.
- KTD5. A shared script `scripts/extract-gloss-map.py` extends the rewritten `scripts/extract-ktds.py`'s contract (argv document path, JSON stdout, `--help` answered before argument validation, file errors as JSON with exit 1, executable bit) — the rewritten extractor consumes the shared grammar module `scripts/lib/ktd_contract.py`, and the gloss-map script inherits that heading contract; `--output PATH` and the JSON missing-argument error are deliberate additions the precedent lacks — extract-ktds.py takes no `--output` and prints plain-text usage to stderr on missing argv (owner direction: the script writes the file). It must cover bullet-prefix IDs (`R#`, `U#`, `F#`, `AE#`, `A#`) as well as heading IDs (`### U1. Name`, `#### U3.D1. Title` — KTDs are headings now, so `KTD#` heading coverage is the KTD H3 form `### KTDn. Title`) — a heading-only derivation silently empties on requirements documents, exactly where the gloss rule bites. Retired bold/list/hyphenated KTD recognition is gone — those shapes now produce contract warnings in the extractor (`legacy-shaped` for list and bold forms, `malformed-heading` for the retired `### KTD-3.` heading form; see U3.D2 of docs/plans/2026-12-07-001-fix-ktd-contract-plan.md), which the gloss map must not treat as ID sources. First occurrence wins with duplicates reported; composite tokens (`U2 step 4`) resolve consumer-side via parent; output file is keyed by run-id under `${TMPDIR:-/tmp}` with one shared naming convention, `plan-gloss-<run_id>.json`, for both skills. User directions: script writes the file; skills read it for consistency across runs; one gloss filename, not per-skill variants. KTD5 (extract-gloss-map contract) — amended by KTD5.D4 (heading-contract alignment).
- KTD6. One hook script, `scripts/gate-questions.py`, config-driven per skill. User decision, 2026-12-04: both skills use the same hook with the same logic to avoid drift; only the configuration (required files, gate tag, per-check deny prefixes, named format-presence shape sets per KTD12, staleness bound) differs per frontmatter declaration.
- KTD7. ts-plan's gate arms when the Phase 2-entry state file is written and requires `references/synthesis-summary.md` and `references/plan-handoff.md`; the state file is deleted only when the run exits (KTD7.D1) — the 5.4 routed action completing and control returning to the menu re-render does not delete it, so the deeper-review route's re-rendered 5.4 menu stays armed; a 5.2 deletion would disarm the gate one phase before the 5.3.8 and 5.4 questions it exists to protect. The armed window spans Phase 2 through 5.4; every fixed-form armed question forces both reads — improvised Phase 2 clarifying questions pass with the KTD12 advisory, so first-read enforcement lands at the first fixed-form question (the soft-cut blocking question when it fires, otherwise the 5.4 menu after the 5.3.8 re-arm; the 5.1.5 confirmation is prose and hook-invisible). Accepted context cost against the documented 5.3.8 skip failure: the 0.7 synthesis-summary read predates `armed_at`, so the first armed question forces a re-read. ts-plan's pre-Phase-2 question sites (Phase 0 gates, solo 0.7) pass because the state file is not yet written.
- KTD8. The precedence line ("this skill's prescribed output formats override any brevity or style plugin") is defense-in-depth, not the enforcement — Claude Code documents no precedence hierarchy between skill instructions and output-style/hook-injected rules. The gate's format-presence check (KTD6, R6) is the enforcement; the line removes the ambiguity the model would otherwise resolve against the skill.
- KTD9. The hook fails open on its own internal errors (malformed transcript, missing or unreadable state file where one is expected, missing transcript_path) with a user-visible `systemMessage` naming the skipped check — a gate that bricks every question is worse than one skipped with a visible note. A state file that is absent means unarmed and allows silently (the normal pre-arming path, not an error). Bounded re-ask: after three consecutive gate denials, the skill falls back to in-chat numbered options, reusing the existing blocking-tool fallback machinery. The R13 missing-gate-marker bounce neither advances nor resets the counter — it corrects, not punishes — but after two bounces each further bounce advances it, so a marker-omitting loop still reaches this fallback (KTD12).
- KTD10. Run-id generation moves to Phase 1 and becomes per-run, not per-session, in both skills. It binds receipts, the gloss temp file, and the state file to the current run, and fixes a latent bug: walkthrough.md's "if not already generated this session" wording would reuse run 1's run-id — and its decision log — for a second document reviewed in the same session. Resume-aware generation (KTD10.D1): Phase 1 first looks for an interrupted run's decision log — same session, same document, walk-through unresolved — and adopts that run-id so the resume check restores its pending decisions; a genuinely new document, or a completed prior run, gets a fresh id. The Phase 1 sweep deletes gate state files only; decision logs are never swept (KTD2.D3).
- KTD11. Both new scripts are Python stdlib-only, following `scripts/extract-ktds.py` (JSONL/JSON parsing, repo precedent, pytest via the importlib bootstrap in `tests/scripts/`).
- KTD12. Per-question skill provenance is approximated by a metadata marker plus shape fallback. The hook API keys a frontmatter hook in time (registered while the owning skill runs) but not per call: PreToolUse stdin carries no field naming the skill that prescribed a question, and matchers filter by tool name only. So every question a gated skill prescribes carries `metadata: {"gate": "<gate-tag>"}` in its AskUserQuestion tool_input, and the hook judges each incoming question by these marker/shape semantics:
  - Marker names this gate-tag → full enforcement of reads, gloss, and format against the question's named shape; a marked question matching no configured shape enforces reads and gloss, then allows with a `systemMessage` advisory naming the unconfigured shape (a configuration gap degrades to visibility, not denial; the format deny fires only when a matched shape's patterns are missing)
  - No marker, discriminator match → denied once as missing-gate-marker without advancing the strike counter; the model re-asks with the marker at near-zero cost; after two bounces each further bounce advances the counter so the KTD9 fallback stays reachable
  - No marker, no discriminator match → allowed with a `systemMessage` advisory — off-skill and improvised questions that match no prescribed shape stay visible and are never denied; an off-skill question that shape-collides with a prescribed form receives the missing-marker bounce and, past two, advances strikes — the accepted residual (Requirements.D4, AE12)
  - Marker names a different gate-tag → the question is not this hook's to judge: the hook yields entirely (reads, gloss, format), superseding the staged freshness-yield rule for nested cross-skill runs (KTD2.D3) Boundary, accepted: the hook verifies compliance with a prescribed flow — it cannot force a noncompliant run to use the flow. A run that improvises every question sits outside hook reach until a marked or shaped question fires, where the read gate bites; receipts and provenance lines remain the evidence layer for the rest. User decision, 2026-12-05 walk-through: the owner's constraint — hooks keyed to the skills themselves, and if they couldn't be, talk first — produced this design over shape-allowlist-only (drift invisible) and strict deny-unknown (denies off-skill questions, violating the constraint); U1 spike q10 verifies `tool_input.metadata` reaches hook stdin; if it does not, shape presence alone identifies prescribed questions — a discriminator match receives full read/gloss/format enforcement with no marker requirement and no bounce, denials advance the strike counter normally, and nested-run scoping degrades to shape disjointness (recorded as a residual risk in Risks & Dependencies).

#### KTD5.D1. extract-ktds.py contract attribution corrected

**Decision:** KTD5 and U3 state the `--output` flag and the JSON missing-argument error as deliberate additions to extract-ktds.py's contract, not inherited from it.

**Why:** The precedent script takes no `--output` and prints plain-text usage to stderr on missing argv — only its file-level errors are JSON with exit 1. An implementer mirroring the cited file verbatim would fail U3's pinned scenarios; the enumerated contract, not the precedent file, is authoritative.

**Source:** review agent documentation-reviewer, 2026-12-04 extract-ktds.py contract attribution

#### KTD2.D1. Arming refactored from transcript sentinels to disk state

**Decision:** The gate arms on a run-state file written at the phase boundary where obligations begin (Phase 3 entry for ts-doc-review, Phase 2 entry — or the Phase 0.1 resume short-circuit — for ts-plan) and disarms on file deletion at completion plus mtime staleness (24h) for abandoned runs; read evidence is Read tool_use events at or after the file's `armed_at` timestamp (amended by Requirements.D1: tool_use/tool_result pairs). The dispatch sentinel, completion sentinel, event-class scoping, and the event-count recency window are deleted from the design.

**Why:** Sentinel arming tied enforcement to agent dispatch — which over-triggers (a dispatch does not mean a question is coming) and under-covers (a no-dispatch run still owes enforcement) — and the recency bound policing sentinel staleness was an un-pinnable moving target. Disk state anchors every question the predicate needs to facts (file existence, file timestamp, event timestamps) instead of reconstructed transcript forensics, following the repo's disk-state-first posture.

**Source:** user, 2026-12-04 review walk-through — refactored the sentinel premise after challenging findings 6 and 11

#### KTD2.D2. Arming anchor relabeled Phase 3 entry; armed_at format and evidence suffix pinned

**Decision:** ts-doc-review's arming anchor is relabeled from "Phase 4 entry" to Phase 3 entry — the moment reviewer findings are complete (immediately after the last dispatched reviewer returns in dispatch mode; immediately after inline review work completes in no-dispatch/fallback mode), before the R1 reads and synthesis output. `armed_at` is written in the transcript's own timestamp format (pinned by U1 spike q3), with runtime format mismatch failing open per KTD9; Read-event path matching canonicalizes to the `skills/<skill>/references/<file>` suffix (amended by KTD2.D4: active-root resolution first, suffix as fallback).

**Why:** The reads precede synthesis output, so the write site sits at Phase 3's input boundary, not Phase 4 entry — an implementer following the old label writes the state file after the reads, and R3's at-or-after-`armed_at` predicate then denies every armed question on a compliant run. An unpinned timestamp format risks silent timezone skew (wrong denials or stale reads counted fresh); a two-segment suffix lets ts-brainstorm's `references/synthesis-summary.md` satisfy ts-plan's gate. The no-dispatch definition makes KTD2's every-run claim true by construction, matching U6.D1's precedent.

**Source:** review agent coherence and feasibility, 2026-12-05

#### KTD2.D3. Stale-arm sweep at Phase 1; nested cross-skill resolution recorded, single state file rejected

**Decision:** At Phase 1, before the run proceeds, both skills delete any leftover `ts-gate-<gate-tag>-<session_id>-*.json` files for the session (aborted-run residue — the sweep converts the leftover window from "unbounded until the 24h staleness bound" to "cleared at next invocation"). For nested cross-skill runs, a single per-session state file was considered and rejected: obligations are per-run (a nested doc-review run's reads, gloss file, and strike counter are its own — stack frames, not one mutable frame), and a single file would need save/restore choreography and would disarm ts-plan's gate the moment the nested run arms. Cross-skill questions are resolved by KTD12's marker: a marker naming the other gate-tag means the hook yields entirely; the staged freshness-yield rule (freshest armed skill owns shape enforcement) is superseded by it.

**Why:** The hook globs the freshest state file with no run-id knowledge, so an aborted run's fresh leftover file denies a same-skill re-run's pre-arming questions for up to 24h (breaking AE3's premise inside the bound). The owner's one-active-asker observation — only one skill shows questions to the user at a time — is real, but it argues for per-question ownership (the marker), not for collapsing per-run obligation records into one file. Marker-yield handles the nested case with no ordering assumptions, where freshness-yield misjudges whenever the outer skill re-arms while a nested run is in flight.

**Source:** user (single-file challenge, one-active-asker framing; marker supersession), review agent coherence and product-lens, 2026-12-05

#### KTD1.D1. @-include rejection recorded; decision rule codified as a standard

**Decision:** KTD1 records why the two gated files are not @-included (deferred-load context cost, receipts-as-evidence independence), and U5 writes the gate-versus-include decision rule into `docs/standards/skill-reference-loading.md`.

**Why:** The plan's own premise names @-include content "always followed," and the skill already @-includes two references — without a recorded tradeoff, U5's implementer and every future retrofit site re-derive or contradict the choice.

**Source:** user, 2026-12-04 approved review agent product-lens and adversarial's proposal, adding the standards-doc requirement

#### KTD5.D2. Gloss and format evaluation targets pinned (walk-through round 3)

**Decision:** Both checks evaluate against the assembled text of each entry in `tool_input.questions` — question text, then each option's label and description, newline-joined; a multi-question call is judged per question with the strictest result returned (amended by KTD5.D3: format-presence patterns are bound to their prescribed field — the question text — while the discriminator and the gloss check keep the assembled text). ID-token extraction runs word-boundary matching over the R/U/KTD/F/AE/A families, and dotted composites (e.g. `U3.D2`) do not count as their parent token.

**Why:** "The question text" was undefined — label-only or description-only gloss tokens would pass the check while the rendered question still carries bare IDs; and a naive word-boundary match counts `U3.D2` as `U3`, denying every composite reference the plan format prescribes. Recorded here because KTD5 owns the gloss map's consumption contract; U4's Approach carries the same text at the implementation site.

**Source:** user, 2026-12-05 walk-through — approved review agent feasibility's proposal

#### KTD12.D1. Marker semantics completed: advisory edges, bounce bound, q10 fallback, full site enumeration (walk-through round 3)

**Decision:** A marked question matching no configured shape enforces reads and gloss, then allows with a `systemMessage` advisory naming the unconfigured shape (a configuration gap degrades to visibility, not denial); the format deny fires only when a matched shape's patterns are missing. Missing-marker bounces are bounded — after two, each further bounce advances the strike counter (KTD9). If spike q10 finds `tool_input.metadata` absent from hook stdin, shape presence alone identifies prescribed questions: full enforcement on discriminator match, no marker requirement, no bounce, strikes live, nested-run scoping degrading to shape disjointness (residual risk in Risks & Dependencies). Every fixed-form site is enumerated: seven in ts-doc-review (U5) (amended by KTD12.D2: eight — open-questions-defer.md's append-failure site joins), five in ts-plan (U6), each with a bidirectional marker grep.

**Why:** The composite resolved three conflicting round-3 proposals (deny-unknown, allowlist-only, marker-plus-shape): strict deny re-creates the owner-rejected off-skill denial, allowlist-only leaves configuration drift invisible, unbounded bounces never reach the KTD9 fallback when a run omits markers entirely, and partial site lists leave prescribed questions format-unchecked.

**Source:** user, 2026-12-05 walk-through — approved the composite from review agents coherence, feasibility, scope-guardian, and adversarial

#### KTD.D1. D-entry Sources lead with the user (walk-through round 3)

**Decision:** D-entry Sources record the approver first — `user, <date> [walk-through — ]approved review agent <Name>'s proposal` — with agent attribution preserved after. This round normalized the exemplars (Requirements.D2, U1.D1, U1.D2, U4.D2, U6.D3, U6.D4, and the KTD2/KTD1 plural fixes); the remaining legacy Sources are normalized in a follow-up PR tracked as issue #241.

**Why:** The D-entry is the ratified-decision record — leading with the reviewer misattributes authority, since decisions are the user's and only the proposals are the agents'.

**Source:** user, 2026-12-05 walk-through — approved review agent documentation's proposal, adding the tracking issue

#### KTD2.D4. Read-evidence path matching resolves against the active skill root (CodeRabbit review round 4)

**Decision:** Read-event path matching resolves each required file against the active skill root — the hook derives `<root>/skills/<skill>/references/<file>` from its own install location — with the `skills/<skill>/references/<file>` suffix as fallback when root resolution fails; cross-skill collisions stay excluded under both. U4 gains a two-roots-same-suffix fixture (a checkout read does not satisfy a plugin-cache gate). Amends KTD2.D2's suffix pin and R3.

**Why:** This repo's daily workflow has the checkout and the installed plugin cache coexisting with the same suffix and different content; suffix-only matching lets a read of the stale copy satisfy the gate — the wrong-copy read is exactly the failure class the gate exists to catch.

**Source:** user, 2026-12-05 — approved CodeRabbit finding 2 (fix)

#### KTD5.D3. U# joins the bullet-prefix families; format patterns bound to the question text (CodeRabbit review round 4)

**Decision:** The bullet-prefix families gain `U#` (plan-sections.md permits `U1.` as a bullet prefix, so requirements docs carrying unit bullets extract fully; U3 gains the fixture); the format-presence check's patterns are bound to their prescribed field — the per-finding heading and labeled lines are required in the question text — while the discriminator and the gloss check keep KTD5.D2's assembled text. Amends KTD5.D2.

**Why:** A requirements doc defining `- U1. …` would leave U1 unmapped and pass bare; and a per-finding question with its labeled lines moved into an option description renders without finding context in the question the user reads — assembled-text format matching could not tell, so the field binding keeps the check honest about what the question itself carries.

**Source:** user, 2026-12-05 — approved CodeRabbit findings 5 and 6 (fix)

#### KTD7.D1. State-file deletion moves to run exit (CodeRabbit review round 4)

**Decision:** ts-plan's state file is deleted only when the run exits; the 5.4 routed action completing and control returning to the menu re-render does not delete it — the deeper-review route's re-rendered 5.4 menu stays armed, and 5.3.8-epoch read evidence carries through menu loops. Amends KTD7, U6.D1, U6's Approach and trace, and AE9.

**Why:** Deletion at menu-return disarmed the gate exactly when the menu can re-fire — the deeper-review route re-renders the 5.4 menu, and a post-return question would pass ungated, bypassing every check the 5.3.8 re-arm exists to enforce.

**Source:** user, 2026-12-05 — approved CodeRabbit finding 8 (fix — deletion at run exit chosen over deletion at routed-action completion)

#### KTD10.D1. Run-id generation is resume-aware; sweep separates state files from decision logs (CodeRabbit review round 4)

**Decision:** Phase 1 first looks for an interrupted run's decision log — same session, same document, walk-through unresolved — and adopts that run's run-id so the resume check restores its pending decisions; a genuinely new document, or a completed prior run, gets a fresh id. The Phase 1 sweep deletes gate state files only; decision logs are never swept. Amends KTD10 and U2 (U2.D2).

**Why:** Per-run ids are correct for the cross-document contamination they fix, but the interrupted-walkthrough resume check matches the decision log by run-id — a fresh id on reinvocation of the same document loses the pending Apply decisions, repairing one bug by breaking the resume path; and an over-broad sweep would delete the very log the adoption rule needs.

**Source:** user, 2026-12-05 — approved CodeRabbit finding 4 (fix)

#### KTD12.D2. Never-deny guarantee scoped; ts-doc-review site count is eight (CodeRabbit review round 4)

**Decision:** KTD12's never-deny guarantee is scoped to off-skill and improvised questions matching no prescribed shape — a shape-colliding off-skill question receives the missing-marker bounce and, past two, advances strikes (Risks residual, AE12, Requirements.D4). The ts-doc-review gated-site count is eight (U5.D6): KTD12.D1's and U5.D5's "seven" is superseded by open-questions-defer.md's append-failure question joining the set.

**Why:** An off-skill question whose text matches a discriminator is indistinguishable from the skill's own unmarked question at the hook layer; the ratified bounce design keeps marker adoption, so the collision is recorded as the bounded residual rather than silently breaking R13's guarantee. The append-failure question is prescribed by the skill — ungated, it could fire without reads on the exact failure path where the run is already degraded.

**Source:** user, 2026-12-05 — approved CodeRabbit findings 3 and 7 (fix)

#### KTD2.D5. KTD2.D1 evidence wording pointer (verification round 1)

**Decision:** KTD2.D1's "Read tool_use events" gains an amendment pointer naming Requirements.D1's "tool_use/tool_result pairs" as current.

**Why:** tool_use alone shows a Read fired; only the tool_result shows EOF coverage — an implementer building the predicate from KTD2.D1 alone under-verifies.

**Source:** user, 2026-12-05 — verification round 1, finding 3 (fix)

#### KTD3.D1. Receipt literal pinned (verification round 1)

**Decision:** KTD3 and U5's Patterns-to-follow state the receipt literal explicitly: the bootstrap-ack shape extended with the ` read` suffix — `<path> (<N> lines) read` per R2 (U5.D7 carries the U5 site).

**Why:** R2 and KTD3 cited two different literals for the same printed line; the suffix distinguishes a read receipt from a subagent ack in transcript evidence.

**Source:** user, 2026-12-05 — verification round 1, finding 4 (fix)

#### KTD12.D3. Marker/shape semantics restructured to enumerated branches (verification round 1)

**Decision:** KTD12's single multi-clause sentence is restructured into the operative rule plus three enumerated branches (marker-match, no-marker-shaped, no-marker-unshaped), content unchanged; R3 is restructured the same way (Requirements.D5).

**Why:** Single sentences carrying five-plus nested qualifications fail one-pass readability — the implementer building the hook from this spec could mis-parse or skip the operative rule. Structure only; every ratified condition survives verbatim.

**Source:** user, 2026-12-05 — verification round 1, finding 8 (fix per user direction — spec readability; the matching logic stays in gate-questions.py, and runtime skill prose gains only the one-line compliance rule, U5.D7/U6.D7)

#### KTD5.D4. Heading-contract alignment (cross-plan amendment)

**Decision:** KTD5 and U3 now target the rewritten heading-contract extractor — extract-gloss-map.py extends the rewritten `scripts/extract-ktds.py` (shared grammar module `scripts/lib/ktd_contract.py`), covers KTD IDs via the markerless H3 form `### KTDn. Title`, and treats retired bold/list/hyphenated KTD shapes as unrecognized-content warnings, never ID sources.

**Why:** the 2026-12-07 KTD contract plan (R15) amended this plan's U3 dependency so the not-yet-implemented gloss-map work inherits the new grammar instead of re-importing banned legacy parsing.

**Source:** user, 2026-12-08 ratified as R15 of docs/plans/2026-12-07-001-fix-ktd-contract-plan.md

---

## Scope Boundaries

Non-goals:

- Modifying user-level brevity/ADHD hook configuration — precedence is asserted at the conflict site, not changed in the user's setup.
- Retrofitting other skills (ts-code-review, ts-pr-review, ts-debug, ts-work) — the pattern proves here first.
- Subagent-side question enforcement — frontmatter hooks do not run in subagents, and no subagent asks questions today.
- Splitting reference files (R12 — Read mechanics cover them).
- Plugin-level `hooks/hooks.json` — session-wide by design (R9).

### Deferred to Follow-Up Work

- Adopting the gate/gloss tooling in the remaining skills, once the pattern holds in production runs (follow-up issue).
- Capturing the read-gate/receipt pattern in `docs/solutions/` via ts-compound after it demonstrably holds where prose did not.

---

## Risks & Dependencies

- Frontmatter hooks and the deny shape are documented but unverified in this plugin's runtime — no hook exists in the repo today. Mitigation: U1 spikes registration, deny visibility, and transcript visibility before any hook code ships; receipts are designed to stand alone, and on a failed spike the findings and a recommendation report to the owner, who decides the next step — until a hook ships, receipts and the gloss script are the same forgeable prose-compliance class and the #239 failure mode stays live.
- Same-turn transcript lag: Read tool_result metadata from the same turn as the question may not be flushed to the transcript when the hook fires. Mitigation: skill sequencing completes the reads in turns before the question turn; U1 verifies Read tool_result visibility at fire time.
- False denials of legitimate questions. Mitigation: disk-state arming (pre-Phase-2/pre-Phase-3 questions pass unarmed; per-skill gate-tag namespacing prevents cross-skill arming), positive-evidence gloss check (undefined tokens pass bare per the existing never-invent rule), staleness-bounded state files, and the three-strike in-chat fallback (KTD9).
- Transcript scan cost on long sessions. Mitigation: the scan is bounded to events at or after the state file's `armed_at` timestamp; the gloss check reads the run's gloss-map file rather than re-deriving maps.
- Transcript format drift: a format-changed transcript parses cleanly, matches no recognizable events, and allows forever — fail-open by accident, with no message. Mitigation: a parse-sanity check fails open with a `systemMessage` naming possible format drift when zero recognizable events are found; U1 records the observed event schema so drift is diffable.
- State-file trust: the file is written by skill prose, so a run that skips writing it skips enforcement silently — the same prose-compliance class the issue documents. Mitigation: the write site sits at a phase boundary every run passes (Phase 3 entry / Phase 2 entry or resume short-circuit), U5/U6 grep-verify the write instruction at assembly time, and the live-session smoke (U5/U6 verification) exercises the write end-to-end; U1's registration question covers the deregistration backstop.
- Per-question provenance gap: while a gate is armed, the hook sees every AskUserQuestion in the session and cannot know which the skill prescribed — marker matching (KTD12) is model-cooperative and forgeable by omission. Mitigation: shaped-but-unmarked questions bounce once without advancing strikes, unmarked unknown shapes pass with an advisory, and fully improvised flows sit outside hook reach by KTD12's accepted boundary — the gate verifies compliance with a flow, it cannot force the flow; receipts and provenance lines remain the evidence layer for the rest.
- q10 no-go residual: if the U1 spike finds `tool_input.metadata` absent from hook stdin, marker-based scoping is unavailable — nested-run separation degrades to shape disjointness (KTD12), and a future nested skill family with overlapping prescribed shapes would be judged under the wrong gate. Mitigation: the two skills' configured shape sets are disjoint by construction; the degradation is a known, spike-recorded condition rather than a silent one.
- Off-skill shape collision (marker world): an off-skill or improvised question whose text matches a prescribed shape's discriminator is indistinguishable at the hook layer from the skill's own unmarked question — it receives the missing-marker bounce and, past two bounces, advances strikes toward the in-chat fallback: a bounded false denial for a question the skill did not prescribe. Mitigation: the bounce is corrective (the skill's own unmarked questions re-ask with the marker at near-zero cost), discriminators are specific to each skill's prescribed forms, and R13's guarantee is scoped to questions matching no prescribed shape — the collision is the accepted residual (Requirements.D4, AE12).
- q8 no-go residual: if nested invocations cannot co-register both hooks, nested-run gate coverage degrades by which hook survives (U1 q8 records it) — outer hook only: the inner run's marked questions carry the inner gate-tag, so the surviving outer hook yields per KTD12 and they are ungated; inner replaces outer, or neither remains: the outer run's later marked questions are unprotected as well. Mitigation: none at the hook layer within the owner's scoping constraint (enforcing another gate's marked questions would violate KTD12's yield rule) — recorded as the accepted residual; receipts and provenance lines remain the evidence layer (U1.D7).
- `${CLAUDE_PLUGIN_ROOT}` substitution inside frontmatter hook command strings is documented for `hooks.json` but unverified for skill frontmatter. Mitigation: U1 spike covers it, including a foreign-project-directory run (hook handlers run in the session CWD); the fallback is a skill-anchored command path — an absolute install-time path or a runtime skill-root substitution, never CWD-relative (U1.D6).
- Session compaction can evict the read content while receipts and Read events still satisfy the gate — the failure mode in miniature. Accepted boundary: receipts prove the read happened; durability across compaction is the gloss temp file's job, not the hook's.
- Repo hygiene gates: new scripts must pass `scripts/verify-scripts.sh --all` (`--help`, exec bit, py_compile), `scripts/run-shellcheck.sh`, and `scripts/verify-script-refs.sh` (invocations in SKILL.md prose must use `${CLAUDE_PLUGIN_ROOT}/scripts/<name>`); tests land at `tests/scripts/test_<name>.py` (underscore — dash-named suites are invisible to bare pytest); `scripts/INDEX.md` regenerates via `scripts/index-scripts.py`.

Dependencies: U4 (question-gate hook script) depends on the U1 spike outcome and U3 (gloss-map script — the gloss check consumes its output); U5 (ts-doc-review integration) and U6 (ts-plan integration) depend on U2 (per-run run-id), U3, and U4.

#### Risks.D1. False-denial window relabeled to Phase 3 arming (review round 3)

**Decision:** The false-denials mitigation reads "pre-Phase-2/pre-Phase-3 questions pass unarmed" — ts-plan arms at Phase 2 entry, ts-doc-review at Phase 3 entry.

**Why:** KTD2.D2 relabeled ts-doc-review's arming anchor from Phase 4 entry to Phase 3 entry; this line was the sole surviving "Phase 4" arming reference, so a reader sizing the false-denial surface from Risks alone landed one phase late.

**Source:** review agents coherence, documentation-reviewer, 2026-12-05 round-3 silent-fix pass (stale cross-reference)

---

## System-Wide Impact

- First hook surface in this plugin: while a gated skill runs, AskUserQuestion behavior changes session-wide for that run. Blast radius is bounded by frontmatter registration (active skill runs only), the state file's existence and freshness, the KTD12 marker + shape fallback (off-skill questions pass untouched; nested cross-skill questions yield on marker mismatch), fail-open error handling, and self-identifying per-check deny prefixes (`ts-doc-review read gate:`, `ts-doc-review gloss check:`, `ts-doc-review format check:`, `ts-plan read gate:`, `ts-plan gloss check:`, `ts-plan format check:`).
- Every future ts-doc-review and ts-plan run changes shape: run-ids at Phase 1, script-driven gloss maps in TMPDIR, state files at the arming boundary, receipts after agents return. Headless pipelines gain envelope provenance lines; no repo files are written at runtime.
- Nested runs (ts-plan 5.4 routing into an interactive doc-review) register both hooks and carry both state files; both predicates must pass, which is the intended defense-in-depth. If nested co-registration fails (U1 q8), the degradation is directional and stated, not averaged: with only the outer hook active, inner-run marked questions yield per KTD12 and are ungated; with the inner replacing the outer, or neither remaining, the outer run's later marked questions are unprotected too — q8 records which outcome holds and the Risks residual entry carries it (U1.D7).

---

## Acceptance Examples

- AE1. Gate denies unread state. Given a fresh interactive doc-review run with reviewers returned, the state file written, and no required reads after `armed_at`, when the routing question fires, then AskUserQuestion is denied with a reason naming both unread files.
- AE2. Gate allows compliant state. Given both files read to EOF after `armed_at` with receipts printed, when the routing question fires, then it renders with the count line and options A–D.
- AE3. Pre-arming questions pass. Given interactive mode with no document argument, when the which-document question fires before Phase 3 entry, then it is allowed — no state file exists to arm the gate.
- AE4. Brevity-hook parity. Given a session-level brevity hook active, when a per-finding question renders, then it still carries the heading and three labeled lines taken from walkthrough.md — the format-presence check denies a per-finding question missing them (each prescribed shape carries its own pattern set, per R6).
- AE5. ts-plan armed-phase gate. Given ts-plan past Phase 2 entry (state file written) with `references/synthesis-summary.md` unread after `armed_at`, when the first fixed-form armed question fires — the soft-cut blocking question when it fires, otherwise the 5.4 menu after the 5.3.8 re-arm; the 5.1.5 confirmation is prose and hook-invisible (KTD7) — then it is denied naming that file.
- AE6. Gloss check positive evidence. Given a question text containing a bare `U3` and a read document whose gloss map defines U3, then the call is denied with the gloss in the reason; given no read document defines the token, then it passes bare.
- AE7. Stale run disarms. Given an aborted doc-review run followed later, past the staleness bound, by an unrelated skill's question, then the call is allowed — the state file was deleted at completion, swept by a same-skill re-run's Phase 1 sweep (KTD2.D3), or gone stale past the 24h mtime bound.
- AE8. Headless evidence. Given a headless doc-review run, then no gate ever fires and the headless envelope carries the gloss-map provenance line and both receipts.
- AE9. Post-write menu stays protected. Given ts-plan past 5.2 plan-write with `references/plan-handoff.md` unread, when the 5.4 menu question fires, then it is denied — the state file is deleted only at run exit (KTD7.D1), so the gate stays armed through menu loops.
- AE10. Off-skill question passes. Given an armed gate and an AskUserQuestion carrying no gate marker and matching no prescribed shape's discriminator, then the call is allowed with a `systemMessage` advisory — the gate never denies a question the skill did not prescribe, scoped to questions matching no prescribed shape (R13, Requirements.D4).
- AE11. Missing-marker bounce does not strike. Given an armed gate and an AskUserQuestion matching a prescribed shape's discriminator but carrying no gate marker, then the call is denied once naming the missing marker and the strike counter does not advance; the re-asked question carrying `metadata: {"gate": "<gate-tag>"}` is enforced fully.
- AE12. Off-skill shape collision is the accepted residual. Given an armed gate and an off-skill, unmarked AskUserQuestion matching a prescribed shape's discriminator, then the first two bounces deny without striking and each later bounce advances the counter toward the in-chat fallback — R13's never-deny guarantee is scoped to questions matching no prescribed shape (Requirements.D4).

---

## High-Level Technical Design

### Hook gate decision flow

```mermaid
flowchart TB
    A[AskUserQuestion tool_use] --> B[Hook fires<br/>frontmatter-declared, skill run active]
    B --> SF{State file for this<br/>gate-tag + session?}
    SF -->|absent| ALLOW1[Allow — unarmed phase]
    SF -->|present but stale<br/>past 24h mtime| ALLOW2[Allow + advisory<br/>abandoned run]
    SF -->|present and fresh| P{Parse sanity:<br/>any recognizable events?}
    P -->|no| ALLOW0[Allow + systemMessage<br/>naming possible format drift]
    P -->|yes| F{Marker in tool_input metadata?<br/>KTD12}
    F -->|present, other gate-tag| ALLOW4[Allow — not this<br/>hook's question; yield]
    F -->|absent, no shape matches| ALLOW5[Allow + advisory<br/>off-skill or improvised]
    F -->|absent, shape matches| DENY6[Deny — missing-gate-marker]
    F -->|present, this gate-tag| E{Read tool_use/tool_result pairs cover<br/>each required file to EOF<br/>at or after armed_at?}
    E -->|no| DENY1[Deny — read prefix,<br/>reason names unread files]
    E -->|yes| G{Bare ID token defined by<br/>the run's gloss-map file?}
    G -->|yes| DENY3[Deny — gloss prefix,<br/>reason carries the gloss]
    G -->|no| S{Matches a configured<br/>shape's discriminator?}
    S -->|yes| FP{Shape's patterns all<br/>present in question text?}
    FP -->|no| DENY4[Deny — format prefix,<br/>reason names missing pattern]
    FP -->|yes| ALLOW3[Allow]
    S -->|no| ALLOW6[Allow + advisory — marked but no<br/>configured shape; reads and gloss enforced]
    DENY1 --> H{Strike counter at three?<br/>TMPDIR, keyed session + run-id}
    DENY3 --> H
    DENY4 --> H
    DENY6 --> BC{Bounce counter:<br/>within first two?}
    BC -->|yes — no strike advance| B2[Model reads, re-asks]
    BC -->|no — bounce 3+ advances| H
    H -->|yes| FALLBACK[Denial names the in-chat<br/>numbered-options fallback]
    H -->|no| B2[Model reads, re-asks]
```

A receipt count that drifts from the on-disk line count surfaces as a `systemMessage` advisory outside the deny path.

#### HTD.D1. Hook gate decision flow rewired marker-first (review round 3)

**Decision:** The decision flowchart evaluates the KTD12 marker immediately after parse sanity — other-tag yield, unmarked-unshaped advisory allow, and the missing-marker bounce all resolve before any stage runs; the read, gloss, and shape stages execute only for questions marked with this gate-tag.

**Why:** The prior wiring ran the read and gloss stages ahead of the marker node, so an armed-window off-skill or improvised question was denied under the read prefix before the marker logic could yield or allow it — the exact false denial R13, KTD12, AE10/AE11, and U4's "gated first" prose all promise never happens; the diagram was the sole deviant text, so the diagram moves to match the prose.

**Source:** review agents coherence, feasibility, test-documentation, adversarial, 2026-12-05 round-3 silent-fix pass (prose-vs-diagram inconsistency)

#### HTD.D2. DENY6 branch routed through the bounce counter (verification round 1)

**Decision:** The flowchart's DENY6 branch routes through a bounce-counter node: bounces within the first two neither advance nor reset strikes (straight to re-ask); bounce three and each further bounce advance the strike counter into H — matching KTD9, KTD12.D1, and U4.D3.

**Why:** The prior drawing looped DENY6 straight back to re-ask with no path into H, so per the diagram a marker-omitting loop never reached the in-chat fallback — a prose-vs-diagram deviance of the same class HTD.D1 fixed.

**Source:** user, 2026-12-05 — verification round 1, finding 1 (fix)

### Run-time data flow

```mermaid
flowchart TB
    S[Skill invoked] --> R[Frontmatter registers gate-questions.py]
    S --> P1[Phase 1: generate run-id]
    P1 --> G[extract-gloss-map.py on document]
    G --> T[Gloss map file<br/>TMPDIR/plan-gloss-run_id.json]
    P1 --> D[Phase 1: research dispatch<br/>conditional — arming does not depend on it]
    D --> AR[Agents return]
    AR --> SW[Phase 3 entry: write state file<br/>ts-gate-tag-session-run_id.json]
    SW --> RD[Read synthesis-and-presentation.md<br/>then walkthrough.md, offset to EOF]
    RD --> RC[Receipt lines<br/>path N lines read]
    RC --> Q[Gated questions<br/>routing, per-finding, menus]
    T --> Q
    Q --> W[Walk-through and fixes]
    W --> CM[Run completes:<br/>delete state file — gate disarmed]
```

---

## Implementation Units

### U1. Spike: validate the frontmatter hook mechanism

**Goal:** Confirm the enforcement layer's runtime assumptions before any hook code is written; the outcome gates whether the hook layer ships here or splits to a follow-up issue.

**Requirements:** R3 (denial until read evidence), R9 (skill-scoped registration) — this unit validates feasibility, not behavior.

**Dependencies:** none.

**Files:** none committed — scratch skill frontmatter and synthetic transcripts under TMPDIR.

**Approach:** Register a minimal frontmatter PreToolUse hook (matcher `AskUserQuestion`) on a scratch skill; answer ten questions with evidence: (1) does the hook register on invocation and deregister on exit or only on `/clear`/`/resume` (verify via `/hooks` or the debug log — the state-file deletion backstop depends on the real timing; record as a deliverable what happens to a leftover state file within the 24h bound when no deregistration fires); (2) does the deny shape `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}` block the call with the reason model-visible; (3) are prior-turn Read tool_use inputs and tool_result metadata, per-event timestamps, and assistant text visible and stable in the transcript at fire time — and is the deny decision itself transcript-visible (strike counting depends on it); record the timestamp field's exact format so `armed_at` (KTD2) can be written in the same format; (4) does `/clear` reset or append the transcript; (5) do prior-turn Read tool_use/tool_result events remain present in the transcript file after a compaction boundary — fire known Reads, trigger compaction, verify the events still exist in the transcript JSONL the hook reads — and is a detectable compaction marker present (timestamp or boundary field) so the gate can distinguish pre- from post-compaction evidence; (6) does `${CLAUDE_PLUGIN_ROOT}` substitute inside frontmatter hook command strings — and, invoking the installed skill from a project directory other than the skill's own (hook handlers run in the session CWD, so a CWD-relative path resolves against that project), does the command resolve to the skill's script under each candidate form: `${CLAUDE_PLUGIN_ROOT}`-prefixed, an absolute install-time path, skill-anchored substitution if the runtime offers one, and CWD-relative (expected to miss); (7) what event schema does the transcript actually carry (record it verbatim — tool_use blocks, tool_result content, message roles, timestamp fields — so later format drift is diffable); (8) do nested skill invocations register both skills' frontmatter hooks simultaneously — and after the inner invocation completes, which hook(s) remain active (both, inner replacing outer, or neither); (9) with a session-level brevity/output-style hook active, does its injected rule override skill-prescribed AskUserQuestion heading and option labels (AE4's premise); (10) does `tool_input.metadata` (e.g. `{"gate": "ts-doc-review"}`) supplied on an AskUserQuestion reach the hook's stdin JSON (KTD12's marker depends on it — if metadata does not reach stdin, the marker leg falls back to shape-only matching and the finding is recorded as a design input). Defaults if a spike question is unanswerable: receipt visibility questions collapse to Read-event evidence (already the design); run-id binding absorbs (4); for (5), if compaction prunes events, the accepted default becomes explicit — read evidence resets at compaction and the first armed question post-compaction forces re-reads (bounded by the strike counter, named in the deny reason); for (10), marker falls back to shape-only matching — a discriminator match receives full read/gloss/format enforcement with no marker requirement and no bounce, denials advance the strike counter normally, and nested-run scoping degrades to shape disjointness (residual risk recorded in Risks & Dependencies); for (6), the fallback command form is whichever skill-anchored mechanism q6 observes to resolve from a foreign CWD — an absolute install-time path or a runtime skill-root substitution; a CWD-relative path is ruled out, and if no skill-anchored form resolves, q6's no-go escalates to the owner alongside the red-light branch (a hook that cannot find its script cannot ship for installed skills — U1.D6); AE4 falls back to the precedence line plus manual smoke.

**Test expectation:** none — investigation unit; the deliverable is recorded findings, not code.

**Verification:** Each spike question answered with observed evidence; findings recorded as a D-entry in this plan and a comment on issue #239; an explicit go/no-go decision for U4 (hook script) and the hook declarations in U5/U6. If no-go: the spike's findings and a recommendation report to the owner, who decides the next step — receipts + gloss script are the same forgeable prose-compliance class the Summary dismisses, the #239 critical failure stays live until a hook ships, and that statement must appear in the no-go comment and in any follow-up issue the owner directs; KTD1/KTD2 are amended per the owner's decision. Execution structure (U1.D4): this unit is Part 1 of three — Part 2 is the hook-dependent scope (all of U4 plus U5/U6's frontmatter declarations, state-file write/delete and sweep, marker mandates including the marker edits inside reference prose, bounce/strike clauses, and the gate fixtures and smokes); Part 3 is the hook-independent scope (U2, U3, receipts, read-mechanics prose, precedence lines, gloss-derivation sites, the standards doc, and the CONCEPTS.md updates). Green on q1/q2/q3 runs Parts 2 and 3; a fatal no-go halts the run — findings D-entry, no-go comment on issue #239, Part 2 marked blocked-on-owner-decision, and the ts-do-work-loop run exits with the no-go report as its terminal output (owner-decision-pending is an exit condition, not an iteration target; Part 2 may not start while the go/no-go is unresolved — the dependency is the decision, not unit order); an unresolved red light runs Part 3 only, with the hook layer split to a follow-up issue. The findings D-entry — and only it — is the sanctioned exception to ts-work's "do not edit the plan body during execution" rule (ts-work SKILL.md): the spike's outcome must be recorded where Part 2 reads it; every other plan edit waits for run completion.

#### U1.D1. Ninth spike question added — brevity-hook override

**Decision:** U1's spike gains a ninth question testing whether an active brevity/output-style hook's injected rule overrides skill-prescribed AskUserQuestion shapes.

**Why:** AE4 (brevity-hook parity) previously had no evidence in any unit — the gate checked reads and glosses, never format; the spike question gives R6 empirical grounding before the format-presence check's design freezes.

**Source:** user, 2026-12-04 approved review agent test-documentation-reviewer's proposal

#### U1.D2. Spike questions sharpened; no-go disposition rewritten to owner decision

**Decision:** q1 gains a deliverable (leftover state file within the 24h bound when no deregistration fires — the case the KTD2.D3 sweep covers); q3 records the timestamp field's exact format so `armed_at` can be written in the same format; q5 pins Read-event survival across compaction, not just a detectable marker, with the evidence-reset default stated if events are pruned; new q10 verifies `tool_input.metadata` reaches hook stdin, with a shape-only fallback default recorded if it does not — full enforcement on discriminator match, no bounce, strike counter live (amended round 3, U1.D3); the no-go branch reports findings and a recommendation to the owner, who decides the next step, with the #239-stays-live statement required in the no-go comment and any follow-up issue.

**Why:** Each sharpened question replaces an assumption the design silently depends on (deregistration timing, timestamp comparability, evidence durability across compaction, marker visibility) with an observation made before the design freezes. The no-go rewrite applies the plan's own forgeable-receipts standard to its fallback branch and keeps the disposition in the owner's hands rather than pre-committing a deferral.

**Source:** user (no-go disposition, 2026-12-05), review agent adversarial and feasibility, 2026-12-05

#### U1.D3. q10 no-go default rewritten to shape-only enforcement (walk-through round 3)

**Decision:** q10's no-go disposition defaults to shape-only enforcement — a discriminator match receives full read/gloss/format enforcement with no marker requirement and no bounce, and denials advance the strike counter normally — with the nested-run scoping degradation recorded as a residual risk in Risks & Dependencies; the round-2 deny-unmarked default is deleted.

**Why:** Deny-unmarked livelocks on a metadata-absent runtime: every prescribed question denies three times and drops to in-chat options on every run — enforcement a compliant run can never pass is a livelock, not a gate. U1.D2 is amended to point here.

**Source:** user, 2026-12-05 walk-through — approved review agents feasibility, product-lens, and adversarial's proposal

#### U1.D4. Three-part execution structure, red-light halt, per-question consequence map, and the plan-edit exception (owner direction, 2026-12-05)

**Decision:** The plan executes in three parts, within this single PR: the planning phase ships the plan document, then one or two implementation phases follow in the same PR — Part 1 first, and a green light proceeds directly into Parts 2 and 3; the `status` frontmatter field tracks the phase. Part 1 is U1. Part 2 is the hook-dependent scope: all of U4, plus U5/U6's frontmatter declarations, state-file write/delete and sweep, marker mandates (including the marker edits inside walkthrough.md, bulk-preview.md, open-questions-defer.md, SKILL.md, plan-handoff.md, and ts-plan's synthesis-summary.md (soft-cut) and deepening-workflow.md (5.3.6b) — filed under Part 2 despite living in reference prose, because they exist only for the hook), bounce/strike clauses, and the gate fixtures and smokes. Part 3 is the hook-independent scope: U2, U3, receipts, read-mechanics prose, precedence lines, gloss-derivation sites, the standards doc, and the CONCEPTS.md updates. Green on q1/q2/q3 runs Parts 2 and 3; a fatal no-go halts per U1's Verification; an unresolved red light runs Part 3 only, with the hook layer split to a follow-up issue. Question taxonomy: q1/q2/q3 are the fatal greens; q5/q6/q8/q9/q10 are conditional defaults (map below); q4 is demoted to an observation folded into q1's deregistration/staleness deliverable — no independent design consequence, since any `/clear` ends the run and the next run's run-id plus the Phase 1 sweep (KTD2.D3) absorb the residue twice over; q7 is reclassified as an unconditional deliverable — it has no failure branch, but Part 2 cannot start without its schema recording (U4's parser and parse-sanity check are written against it, and Risks' format-drift mitigation diffs later transcripts against it). The findings D-entry records which conditional defaults activated, and Part 2's implementer reads it as the build variant. That D-entry — and only it — is the sanctioned exception to ts-work's "do not edit the plan body during execution" rule; every other plan edit waits for run completion.

| Question | No-go outcome | Part 2 change |
|---|---|---|
| q5 — compaction prunes Read events | post-compaction re-reads | Read-evidence window lower bound becomes `max(armed_at, last compaction boundary)` — each required file needs Read evidence at or after that bound, so partial event survival (one required file's read pruned, a sibling's surviving pre-boundary) still denies until both are re-read (strike-bounded, named in the deny reason); U4 gains a compaction-boundary fixture including partial event survival (U4.D6); if compaction prunes events but exposes no detectable boundary, the `max()` bound is uncomputable — the gate falls back to `armed_at` semantics and the surviving pre-compaction read's acceptance is the recorded residual (KTD9 fail-open class, U4.D6) |
| q6 — `${CLAUDE_PLUGIN_ROOT}` unsubstituted | skill-anchored command path (U1.D6) | U5/U6 frontmatter `command:` changes form — an absolute install-time path or a runtime skill-root substitution, never CWD-relative (q6 runs the installed skill from a foreign project directory and records which forms resolve); `verify-script-refs.sh` expectations change with it; if no skill-anchored form resolves, the no-go escalates to the owner with the red-light branch |
| q8 — no nested co-registration | degraded nesting, stated directionally (U1.D7) | U4 unchanged; nested marked questions carry the inner gate-tag, so with only the outer hook active they yield per KTD12 and are ungated — enforcement degrades to none for them, not "outer-gate-only"; q8 also records which hook remains active after the inner run (both → defense-in-depth stands; outer only → inner marked questions ungated; inner replaces outer or neither → the outer run's later marked questions also unprotected); System-Wide Impact and the Risks residual entry carry the recorded outcome |
| q9 — brevity hook overrides shapes | precedence line carries R6 | Format check still enforces, but compliant composition hardens (more strikes); R6/AE4 reworded to precedence-line reliance; smokes re-scoped |
| q10 — metadata absent from stdin | marker mechanism deleted | Per U1.D3/KTD12: no markers, no bounce, no bounce counter, no marker greps; shape-only enforcement with strikes live; nested scoping degrades to shape disjointness |

**Why:** ts-do-work-loop's exit condition is a fully satisfied plan, so an unsatisfiable Part 2 would iterate forever or push the implementer to improvise the hook layer anyway — an explicit halt with owner-decision-pending as a terminal state is the missing circuit breaker. q4 and q7 were misclassified as conditional defaults: one has no consequence to condition on, the other no branch to fail; the corrected taxonomy keeps the build-variant D-entry honest. The marker edits exist only for the hook, so a q10 no-go must delete them wherever they live.

**Source:** user, 2026-12-05 (post-review direction — three-part structure, red-light halt, plan-edit exception; q4 and q7 reclassification)

#### U1.D5. Single-PR phase structure stated; status field added; Part 2 marker list completed (verification round 1)

**Decision:** The three parts execute within this single PR — the planning phase ships the plan document, then one or two implementation phases follow in the same PR (Part 1 first; a green light proceeds directly into Parts 2 and 3); the `status` frontmatter field tracks the phase (currently `planning`). U1.D4's Part 2 marker-edit list gains ts-plan's synthesis-summary.md (soft-cut) and deepening-workflow.md (5.3.6b) (U6.D7).

**Why:** The follow-up-PR reading was an ambiguity, not the design — the owner's structure is one PR with phased implementation, and the status field removes the phase ambiguity for every future reader; the two reference files carry two of ts-plan's five gated questions.

**Source:** user, 2026-12-05 — verification round 1, findings 2 and 10 (fix + clarification: single PR, status field kept)

#### U1.D6. q6 runs from a foreign project directory; fallback path mechanism named (CodeRabbit review round 5)

**Decision:** q6 invokes the installed skill from a project directory other than the skill's own and records whether the hook command resolves to the skill's script per candidate form; the fallback mechanism is named — an absolute install-time path or a runtime skill-root substitution, never a CWD-relative path (hook handlers run in the session CWD) — and a finding that no skill-anchored form resolves escalates to the owner alongside the red-light branch. (Amended by verification round 3: the spike's candidate-form list includes the absolute install-time path, so the fallback's named forms are all observable.)

**Why:** "Skill-relative command path" named no resolution base: a relative hook command resolves against the session's working directory, so an installed skill invoked from another project would miss its own script — the fallback as written was unverifiable and unshippable.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 finding (fix)

#### U1.D7. q8 records the surviving hook; nested degradation stated directionally (CodeRabbit review round 5)

**Decision:** q8 records which hook(s) remain active after the inner invocation completes (both, inner replacing outer, or neither); the q8 no-go row drops the "outer-gate-only" label — with only the outer hook active, nested marked questions carry the inner gate-tag and yield per KTD12, so they are ungated (enforcement: none for them, not outer-gate-only); inner-replaces-outer or neither leaves the outer run's later marked questions unprotected as well; System-Wide Impact and the Risks residual entry carry the recorded outcome.

**Why:** The old row claimed a protection level the KTD12 yield rule makes impossible — an honest residual the owner can accept beats a mislabeled fallback; and the row assumed the outer hook survives the inner run, which nothing verified.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 findings (fix)

### U2. Per-run run-id at Phase 1 (ts-doc-review)

**Goal:** Generate the run-id once per review run at Phase 1, fixing receipt binding and the latent cross-document decision-log contamination.

**Requirements:** R1 (post-dispatch reads to EOF), R2 (receipts with verified counts).

**Dependencies:** none.

**Files:** `skills/ts-doc-review/SKILL.md`, `skills/ts-doc-review/references/walkthrough.md`.

**Approach:** Move run-id generation (currently `${CLAUDE_PLUGIN_ROOT}/scripts/run-id.sh` invoked at the walk-through Entry) into Phase 1 next to gloss-map derivation, generated resume-aware (KTD10.D1): before minting a fresh run-id, look for an interrupted run's decision log — same session, same document, walk-through unresolved — and adopt that run's run-id so the resume check restores its pending decisions; mint a fresh id only for a new document or after a completed run. The lookup is possible because each decision log persists its identity: every log records `{session_id, document}` in its entries (walkthrough.md's Entry wording names both fields — U2.D4), so Phase 1 globs the session's decision logs, filters by document, and only then applies the unresolved-walk-through and adoption rules. Each entry also records the finding's anchor — the finding's file path plus its verbatim summary line; on resume, a pending decision is restored only when the new run's findings contain an entry matching both fields, so a changed or vanished finding does not inherit an approved action — unmatched pending decisions are dropped and their questions re-asked in the new walk-through (U2.D5). Reword walkthrough.md's Entry resume-check wording to match — keyed to the same session + document decision log, replacing "if the orchestrator has not already generated one this session" — and keep the guard that a decision log is only resumed when its run-id matches the current run's. At Phase 1, before the run proceeds, sweep leftover `ts-gate-ts-doc-review-<session_id>-*.json` files (delete them — aborted-run residue per KTD2.D3); the sweep touches gate state files only — decision logs are never swept (KTD10.D1).

**Patterns to follow:** walkthrough.md's existing Entry/State/run-id prose (paths, `${TMPDIR:-/tmp}` decision-log naming).

**Test expectation:** none — instruction-prose change.

**Verification:** Grep confirms no "this session" run-id wording remains; the decision-log resume rule names the run-id match condition; the Phase 1 sweep instruction is present; a manual two-run smoke in one session confirms each run generates a fresh run-id and the second run starts an empty decision log rather than resuming run 1's (KTD10 held behaviorally, not just wording); the two-run smoke also aborts run 1 after the state file is written and confirms the re-run's Phase 1 sweep deletes the leftover before its first question fires (KTD2.D3 held behaviorally); a resume-adoption case — abort run 1 mid-walk-through with pending decisions in its log, re-invoke on the same document in the same session, and confirm the run adopts run 1's run-id and restores its pending decisions rather than starting an empty log (KTD10.D1 held behaviorally) — and the same smoke confirms the sweep left the decision log in place; the resume-adoption case also asserts a changed finding does not inherit its recorded decision (anchor mismatch → the question is re-asked — U2.D5). On the red-light branch (U1.D4 — Part 3 only, no hook layer), the state-file-dependent smokes defer with Part 2, since no state file is written to abort after; the Part 3-only verification set is the grep/wording checks plus the fresh-run-id and resume-adoption smokes, whose decision-log mechanics need no gate (U2.D3).

#### U2.D1. Phase 1 stale-arm sweep added

**Decision:** U2's Phase 1 gains the KTD2.D3 sweep — delete leftover `ts-gate-ts-doc-review-<session_id>-*.json` files before the run proceeds; verification asserts the instruction's presence.

**Why:** An aborted run's fresh leftover state file arms the next same-skill run's gate for up to 24h — its pre-arming questions deny against obligations it never incurred (AE3's premise breaks inside the bound). The Phase 1 boundary every run already passes makes the sweep free.

**Source:** review agent coherence, 2026-12-05

#### U2.D2. Resume-aware run-id adoption and sweep separation (CodeRabbit review round 4)

**Decision:** U2's Phase 1 generation is resume-aware per KTD10.D1 (adopt an interrupted same-session same-document run's id; fresh id otherwise), walkthrough.md's Entry resume-check wording is rekeyed to that rule (walkthrough.md is already in U2's Files), and the sweep clause names gate state files only — decision logs are never swept. Verification gains the resume-adoption behavioral case.

**Why:** U2's "guard the resume logic so a decision log is only resumed when its run-id matches the current run's" made the per-run refactor correct for second documents but silently broke same-document reinvocation — no run-id would ever match, so an interrupted walk-through could never resume its pending decisions.

**Source:** user, 2026-12-05 — approved CodeRabbit finding 4 (fix)

#### U2.D3. Red-light verification branch for U2 (CodeRabbit review round 5)

**Decision:** U2's verification gains a red-light branch: when Part 2 is deferred (U1.D4 unresolved red light), the state-file-dependent smokes defer with it, and the Part 3-only set is the grep/wording checks plus the fresh-run-id and resume-adoption smokes.

**Why:** U2 is Part 3 scope, but its verification required aborting a run after the state-file write — a Part 2 artifact; on the red-light branch that smoke is unsatisfiable as written.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 finding (fix)

#### U2.D4. Decision logs persist their identity (CodeRabbit review round 5)

**Decision:** Every decision log persists `{session_id, document}` in its entries; walkthrough.md's Entry wording names both fields, and U2's Phase 1 lookup globs the session's logs, filters by document, then applies the unresolved-walk-through and adoption rules.

**Why:** The resume lookup was keyed on session + document, but logs named only run-ids — with multiple interrupted logs the match could not be computed.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 finding (fix)

#### U2.D5. Decision entries carry finding anchors; apply on match only (CodeRabbit review round 5)

**Decision:** Each decision-log entry records the finding's anchor — file path plus verbatim summary line; a pending decision is restored on resume only when the new run's findings contain an entry matching both fields; unmatched pending decisions are dropped and their questions re-asked in the new walk-through.

**Why:** The log stored finding IDs and actions, not findings — a re-dispatched review that omits or rewords a finding would inherit an approved action it no longer matches; the anchor check verifies identity before applying, the lightweight alternative to persisting full findings.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 finding (fix)

### U3. Shared gloss-map extraction script

**Goal:** One script extracts every ID-to-gloss pair from a plan or requirements document into a run-keyed JSON file both skills read.

**Requirements:** R7 (shared script, file output), R5 (gloss evidence source).

**Dependencies:** none.

**Files:** `scripts/extract-gloss-map.py` (new), `tests/scripts/test_extract_gloss_map.py` (new), `scripts/INDEX.md` (regenerated via `scripts/index-scripts.py`).

**Approach:** Extend the rewritten `scripts/extract-ktds.py`'s contract — argv document path, JSON on stdout, `--help` answered before argument validation, file errors as JSON with exit 1, executable bit — with two deliberate additions the precedent lacks: `--output PATH` (extract-ktds.py has none) and a JSON missing-argument error (the precedent prints plain-text usage to stderr on missing argv). Extraction covers heading IDs (`### U1. Name`, `#### U3.D1. Title`, and the KTD H3 form `### KTD2. Title` — the shapes the rewritten extractor recognizes via its shared grammar module `scripts/lib/ktd_contract.py`) and bullet-prefix IDs (`R#`, `U#`, `F#`, `AE#`, `A#`). Retired bold, list-form, and hyphenated KTD shapes are no longer recognized — the rewritten extractor reports them as unrecognized-content warnings, and the gloss map must not treat them as ID sources. First occurrence wins; duplicates land in a `duplicates` array; unparseable near-miss headings land in a `warnings` array; `count` reports extracted entries. Composite tokens are not split — consumer-side resolution via parent, stated in the docstring. Output shape: `{doc, ids: [{id, gloss, source}], duplicates, warnings, count}`; both skills write to the shared naming convention `plan-gloss-<run_id>.json` under `${TMPDIR:-/tmp}`. Bound by KTD5.D4 (heading-contract alignment — this unit targets the rewritten heading-contract extractor; cross-plan amendment from the 2026-12-07 KTD contract plan, R15).

**Patterns to follow:** `scripts/extract-ktds.py` (contract, KTD shapes, error paths); `tests/scripts/test_extract_ktds.py` (importlib bootstrap, string-built markdown fixtures).

**Test scenarios:**

- Happy path, plan document: headings `### U1. Retry loop`, `### KTD2. Token format`, `#### U3.D1. Alphanumeric only` → all three extracted with their title glosses.
- Requirements document: bullet prefixes `- R1. ...`, `- F2. ...`, `- AE3. ...`, `- A1. ...`, `- U1. ...` → all extracted (guards the heading-only silent-empty failure; `U#` covers requirements docs that carry implementation-unit bullets — KTD5.D3).
- Zero-ID document → exit 0, `count: 0`, empty arrays — a valid result, not an error.
- Duplicate ID (`U1` defined twice) → first occurrence wins, second recorded in `duplicates`.
- Retired bold-form KTD (`**KTD2 [literal]. Token format.**`) → not extracted, not an ID source — the shape produces a `legacy-shaped` warning in the rewritten extractor.
- Hyphenated `KTD-3` in both bold-heading and list forms → not extracted, no `KTD3` normalization — both shapes produce `legacy-shaped` warnings, neither is an ID source.
- Malformed heading (`###U4` with no space) → not parsed as an ID, recorded in `warnings`.
- Old-format KTD list item (`- KTD1. **Decision.** rationale`) → not extracted, not an ID source — unrecognized-content warning.
- Composite token `U2 step 4` in body prose → no separate map entry (consumer-side rule).
- Missing document argument, unreadable file → exit 1 with JSON error.
- `--output` to an unwritable path → exit 1 with visible error; no silent stdout-only degradation.
- `--output` happy path → file written with the same JSON as stdout.

**Verification:** `python -m pytest tests/scripts/test_extract_gloss_map.py` passes; `scripts/verify-scripts.sh --all` and `scripts/index-scripts.py` regeneration pass; `scripts/INDEX.md` entry present.

### U4. Question-gate hook script

**Goal:** One config-driven hook script implements the read gate, the positive-evidence gloss check, and the format-presence check for both skills.

**Requirements:** R3 (denial until read evidence), R5 (positive-evidence gloss denial), R6 (format-presence enforcement), R8 (one logic, config only), R9 (registration scoped — mechanism owned here, declaration in U5/U6).

**Dependencies:** U1 (spike go decision), U3 (gloss check consumes the extraction script's output file).

**Files:** `scripts/gate-questions.py` (new), `tests/scripts/test_gate_questions.py` (new), `scripts/INDEX.md` (regenerated).

**Approach:** Reads the PreToolUse stdin JSON (`session_id`, `transcript_path`, `tool_name`, `tool_input`); config arrives as arguments — `--required <path>` (repeatable), `--gate-tag <name>` (state-file namespace, per skill), `--read-prefix`, `--gloss-prefix`, `--format-prefix`, `--shape <name>=<discriminator-regex>;<pattern>[;<pattern>...]` (repeatable — named question-shape sets supplied by frontmatter config so label wording never enters hook code, R11: a question matches a shape when the discriminator matches, then every pattern in that shape's list must be present in the assembled question text), `--staleness <seconds>` (default 86400). Run state lives on disk per KTD2: the skill writes `${TMPDIR:-/tmp}/ts-gate-<gate-tag>-<session_id>-<run_id>.json` carrying `{run_id, armed_at, gloss_file, required}` at the arming boundary, `armed_at` in the transcript's own timestamp format (U1 q3 pins it); the hook globs `ts-gate-<gate-tag>-<session_id>-*.json`, takes the freshest match, and treats absent = unarmed (allow), stale by mtime beyond `--staleness` = abandoned (allow + advisory), present-and-fresh = armed. Armed predicate per the HTD flowchart, gated first by the KTD12 marker read from `tool_input.metadata`: a marker naming a different gate-tag → the hook yields entirely (allow); a marker naming this gate-tag → full enforcement, with the format stage requiring a shape match (marked question matching no discriminator → reads and gloss enforce, then allow with a `systemMessage` advisory naming the unconfigured shape — a configuration gap degrades to visibility, not denial); no marker but a discriminator matches → deny once as missing-gate-marker without advancing the strike counter (a per-run bounce counter bounds the loop: the first two bounces neither advance nor reset strikes, each further bounce advances them — KTD9/KTD12); no marker and no discriminator matches → allow with a `systemMessage` advisory (off-skill or improvised). Then per stage: for each required file, Read tool_use/tool_result pairs at or after `armed_at` covering the file to EOF, else deny under the read prefix; gloss check — extract ID tokens from `tool_input` question text and option labels, deny a bare token under the gloss prefix only when the state file's gloss-map file defines it (the hook never invokes `extract-gloss-map.py` — the skill owns writing the file; an absent file means no defined tokens), with the gloss in the reason; format check — every pattern of the matched shape must be present, else deny under the format prefix naming the shape and the missing pattern. Path matching resolves each required file against the active skill root — the hook derives `<root>/skills/<skill>/references/<file>` from its own install location — so a repo checkout sharing the two-segment suffix cannot satisfy a gate whose active root is the plugin cache; the suffix match is the fallback when root resolution fails, and cross-skill collisions stay excluded either way (KTD2.D4). Evaluation contract: the discriminator is a Python `re.search` regex evaluated against the assembled text of each entry in `tool_input.questions` — question text, then each option's label and description, newline-joined — while format-presence patterns are literal substrings bound to their prescribed field: the per-finding heading and labeled lines are required in the question text itself, and an option description cannot satisfy them (KTD5.D3, U4.D4); the gloss check keeps the assembled text; a multi-question call is judged per question with the strictest result returned; ID-token extraction for the gloss stage matches word-boundary tokens over the R/U/KTD/F/AE/A families, and dotted composites (e.g. `U3.D2`) do not count as their parent token. U5/U6 declare the hook in exec form (`command: python3`, `args: [...]`) so regex metacharacters and semicolons in `--shape` values reach argv without shell quoting. An `armed_at` whose format does not parse as the transcript's timestamp format is an internal error → fail open per KTD9 with a `systemMessage`. Strike state lives in a TMPDIR counter keyed by session and run-id — incremented on deny, reset on allow, never advanced by the first two missing-gate-marker bounces (a sibling bounce counter enforces the bound) — and the third consecutive denial's reason instructs the in-chat numbered-options fallback. A receipt count drifting from the on-disk line count surfaces as a `systemMessage` advisory, not a denial. Internal errors (missing/unreadable transcript, state file present but unreadable, malformed JSONL lines) fail open with a `systemMessage` naming the skipped check; well-formed lines that are not recognizable events are skipped silently; zero recognizable events in the whole transcript fails open with a format-drift message. Stdlib only; `--help` before argument validation; exec bit.

**Technical design (directional):** deny output is the documented nested shape — `hookSpecificOutput.permissionDecision: "deny"` with `permissionDecisionReason` (model-visible) plus a sibling `systemMessage` when the human should see it; exact field casing is pinned by the U1 spike, and the fixture tests assert the full literal shape.

**Patterns to follow:** `scripts/extract-ktds.py` (contract, JSON error paths); repo gate scripts' `--help`-first convention (`scripts/run-id.sh`); the disk-state-first posture from `docs/solutions/workflow-issues/notification-resilience-via-disk-state.md` (state file and strike counter as disk state, not memory or transcript forensics).

**Test scenarios:**

- `tool_name` is not AskUserQuestion → allow (defensive; matcher normally filters).
- No state file matching gate-tag + session → allow (unarmed phase, AE3).
- State file stale past `--staleness` → allow + advisory (abandoned run, AE7).
- State file present and fresh, a required file never Read after `armed_at` → deny under the read prefix naming the file (AE1).
- Required file Read only before `armed_at` → deny (the timestamp is load-bearing).
- Read events cover part of a required file but not EOF → deny (partial read is insufficient).
- Read events reach EOF at or after `armed_at` (final read's range covers the remaining lines, or an offset-past-end result returns the count) → read stage passes (AE2).
- q5 no-go active (compaction boundary at or after `armed_at`): one required file's Read pruned by compaction, the sibling's surviving read post-`armed_at` but pre-boundary → deny until both files carry post-boundary reads — partial event survival does not half-pass (U4.D6).
- Read recorded with an absolute plugin-cache path → resolves against the active root (KTD2.D4); with root resolution unavailable, suffix canonicalization still matches the required file.
- Read recorded for `skills/ts-brainstorm/references/synthesis-summary.md` while the ts-plan gate requires `skills/ts-plan/references/synthesis-summary.md` → does NOT count (cross-skill collision fixture).
- Two roots carrying the same two-segment suffix — a repo checkout and the installed plugin cache — while the active root is one of them → only a Read against the active root's copy counts; the other root's suffix match does not satisfy (KTD2.D4).
- Fresh leftover state file from an aborted prior run (same gate-tag + session, different run-id) present and unswept → the hook treats the run as armed and a marked question is denied under the read prefix; the allow belongs to the skill-side Phase 1 sweep, asserted behaviorally in U2/U6 verification (AE7's within-bound case).
- `armed_at` written in a format that does not parse as the transcript's timestamp format → fail-open allow with `systemMessage` (no silent timezone skew).
- Receipt line whose count drifts from the on-disk file's actual line count → read stage still passes on Read events, a `systemMessage` advisory is emitted, and no denial fires (KTD3's advisory-not-denial branch).
- Bare `U3` in question text, the state file's gloss file defines it → deny under the gloss prefix with the gloss in the reason (AE6).
- Bare `U3`, gloss file absent or token undefined → allow (never-invent rule holds).
- Glossed `U3 (retry loop)` in question text → allow.
- Option label carries a bare defined ID → deny (options are scanned, not just question text).
- Marked question (`metadata.gate` equals this gate-tag) matching a shape's discriminator with a pattern of that shape missing → deny under the format prefix naming the shape and the missing pattern (R6/AE4).
- Marked per-finding question whose labeled lines sit in an option description rather than the question text → deny under the format prefix (patterns are bound to the question text — KTD5.D3, U4.D4).
- Marked question matching every pattern of its shape → format stage passes.
- Marked question matching no shape's discriminator, required reads complete and gloss clean → allow with `systemMessage` advisory naming the unconfigured shape (a config gap degrades to visibility, not denial).
- Unmarked question matching a shape's discriminator → denied once as missing-gate-marker; strike counter NOT advanced (AE11).
- Second consecutive unmarked shaped question → denied again as missing-gate-marker, strike counter still zero; a third and each further bounce advance the strike counter (bounce bound); bounces alone can now reach the in-chat fallback; a bounce between two striking denials leaves the count at two (neither advances nor resets); AE11's full sequence — bounce, then the same question carrying the marker, enforced fully.
- Unmarked question matching no discriminator → allow with advisory `systemMessage` (AE10).
- Question carrying `metadata.gate` naming the other gate-tag (nested cross-skill run) → this hook yields entirely — allow, no stages run.
- Strike counter: two denials then an allow resets the count; the third consecutive denial's reason names the in-chat fallback.
- Malformed JSONL line mid-transcript → skipped without crashing.
- Zero recognizable events in the transcript → fail-open allow plus format-drift `systemMessage`.
- `transcript_path` missing or unreadable → fail-open allow with `systemMessage`.
- State file present but unreadable → fail-open allow with a distinct `systemMessage` (different from the absent case, which allows silently).
- Deny JSON literal shape (nested `hookSpecificOutput`, `permissionDecisionReason` present) asserted in every denial fixture.

**Verification:** pytest suite passes against synthetic transcript and state-file fixtures; `scripts/verify-scripts.sh --all` passes; a manual smoke test in a scratch session denies then allows a question per AE1/AE2.

#### U4.D1. Format-presence check enters scope; sentinel machinery removed

**Decision:** U4 implements a config-driven format-presence check (`--format-pattern`, `--format-prefix` — both superseded by U4.D2's `--shape` sets), and the dispatch-sentinel, completion-sentinel, and recency-window arguments are replaced by the state-file glob and `--staleness`.

**Why:** The user overturned the recorded deferral of hook-level label-exactness — R6 claimed parity with no enforcing mechanism, and per-skill patterns in frontmatter config keep R11 intact (the hook reads patterns, never hardcoded wording). The sentinel removal rides the KTD2.D1 disk-state refactor.

**Source:** user, 2026-12-04 review walk-through — overturned the Deferred entry per product-lens's proposal; sentinel removal per the KTD2.D1 refactor

#### U4.D2. Shape sets, marker gating, and boundary fixtures (walk-through round 2)

**Decision:** The flat `--format-pattern` list is replaced by `--shape <name>=<discriminator>;<patterns...>` sets (a question passes when its discriminator matches and all that shape's patterns are present); the format stage is gated by the KTD12 marker read from `tool_input.metadata` — other-tag marker yields entirely, this-tag marker enforces against a required shape match, unmarked-plus-shaped bounces once without a strike, unmarked-plus-unshaped allows with an advisory; `armed_at` format mismatch fails open; fixtures added for the cross-skill suffix collision, the aborted-run leftover file, and each marker branch.

**Why:** A flat pattern list denies the skills' own disjoint compliant shapes (routing vs. per-finding vs. menu) and every off-skill mid-run question; the marker restores per-question provenance as far as the hook API allows while keeping off-skill questions undenied (the owner's scoping constraint). The fixtures pin the boundary behaviors the HTD flowchart now draws (DENY4/6, ALLOW4/5, and the round-3 ALLOW6 advisory branch) so the mechanics cannot drift from the design.

**Source:** user, 2026-12-05 walk-through — approved review agents adversarial, feasibility, and product-lens's marker proposal (marker design chosen)

#### U4.D3. Leftover fixture asserts the deny; bounce counter bounded at two (walk-through round 3)

**Decision:** The aborted-run leftover fixture asserts the deny — a leftover state file leaves the hook armed, so a marked question denies under the read prefix; the allow belongs to the skill-side Phase 1 sweep (KTD2.D3), asserted behaviorally in U2/U6 verification. A sibling bounce counter bounds missing-marker bounces: the first two neither advance nor reset strikes, each later bounce advances them, with fixtures for second-bounce (strikes still zero), third-bounce advance, bounce-between-denials interleaving, and AE11's full sequence.

**Why:** The old fixture asserted an allow the hook cannot produce — the hook cannot know a fresh leftover file is residue; and unbounded bounces never reach the KTD9 fallback when a run omits markers entirely.

**Source:** user, 2026-12-05 walk-through — approved review agents feasibility, test-documentation, and product-lens's proposals

#### U4.D4. Active-root path resolution and field-bound format patterns (CodeRabbit review round 4)

**Decision:** U4's path matching resolves against the active skill root (hook-install-derived), suffix as fallback (KTD2.D4), with a two-roots-same-suffix fixture; format-presence patterns evaluate only against the question text while the discriminator and gloss check keep the assembled text (KTD5.D3), with a labeled-lines-in-option-description fixture denying under the format prefix.

**Why:** The two-root fixture pins KTD2.D4's resolution rule — suffix equality must not satisfy the gate across roots; the field binding keeps the format check a check on the question the user reads rather than on text hidden in an option description.

**Source:** user, 2026-12-05 — approved CodeRabbit findings 2 and 6 (fix)

#### U4.D5. U4.D1 format-pattern arguments marked superseded (verification round 1)

**Decision:** U4.D1's `--format-pattern`/`--format-prefix` names carry an inline supersession pointer to U4.D2's `--shape` sets (with the R8 site, Requirements.D5).

**Why:** The ratified replacement existed but the superseded sites carried no pointer — the only supersession in the plan without one; an implementer configuring from either site alone could build the flat list U4.D2 rejected.

**Source:** user, 2026-12-05 — verification round 1, finding 5 (fix)

#### U4.D6. Compaction evidence boundary and partial-survival fixture (CodeRabbit review round 5)

**Decision:** On the q5 no-go branch, the read-evidence window's lower bound becomes `max(armed_at, last compaction boundary)` — each required file needs Read evidence at or after that bound; a fixture denies the partial-survival case (one required file's read pruned by compaction, the sibling's surviving read pre-boundary notwithstanding). Boundary detectability: if q5 finds events pruned with no detectable boundary field, the `max()` bound is uncomputable and the gate falls back to `armed_at` semantics — the surviving pre-compaction read's acceptance is the recorded residual (KTD9 fail-open class). (Amended by verification round 3: the boundary-detectability clause records the no-detectable-boundary sub-case's fallback and residual.)

**Why:** With the bound unchanged at `armed_at`, a compaction that prunes one required Read but leaves the sibling's lets the surviving pre-compaction read stand — re-reading only the pruned file would pass a branch that requires both re-read; the q5 row's "re-reads" was plural but the mechanism enforced it per-file only.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 finding (fix)

### U5. ts-doc-review integration

**Goal:** Wire the gate, receipts, gloss script, and precedence line into ts-doc-review, replacing — not annotating — the prose read instructions.

**Requirements:** R1 (post-dispatch reads to EOF), R2 (receipts with verified counts), R4 (formats guaranteed by guaranteed reads), R6 (brevity parity).

**Dependencies:** U2 (per-run run-id), U3 (gloss script), U4 (gate script).

**Files:** `skills/ts-doc-review/SKILL.md`, `skills/ts-doc-review/references/walkthrough.md`, `skills/ts-doc-review/references/synthesis-and-presentation.md`, `skills/ts-doc-review/references/bulk-preview.md`, `skills/ts-doc-review/references/open-questions-defer.md`, `docs/standards/skill-reference-loading.md` (new), `docs/solutions/architecture-patterns/doc-review-gloss-rule-dentry-emission.md`, `docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md`, `CONCEPTS.md`.

**Approach:** Add the frontmatter hook declaration (config: gate-tag `ts-doc-review`; required = `references/synthesis-and-presentation.md`, `references/walkthrough.md`; read/gloss/format prefixes `ts-doc-review read gate:` / `ts-doc-review gloss check:` / `ts-doc-review format check:`; shape sets for all eight prescribed question sites — routing, per-finding walk-through, cascade, no-fix sub-question, Phase 5 terminal, the Phase-4 write-access gate in walkthrough.md, open-questions-defer.md's append-failure Retry / Record only / Convert to Skip question (the failure-path site tracked as issue #223's companion-audit gap), and bulk-preview.md's Proceed/Cancel; default staleness). Every prescribed question site in walkthrough.md, open-questions-defer.md, and bulk-preview.md carries the R13 gate marker (`metadata: {"gate": "ts-doc-review"}`) in its AskUserQuestion shape. Rewrite the SKILL.md:261 block with three clauses: mandatory Phase 3-entry reads with receipts for the two required files (the KTD2.D2 both-mode definition — immediately after the last dispatched reviewer returns, or immediately after inline review work completes); `bulk-preview.md` stays load-on-selection (its Proceed/Cancel question legitimately fires on the two primary receipts alone); `review-output-template.md` stays prose-on-demand. Replace the "Do not load these files before agent dispatch completes" prohibition with the read-gate statement. At Phase 3 entry — the moment reviewer findings are complete: immediately after the last dispatched reviewer returns (dispatch mode) or immediately after inline review work completes (no-dispatch/fallback mode), in both modes before the reads — the run writes the state file `${TMPDIR:-/tmp}/ts-gate-ts-doc-review-<session_id>-<run_id>.json` (content per KTD2); the run's terminal step deletes it. Both writes are specified once in SKILL.md and echoed in walkthrough.md's Entry. Add the read-mechanics block (Read tool only, offset-to-EOF, offset-past-end line count). Rewrite the Phase 1 gloss-map derivation to invoke `${CLAUDE_PLUGIN_ROOT}/scripts/extract-gloss-map.py <document> --output "${TMPDIR:-/tmp}/plan-gloss-<run_id>.json"` — the reviewed document as the first positional argument; the invocation without it returns U3's JSON missing-argument error — and Read the file, with a guarded visible fallback to in-context derivation if the script errors; the fallback writes the same `plan-gloss-<run_id>.json` file (the hook reads only the file); re-run the derivation into the same file after the Phase 4 edit pass and before envelope assembly so mid-run-emitted D-entry IDs resolve. Add the three-strike in-chat fallback clause beside the existing blocking-tool fallback. Add the precedence line. Add the runtime compliance rule: if the gate denies a question, act on the denial reason and re-ask — a read denial: complete the named required reads (with receipts); a format denial: add the named missing pattern to the question text itself (labeled lines in an option description do not satisfy the check — KTD5.D3); a gloss denial: gloss the named token in the question or option text; never route around a denial, with one sanctioned exit — after three consecutive denials the KTD9 in-chat numbered-options fallback fires, the bound's designed termination rather than a route-around. Add the envelope provenance line (`Gloss map: <path> (<K> IDs) derived from <doc>`) plus receipts to the headless envelope in synthesis-and-presentation.md. Then grep every restatement of the read obligations across SKILL.md and references/ and rewrite each — a stacked new gate beside live old prose is the replace-not-stack failure. Documentation pass: write `docs/standards/skill-reference-loading.md` codifying the gate-versus-include decision rule (KTD1), ending in a Conformance Checklist section per the repo's standards-doc contract (`docs/standards/INDEX.md` registration is automatic — the commit gate rebuilds it), and update `doc-review-gloss-rule-dentry-emission.md`, `canonical-rule-cross-reference-replace-not-stack.md`, and CONCEPTS.md's "ID-to-gloss map" entry to script-first derivation with the run-keyed file as resolution source and a guarded in-context fallback.

**Patterns to follow:** subagent-bootstrap.md's ack shape (`<path> (<N> lines)` — the receipt extends it with the ` read` suffix per R2); SKILL.md's existing bootstrap-ack verification block; script-resolution guarded-fallback language.

**Test expectation:** none — instruction-prose and frontmatter change; mechanical behavior is covered by U3/U4 tests.

**Verification:** Grep finds no surviving "Do not load" prohibition or unrevised read-obligation restatement; frontmatter declares the hook with `${CLAUDE_PLUGIN_ROOT}`-prefixed command; the state-file write sits at Phase 3 entry (both dispatch and no-dispatch modes) and the delete at run completion; the marker grep over walkthrough.md, open-questions-defer.md, and bulk-preview.md is bidirectional — every prescribed question shape carries the R13 gate marker and every marker sits on a prescribed question shape; the new standards doc ends in a Conformance Checklist section; a dry-run walkthrough of the skill text walks Phase 1 → agents return → state file → reads → receipts → gated questions → completion delete without contradiction, walked once per mode (dispatch and no-dispatch/fallback — the no-dispatch walk replaces "agents return" with inline review completion); a live-session smoke on the real skill — invoked, files unread, fire a marked gated question (routing shape carrying the R13 marker) and observe the prefixed read deny, then read to EOF with receipts and observe the allow; a second smoke with a session-level brevity hook active asserts a marked per-finding question renders its heading and three labeled lines (AE4), and that a marked per-finding question with a deliberately mis-shaped body observes the format-deny reason (DENY4); grep confirms the headless envelope in synthesis-and-presentation.md carries the `Gloss map:` provenance line and both receipts (AE8); `scripts/verify-script-refs.sh` passes on the new invocations.

#### U5.D1. review-output-template.md stays prose-on-demand

**Decision:** `references/review-output-template.md` does not join the required-read set.

**Why:** It is presentation-only (the Phase 4 report format), loaded at render time from synthesis-and-presentation.md's existing instruction; gating it would add read evidence for a file whose absence degrades output shape, not decision correctness — and the two gated files cover four of the five documented #239 failures; the fifth (the Phase 4 report never printed) has no mechanical enforcement — the gate hooks AskUserQuestion calls, not message output — and stays prose-governed via the guaranteed walkthrough.md read.

**Source:** plan, 2026-12-04 flow-analysis finding

#### U5.D2. Gloss file renamed; post-edit re-derivation and documentation pass added

**Decision:** The gloss file takes the shared name `plan-gloss-<run_id>.json` (not a per-skill variant), U5 re-derives it after the Phase 4 edit pass and before envelope assembly, and U5's scope extends to the standards doc and the two learning docs plus CONCEPTS.md.

**Why:** One gloss filename for all skills is the user's direction — per-skill variants multiply files for no benefit. Mid-run-emitted D-entry IDs otherwise never reach the run's gloss file, so applied-fix lines pass bare after compaction. The learning docs still teach the retired in-context derivation — the replace-not-stack drift the plan's own cited learning warns against — and the gate-versus-include rationale belongs in written standards so the question is answered before it is asked again.

**Source:** user, 2026-12-04 review walk-through — approved coherence, documentation, and test-documentation proposals with the single-gloss-file amendment

#### U5.D3. Arming anchor, shape sets with marker, Conformance ending, U5.D1 correction (walk-through round 2)

**Decision:** U5's arming anchor is Phase 3 entry with both dispatch and no-dispatch definitions; the format config carries named shape sets (routing, per-finding, bulk-preview Proceed/Cancel) and every prescribed question site carries the R13 gate marker; the new standards doc ends in a Conformance Checklist section (INDEX.md registration omitted — the commit gate rebuilds it automatically); U5.D1's Why is corrected to "four of the five documented #239 failures," naming the un-printed Phase 4 report as the accepted prose-governed residual.

**Why:** The Phase 4 entry label contradicted its own parenthetical and would place the write after the reads it anchors (KTD2.D2); the flat pattern list denied compliant disjoint shapes and off-skill questions (KTD12); a standards doc without its Conformance section breaks the contract every standards doc in the repo should follow; and the every-failure claim in U5.D1 was false — a D-entry over-claim is the record future edits defer to.

**Source:** review agents coherence, adversarial, documentation-reviewer; user (registration-automatic correction, marker design), 2026-12-05

#### U5.D4. bulk-preview.md added to U5's Files list (review round 3)

**Decision:** `skills/ts-doc-review/references/bulk-preview.md` joins U5's Files list.

**Why:** U5's approach adds the R13 gate marker to bulk-preview.md's Proceed/Cancel question and its verification greps the file for markers, but the file sat outside the declared change set — an implementer scoped to Files would skip edits the same unit mandates.

**Source:** review agents coherence, feasibility, 2026-12-05 round-3 silent-fix pass (Files/approach completeness)

#### U5.D5. Seven-site enumeration, both-mode read clause, bidirectional marker grep, marker-aware smokes, owner wording in U5.D3 (walk-through round 3)

**Decision:** U5's shape sets enumerate all seven prescribed question sites (routing, per-finding walk-through, cascade, no-fix sub-question, Phase 5 terminal, Phase-4 write-access gate, bulk-preview Proceed/Cancel) (amended by U5.D6: eight sites — open-questions-defer.md's append-failure question joins); the SKILL.md read-block clause names the both-mode Phase 3-entry trigger; the marker grep is bidirectional; the live smokes fire a marked question and observe a mis-shaped marked format deny; U5.D3's Why carries the owner's wording — "every standards doc in the repo should follow" — with remediation of the existing standards docs tracked as issue #240.

**Why:** A two-site shape list leaves five prescribed sites format-unchecked; dispatch-anchored wording reads as a no-op on no-dispatch runs; a one-directional grep cannot catch a marker planted on a non-question; and the pre-marker smokes verified nothing about the round-3 design.

**Source:** user, 2026-12-05 walk-through — approved review agents coherence, feasibility, scope-guardian, adversarial (composite), test-documentation (smokes), and documentation's (wording) proposals

#### U5.D6. Eighth gated site: open-questions-defer.md's append-failure question (CodeRabbit review round 4)

**Decision:** open-questions-defer.md's append-failure question (Retry / Record only / Convert to Skip — issue #223's companion-audit gap) joins the gated set with a shape set and the R13 marker; open-questions-defer.md joins U5's Files; the marker grep covers it. Supersedes the seven-site count in U5.D5 and KTD12.D1 (KTD12.D2).

**Why:** The question is prescribed by the skill, so the marker mandate and shape enumeration were incomplete without it — ungated, it could fire without required reads on the exact failure path where the run is already degraded and most likely to improvise.

**Source:** user, 2026-12-05 — approved CodeRabbit finding 7 (fix)

#### U5.D7. Runtime compliance rule added; receipt literal pinned (verification round 1)

**Decision:** U5's skill-prose mandates gain one sentence — if the gate denies a question, complete the required reads (with receipts) and re-ask, never route around a denial — and U5's Patterns-to-follow pins the receipt literal (ack shape + ` read` suffix per R2, KTD3.D1). (Amended by U5.D8: the rule is reason-specific — read/format/gloss branches — and carries the KTD9 strike-threshold exit.)

**Why:** The plan mandated the reads and the fallback but never stated what the orchestrating model does when a denial actually fires; the runtime rule keeps skill prose simple — the script decides and self-explains, the skill complies — so the complex matching logic never enters runtime prose.

**Source:** user, 2026-12-05 — verification round 1, findings 4 and 8 (fix per user direction)

#### U5.D8. Runtime compliance rule made reason-specific and strike-aware; gloss invocation carries the document argument (CodeRabbit review round 5)

**Decision:** The runtime compliance rule (U5.D7) is amended: act on the denial reason — a read denial → complete the named reads with receipts; a format denial → add the named missing pattern to the question text itself (KTD5.D3 field binding); a gloss denial → gloss the named token — then re-ask, with the KTD9 in-chat fallback after three consecutive denials as the sanctioned exit, not a route-around; and the Phase 1 gloss invocation carries the reviewed document as its first positional argument (U3's contract — the call errors without it), with the guarded in-context fallback explicitly writing the same `plan-gloss-<run_id>.json` file.

**Why:** "Complete the reads and re-ask" only remedies read denials — a format or gloss denial repeated unchanged re-denies and burns strikes; a literal "never route around a denial" forbids the KTD9 fallback the same prose mandates; and the recorded invocation omitted the script's required argument, so the prescribed call errored on first use.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 findings (fix)

### U6. ts-plan integration

**Goal:** Give ts-plan the same treatment where its structure matches: gated reads from Phase 2 onward, receipts on mandated loads, gloss script at audit sites, precedence line.

**Requirements:** R10 (ts-plan parity), R5 (gloss check), R6 (brevity parity), R7 (reads the shared gloss file).

**Dependencies:** U1 (spike), U2 (per-run run-id — ts-plan gains the same Phase 1 generation), U3 (gloss script), U4 (gate script).

**Files:** `skills/ts-plan/SKILL.md`, `skills/ts-plan/references/plan-sections.md`, `skills/ts-plan/references/plan-handoff.md`, `skills/ts-plan/references/markdown-rendering.md`, `skills/ts-plan/references/synthesis-summary.md`, `skills/ts-plan/references/deepening-workflow.md`.

**Approach:** Generate the run's run-id at Phase 1 via `${CLAUDE_PLUGIN_ROOT}/scripts/run-id.sh` (mirroring U2 — ts-plan has no run-id mechanism today), and sweep leftover `ts-gate-ts-plan-<session_id>-*.json` files at the same boundary (KTD2.D3). Add the frontmatter hook declaration (config: gate-tag `ts-plan`; required = `references/synthesis-summary.md`, `references/plan-handoff.md`; read/gloss/format prefixes `ts-plan read gate:` / `ts-plan gloss check:` / `ts-plan format check:`; shape sets for the five fixed-form armed-phase sites — the 5.4 routing menu, tracker-selection, proceed-to-ts-work, the soft-cut blocking question, and 5.3.6b — mirroring the shapes the four prescribing files actually carry (SKILL.md, plan-handoff.md, synthesis-summary.md, deepening-workflow.md); default staleness). Every fixed-form armed-phase question site — the 5.4 routing menu, the tracker-selection question, the proceed-to-ts-work question, the soft-cut blocking question, and the 5.3.6b question, across SKILL.md, plan-handoff.md, references/synthesis-summary.md (the soft-cut blocking question's home), and references/deepening-workflow.md (5.3.6b's home) — carries the R13 gate marker (`metadata: {"gate": "ts-plan"}`); the 5.1.5 confirmation is prose and hook-invisible and carries no marker (KTD7). Improvised Phase 2 clarifying questions pass with the KTD12 advisory — unmarked and tripping no discriminator, they sit outside the gate — a boundary recorded here so a future consistency edit does not fold them into the shape sets (mirroring U6.D3's recording shape). At Phase 2 entry — a boundary every full run reaches, dispatch or no dispatch — the run writes the state file `${TMPDIR:-/tmp}/ts-gate-ts-plan-<session_id>-<run_id>.json`; resume runs (the Phase 0.1 short-circuit straight into Phase 5.3) generate the run-id, sweep leftover state files (KTD2.D3 — the resume path skips Phase 1's sweep), derive the gloss map from the written plan via `${CLAUDE_PLUGIN_ROOT}/scripts/extract-gloss-map.py` and merge it with the origin document's entries per U6.D9 (the Phase 0.1 short-circuit is a same-session resume, so the origin document is known; the resume path skips Phase 1's derivation site — without this the gloss check passes every token bare); if the origin document is unavailable on a resume edge, the derivation degrades to the written plan alone and the U6.D9 origin-ID drop is the recorded residual (U6.D10), and write the state file at that entry instead, so 5.3/5.3.8/5.4 questions are gated on both paths. At the 5.3.8 STOP site the run re-arms — rewrites the state file with a fresh `armed_at`, voiding read evidence predating it, and orders both re-reads: `references/synthesis-summary.md` re-read to EOF, then the forced `references/plan-handoff.md` load — so the 5.4 menu question requires post-5.3.8 evidence of both files rather than accepting Phase 2-era reads (KTD7's both-files cost applies at the re-arm). plan-handoff.md's 5.4 "Based on selection" prose deletes it only when the run exits (KTD7, KTD7.D1) — the routed action completing and control returning to the menu re-render leaves the gate armed for the deeper-review route's re-rendered 5.4 menu. Derive the run's gloss-map file from the origin document at Phase 1 when one exists (`plan-gloss-<run_id>.json`), and refresh it by merge after 5.2 — add the written plan's IDs to the Phase 1 map and keep every origin entry the written plan does not redefine, so an origin-only ID (e.g. `F2`) survives the refresh and a later question's bare `F2` still denies per R5; on conflict — an ID defined in both — the written plan's definition wins (U6.D9); the hook consumes only this file, so mid-authoring questions without it pass unglossed-but-allowed. Apply the read-mechanics block and receipts to the mandated loads: `references/markdown-rendering.md` (Phase 0), `references/synthesis-summary.md` (0.7 and 5.1.5), `references/plan-sections.md` + `references/markdown-rendering.md` (4.2, re-mandated at 5.2), `references/deepening-workflow.md` (5.3), `references/plan-handoff.md` (5.3 confidence-pass branch), and the 5.3.8 `STOP. Load plan-handoff.md now` site. Integrate the gloss script at the gloss-audit sites — Phase 3.5 field writing, the Phase 5.1 deletion test, and the conversational gloss rule — reading the run-keyed map file for cross-reference resolution on long or resumed sessions. Add the three-strike in-chat fallback clause beside the existing blocking-tool fallback, mirroring U5's wording. Add the precedence line mirroring U5's. Add the runtime compliance rule mirroring U5's: if the gate denies a question, act on the denial reason — a read denial: complete the named required reads (with receipts); a format denial: add the named missing pattern to the question text itself; a gloss denial: gloss the named token in the question or option text — then re-ask; never route around a denial, with the KTD9 in-chat fallback after three consecutive denials as the sanctioned exit. Keep solo-variant Phase 0.7 prose-only for its synthesis-summary read (pre-arming, gate unarmed by design).

**Patterns to follow:** U5's receipt and read-mechanics wording (same shapes, same skill-cluster vocabulary).

**Test expectation:** none — instruction-prose and frontmatter change.

**Verification:** Grep confirms every mandated-load site — including the 5.3 confidence-pass plan-handoff load — carries mechanics + receipt wording, the three-strike fallback clause sits beside the blocking-tool fallback, and no unrevised restatement remains; frontmatter declares the hook, every declared shape pattern matches the shape prose actually present in the four prescribing files — plan-handoff.md, SKILL.md, references/synthesis-summary.md (soft-cut), and references/deepening-workflow.md (5.3.6b) — (config-vs-reference drift caught before any live run), and the marker grep is bidirectional — every prescribed fixed-form question site carries the R13 gate marker and every marker sits on a prescribed site; the pre-Phase-2 question sites (Phase 0.x gates) are untouched by the gate per the unarmed predicate; a dry-run scenario trace walks Phase 0 question (unarmed) → Phase 1 run-id + sweep → Phase 2 entry writes state file → Phase 2 improvised clarifying question (armed, unmarked, no discriminator match — advisory allow per KTD12) → first fixed-form question (reads forced) → 5.1.5 confirmation (prose step, hook-invisible — not an AskUserQuestion; the read obligation surfaces at the first fixed-form armed question, AE5) → 5.2 write and gloss refresh → 5.3 confidence-pass plan-handoff load with receipt → 5.3.8 STOP: state file re-armed with fresh `armed_at`, synthesis-summary re-read to EOF then plan-handoff read to EOF → 5.4 menu question (AE9, both-files evidence post-5.3.8) → routed action completes → menu re-render stays armed (a deeper-review loop re-fires the 5.4 menu gated — KTD7.D1) → run exits → state file deleted → gate disarmed, with no phase contradiction; a second trace walks the Phase 0.1 resume short-circuit → run-id generated + leftover state files swept + gloss map derived from the written plan and merged with the origin document's entries (U6.D9, U6.D10) + state file written at entry into Phase 5.3 → 5.3.8/5.4 gated; a live-session smoke on the real skill — invoked, files unread, fire a marked gated question and observe the prefixed deny, then read to EOF with receipts and observe the allow; a second smoke with a session-level brevity hook active asserts the 5.4 menu question renders its prescribed shape, and one deliberately mis-shaped marked question observes the format deny reason (R6 verified, mirroring and completing U5's smoke); `scripts/verify-script-refs.sh` passes.

#### U6.D1. Run-id generation, Phase 2 arming, and completion timing pinned

**Decision:** U6 generates ts-plan's run-id at Phase 1 (U2 joins its dependencies), arms the gate by writing the state file at Phase 2 entry on every run — not at agent dispatch — and deletes it in plan-handoff.md only when the run exits (amended by KTD7.D1 — routed-action completion and menu re-render no longer delete it; the deeper-review loop's re-rendered 5.4 menu stays armed); plan-handoff.md joins U6's Files.

**Why:** The gate's state file, gloss file, and strike counter are all run-id-keyed, but no unit provided ts-plan a run-id — the gate would have silently no-opped. Arming at Phase 2 entry covers no-dispatch runs (research skipped or inline), which the dispatch-anchored design left unenforced. "Completes" (not "fires") keeps nested doc-review runs gated as the defense-in-depth claim requires, and the state-file deletion belongs where the routed action actually executes.

**Source:** user, 2026-12-04 review walk-through — approved scope-guardian, coherence, and feasibility proposals, choosing close-now over defer for no-dispatch coverage

#### U6.D2. U6.D1 rationale names the state-file deletion, not sentinels

**Decision:** U6.D1's Why now says "the state-file deletion belongs where the routed action actually executes" — the sentinel-emission language it carried was deleted from the design by KTD2.D1.

**Why:** Stale sentinel wording could lead an implementer editing plan-handoff.md to re-add the sentinel write KTD2.D1 removed.

**Source:** review agent coherence, 2026-12-04

#### U6.D3. Three mandated loads stay receipts-only, not gate-required

**Decision:** `references/markdown-rendering.md`, `references/plan-sections.md`, and `references/deepening-workflow.md` keep read-mechanics + receipts but do not join the gate-required set, which stays `synthesis-summary.md` + `plan-handoff.md`.

**Why:** The read gate denies until every required file is read at or after arming (R3), so a file whose mandated load site predates Phase 2 arming (markdown-rendering at Phase 0) or is phase-local (plan-sections at 4.2, deepening-workflow at 5.3) cannot join the required list without denying legitimate questions ahead of their load sites. Recording the boundary prevents a future consistency edit from adding them and breaking the gate — mirroring U5.D1's shape.

**Source:** user, 2026-12-05 walk-through — approved review agents coherence and scope-guardian's proposal

#### U6.D4. Resume arming, sweep, 5.3.8 re-arm, fallback clause, confidence-pass site, format smoke (walk-through round 2)

**Decision:** U6 arms on the resume path (Phase 0.1 short-circuit entry into Phase 5.3 — run-id generated, leftovers swept, and state file written there, per U6.D7); sweeps leftover state files at Phase 1 (KTD2.D3); re-arms at the 5.3.8 STOP with a fresh `armed_at` immediately before the forced plan-handoff load; adds the three-strike in-chat fallback clause mirroring U5's; adds the 5.3 confidence-pass plan-handoff load to the mandated-load list; carries shape sets with the R13 gate marker; and its verification gains the pattern-vs-reference grep plus the brevity-hook format smoke (positive render and one observed format deny).

**Why:** The resume short-circuit never reached Phase 1 or Phase 2, so the documented menu-without-routed-action failure recurred ungated on that path; Phase 2-era read evidence can outlive the model's memory of the file across the long authoring window, so the 5.4 menu is protected by re-arming exactly at the site whose skip-failure the plan documents; a ts-plan run exhausting its strikes meets a skill with no instruction for what happens next (the #239 improvisation class) without the fallback clause; the 5.3 confidence-pass load is a real mandated site (SKILL.md's confidence check orders plan-handoff loaded on the common grounded-plans path) that the list and its grep both missed; and R6/brevity parity were never exercised — a wrong shape config would deny every armed question three times on the first live brevity-hook run with no test layer catching it.

**Source:** user, 2026-12-05 walk-through — approved review agents coherence, test-documentation, feasibility, and adversarial's proposals

#### U6.D5. Three reference files added to U6's Files list (review round 3)

**Decision:** `skills/ts-plan/references/markdown-rendering.md`, `skills/ts-plan/references/synthesis-summary.md`, and `skills/ts-plan/references/deepening-workflow.md` join U6's Files list.

**Why:** U6's approach applies read-mechanics and receipts to all three files (Phase 0/4.2 markdown-rendering, 0.7/5.1.5 synthesis-summary, 5.3 deepening-workflow) and its verification greps every mandated-load site, but none was in the declared change set — the round-2 receipts rollout updated Approach and Verification without updating Files.

**Source:** review agent coherence, 2026-12-05 round-3 silent-fix pass (Files/approach completeness)

#### U6.D6. Re-arm orders both re-reads; five-site marker mandate; resume gloss derivation; trace alignment (walk-through round 3)

**Decision:** The 5.3.8 re-arm voids read evidence predating it and orders both re-reads (synthesis-summary re-read to EOF, then the plan-handoff load); the marker mandate enumerates the five fixed-form armed-phase sites (5.4 menu, tracker-selection, proceed-to-ts-work, soft-cut, 5.3.6b) with 5.1.5 excluded as prose; improvised Phase 2 clarifying questions pass with the KTD12 advisory, recorded as a boundary; the resume entry derives the gloss map via `extract-gloss-map.py`; the marker grep is bidirectional; and the dry-run traces walk the 5.1.5 step as prose, the re-arm with both re-reads, the resume entry with gloss derivation, and the Phase 2 question as an unmarked advisory allow.

**Why:** A re-arm that leaves Phase 2-era synthesis-summary evidence standing denies the 5.4 menu on a compliant run — the exact unmandated-read denial the finding names; an unenumerated mandate lets an implementer mark the menu alone; a resume run without gloss derivation passes every token bare; and the old traces contradicted KTD7's prose-exclusion and KTD12's advisory allow.

**Source:** user, 2026-12-05 walk-through — approved review agents feasibility (re-arm), coherence, scope-guardian, adversarial (composite), and product-lens's (resume) proposals

#### U6.D7. Four-file marker span, resume sweep, runtime compliance rule (verification round 1)

**Decision:** The marker mandate's span names all four prescribing files (SKILL.md, plan-handoff.md, synthesis-summary.md for the soft-cut question, deepening-workflow.md for 5.3.6b); the shape-drift verification grep covers the same four; the resume entry's enumeration gains the KTD2.D3 sweep; and the skill prose gains the same runtime compliance rule as U5's (U5.D7).

**Why:** Two of the five gated questions live outside the two-file span an implementer would have edited; the resume path skipped Phase 1's sweep (KTD2.D3's "cleared at next invocation" was untrue on that path); and the runtime denial-compliance rule was missing on both integrations.

**Source:** user, 2026-12-05 — verification round 1, findings 2, 6, and 8 (fix)

#### U6.D8. Runtime compliance rule mirrors U5.D8's amended form (CodeRabbit review round 5)

**Decision:** U6's runtime compliance rule mirrors U5.D8's amended form — reason-specific branches (read: complete the named reads with receipts; format: add the named missing pattern to the question text itself; gloss: gloss the named token) and the KTD9 in-chat fallback at three consecutive denials as the sanctioned exit.

**Why:** Same defect as U5's, mirrored: reads-only compliance loops on format and gloss denials, and a literal never-route-around forbids the fallback KTD9 defines.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 findings (fix)

#### U6.D9. Post-5.2 gloss refresh is a merge, not a rebuild (CodeRabbit review round 5)

**Decision:** The post-5.2 gloss refresh merges: the written plan's IDs are added to the Phase 1 map, every origin entry the plan does not redefine is kept (origin-only IDs such as `F2` survive), and an ID defined in both resolves to the written plan's definition. U5's post-Phase-4 re-derivation is unaffected: it re-reads the same reviewed document, so no second source can drop entries.

**Why:** The extractor reads one document; rebuilding from the written plan alone drops every origin-only ID — the written plan may legitimately omit implementation-irrelevant origin IDs, so a later question's bare `F2` would pass the gloss check against R5.

**Source:** user, 2026-12-06 — approved CodeRabbit round-5 finding (fix)

#### U6.D10. Resume-path gloss derivation merges with the origin document (verification round 3)

**Decision:** The Phase 0.1 resume branch's gloss derivation merges with the origin document's entries per U6.D9 — the short-circuit is a same-session resume, so the origin document is known; if the origin document is unavailable on a resume edge, the derivation degrades to the written plan alone and the origin-only-ID drop is the recorded residual.

**Why:** The resume branch rebuilt from the written plan alone, keeping the exact R5 exposure U6.D9 declares intolerable for the full-run refresh — the asymmetry this round's merge fix created went unacknowledged on the one path that skips Phase 1's origin derivation.

**Source:** user, 2026-12-07 — approved verification round-3 finding V2 (fix)

---

## Sources & Research

- Issue #239 body (failure evidence, proposed changes, acceptance criteria) and owner comments (hook-scoping constraint; script-to-file gloss direction; ts-plan inclusion) — github.com/taegosts-skills/taegosts-skills/issues/239.
- Claude Code docs, verified 2026-12-04: hooks reference (frontmatter skill hooks, PreToolUse matcher and deny JSON, hook stdin schema, transcript lag caveat), plugin components (hooks.json session-wide scope), tools reference (Read 25,000-token per-call limit, 256KB refusal, PARTIAL-view continuation; Bash ~30,000-char inline ceiling) — code.claude.com/docs.
- `docs/solutions/architecture-patterns/doc-review-gloss-rule-dentry-emission.md` — verified-handoff pattern.
- `docs/solutions/design-patterns/canonical-rule-cross-reference-replace-not-stack.md` — "an unread contract is an unenforced one" (line 61); enforcement at assembly time, not asked of prose; replace-not-stack; heading-only derivation silently empties on requirements docs.
- `docs/solutions/workflow-issues/ts-plan-phase-04-justification-gate.md` — gate + downstream consumption checks + explicit-unknown recording; gate narrowly, not always-on.
- `docs/solutions/conventions/subagent-bootstrap-dispatch.md` — the ack shape (`<path> (<N> lines)`) this plan generalizes into read receipts.
- `docs/solutions/workflow-issues/notification-resilience-via-disk-state.md` — disk state over claimed notifications; receipts as recovery evidence; now also the arming mechanism's precedent.
- `docs/solutions/tooling-decisions/skills-lack-plan-ktd-validation.md` — `scripts/extract-ktds.py` as the extraction precedent (contract + test bootstrap).
- Prior fix history (all prose-only): #222→PR #224, #227/#228→PR #229, #232→PR #235, #233/#234→PR #236 — the escalation to a mechanical layer is the delta this plan carries.
- `skills/ts-doc-review/SKILL.md:47` (gloss-map derivation), `:261` (deferred-load prohibition), `skills/ts-doc-review/references/subagent-bootstrap.md:20` (ack format), `references/walkthrough.md:9-44` (routing question), `:96-107` (per-finding format), `skills/ts-plan/SKILL.md:604` (5.3.8 STOP load).
