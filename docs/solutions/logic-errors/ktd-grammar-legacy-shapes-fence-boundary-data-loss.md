---
title: KTD grammar silently absorbed retired legacy shapes and dropped fenced bodies after legacy exclusion
module: scripts/lib/ktd_contract.py
date: 2026-12-08
problem_type: logic_error
component: tooling
severity: high
symptoms:
  - "Legacy-shaped KTD lines (hyphenated IDs in list/bold forms, marker-slot content lines) failed the reserved-shape pattern, fell through to the ordinary-prose path, and were silently absorbed into the preceding KTD's extracted spec with no warning"
  - "validate-ktd-format.py passed legacy-shaped lines clean, so the documented conversion fallback never triggered"
  - "A fenced code block opening directly after a legacy-shaped line (no blank line between) silently dropped the entire fenced body from the enclosing KTD's spec"
root_cause: logic_error
resolution_type: code_fix
related_components:
  - documentation
  - testing_framework
tags:
  - ktd
  - parser
  - silent-data-loss
  - legacy-shapes
  - fenced-code-blocks
  - parser-state
  - validation-gate
---

# KTD contract grammar silently absorbed retired legacy shapes and dropped fenced bodies

## Problem

Post-implementation verification of the KTD heading contract work (branch `docs/245-ktd-contract-plan`, commit `f7e11a1`) found two silent-data-loss bugs in the shared grammar module `scripts/lib/ktd_contract.py` — the single implementation of the "Key Technical Decisions" heading grammar consumed by both `scripts/extract-ktds.py` (JSON extraction) and `scripts/validate-ktd-format.py` (the contract validation gate wired into every plan-mutating skill):

1. **Retired legacy KTD shapes fell through classification and were absorbed into extracted specs.** Lines in the retired authoring shapes — hyphenated IDs in list and bold forms (`- KTD-3: entry`, `**KTD-3:** entry`) and marker-slot content lines (`**KTD2 [literal]. Title.** Tail.`, pre-removal authoring) — did not match `RESERVED_SHAPE_PATTERN`, so `classify_content_line` returned `None`, and they took the ordinary-prose path: silently appended to the preceding KTD's extracted `spec`. The validator passed documents containing them with zero violations, so the documented conversion fallback never triggered.

2. **A fence directly after a legacy-shaped line silently dropped the fenced body.** The `excluding_legacy` state flag — set when a legacy-shaped line starts an exclusion block — was never cleared by fenced lines, so a fenced code block opening directly after a legacy-shaped line (no blank line between) had its entire body excluded from the enclosing KTD's spec, violating the module's own Requirements.D13 rule: "fenced bodies remain part of the enclosing KTD's spec".

Both bugs produced no error, no warning, and exit 0 — the exact silent-failure class (`scripts/extract-ktds.py` failing silently on unmatched forms, repo issue #121) the module was built to kill.

## Symptoms

- `validate-ktd-format.py` exited 0 with empty `violations` on a plan section containing `- KTD-3: hyphenated list entry`, `**KTD-3:** hyphenated bold entry`, or `**KTD2 [literal]. Token format.** Tail.` — the R12 conversion fallback (which keys off the validator's convertible class) had nothing to act on.
- `extract-ktds.py` emitted those lines inside the preceding KTD's `spec` field, with no stderr warning and no `warnings`-array entry — contradicting Requirements.D11/U3.D2 ("they warn, never absorb into a preceding heading's spec").
- A fenced block placed immediately after a legacy-shaped line vanished from the enclosing KTD's `spec` entirely — `extract-ktds.py` output showed the spec ending at the legacy line, the fence and everything after it absent.
- No surface complained: exit codes clean, JSON well-formed, `count` plausible. Detection required deliberately comparing extracted spec text against the source document.

## What Didn't Work

The original design relied on **recognition-by-enumeration with a silent fall-through default**, and both bugs are variants of that one weakness:

- **Bug 1 — the enumeration was incomplete.** `RESERVED_SHAPE_PATTERN` pinned only `KTD\d+` + separator (`^KTD\d+[.:—](?=\s|\*\*|$)`). The retired hyphenated ID and the marker-slot content line were both named in the plan's own retired-shape inventory (the Problem Frame lists hyphenated IDs and marker authoring as shapes that exist in surviving plans), yet neither made it into the token list. `classify_content_line`'s contract split the world into "recognized legacy shape" (warn + exclude) and everything else (ordinary prose, appended to `current_body`) — so anything the pattern missed landed in the absorb path by default. There was no "unrecognized but KTD-shaped" guard.
- **Bug 2 — a cross-block state flag with an incomplete reset set.** `excluding_legacy` is a mode flag spanning multiple lines ("we are inside a legacy span; drop continuation lines"). Its reset ran only on the non-fenced paths (headings cleared it; the non-heading branch cleared it when a non-indented line ended the block). The fenced branch was a separate control path that skipped the reset — and worse, carried the stale flag into a guard:

  ```python
  if info.in_fence:
      # Fenced lines are content: never structure, never bounded,
      # never classified. They stay part of the enclosing spec.
      if sec and current_ktd is not None and not excluding_legacy:
          current_body.append(text)
      continue
  ```

  After a legacy-shaped line, `excluding_legacy` was still `True` at the fence, so `not excluding_legacy` was `False` and the entire fenced body was skipped — a guard reading stale cross-block state converted the exclusion into silent data loss.
- **The tests inherited the same blind spot.** The fixture corpora enumerated the same shape list the pattern did, because both were derived from the same token inventory. Parser and tests agreed on the gap; nothing failed until verification compared behavior against the plan's stated retired-shape inventory rather than against the tests.

## Solution

Two fixes in `scripts/lib/ktd_contract.py`, landed as commit `f7e11a1` on `docs/245-ktd-contract-plan`, with tests at three levels in all three suites. Recorded as decision U3.D2 in `docs/plans/2026-12-07-001-fix-ktd-contract-plan.md`.

### Fix 1: the reserved shape covers the retired hyphenated ID and marker-slot content lines

Before:

```python
RESERVED_SHAPE_PATTERN = re.compile(r"^KTD\d+[.:—](?=\s|\*\*|$)")
```

After:

```python
RESERVED_SHAPE_PATTERN = re.compile(r"^KTD-?\d+[.:—](?=\s|\*\*|$)")

# A marker-slot content line (pre-removal authoring): after the same
# list/bold strip, `KTD<n>` followed by whitespace and a `[` marker —
# the content-line sibling of MARKER_BEARING_HEADING_PATTERN (U3.D2).
MARKER_SLOT_CONTENT_PATTERN = re.compile(r"^KTD-?\d*\s*\[")
```

and `classify_content_line` returns the legacy-shaped kind when either matches:

```python
if (RESERVED_SHAPE_PATTERN.match(rest)
        or MARKER_SLOT_CONTENT_PATTERN.match(rest)):
    return KIND_LEGACY_SHAPED
return None
```

Both patterns are applied after the existing list-marker (`- `/`* `) and bold-marker (`**`) strip, so `- KTD-3: ...`, `**KTD-3:** ...`, and `**KTD2 [literal]. ...**` all classify as `legacy-shaped` and join the validator's convertible class. The `KTD<n>.D<m>` (and `KTD-<n>.D<m>`) D-entry reference stays unreserved: `RESERVED_SHAPE_PATTERN`'s lookahead `(?=\s|\*\*|$)` requires whitespace, a closing bold marker, or end of line after the separator, and in `KTD-3.D1 supersedes...` the next character is `D` — so references remain ordinary prose, pinned by an explicit test assertion.

### Fix 2: a fence is a block boundary — it clears the legacy exclusion

Before (the fenced branch of `parse_document`):

```python
if info.in_fence:
    if sec and current_ktd is not None and not excluding_legacy:
        current_body.append(text)
    continue
```

After:

```python
if info.in_fence:
    # Fenced lines are content: never structure, never bounded,
    # never classified. A fence is also a block boundary — it
    # ends any legacy-span exclusion, so the fenced body stays
    # part of the enclosing KTD's spec (Requirements.D13).
    excluding_legacy = False
    if sec and current_ktd is not None:
        current_body.append(text)
    continue
```

The guard that read the stale flag is replaced by clearing the flag: the fenced branch now resets `excluding_legacy` exactly as the heading branch already did (`finish_current()` plus `excluding_legacy = False`), making the fence a peer of headings as a block boundary. The `not excluding_legacy` condition disappears entirely — fenced lines append unconditionally again, as they did before the exclusion mechanism existed.

### Tests

- `tests/scripts/test_ktd_contract.py` (grammar-module level): `test_classify_reserved_shape_hyphenated_ids` (list, bold, and period forms of `KTD-<n>`), `test_classify_marker_slot_content_line` (`**KTD2 [literal]. Token format.** Tail.`, `- KTD3 [behavioral]. List form`), the unreserved-reference pin `classify_content_line("KTD-3.D1 supersedes the earlier ruling.") is None`, and `test_parse_document_fence_after_legacy_line_keeps_fenced_spec` — a `- KTD5: legacy list entry` line immediately followed by ```` ```python ```` asserts the fenced body and the following `After fence.` line are in the KTD's spec while the legacy line is not, and a `legacy-shaped` warning fires.
- `tests/scripts/test_extract_ktds.py` (extractor level): `test_hyphenated_and_marker_slot_legacy_forms_warn_and_stay_out_of_spec` pins spec-absence directly — `"hyphenated legacy entry" not in ktds[0]["spec"]` and `"Marker-slot entry" not in ktds[0]["spec"]` — plus exactly two `legacy-shaped` warnings at their 1-based line positions.
- `tests/scripts/test_validate_ktd_format.py` (two-parser agreement): the shared fixture corpus `_CORPUS` gained three fixtures, `hyphenated-legacy-list`, `hyphenated-legacy-bold`, and `marker-bearing-bold-content` (each expected validator exit 1). `test_corpus_extractor_and_validator_agree` runs every corpus fixture through both CLIs, so extending the corpus mechanically proves extractor and validator now warn/fail identically on the retired shapes — the U4.D1 drift guard doing its job.

Full suite: 257 passed; fleet-help 189; `detect-coverage-gaps.sh` reports 0 gaps; the validator run against the plan document itself exits 0, and the real-plan extraction pin was updated to 37 D-entries (35 authored + U4.D3 + U3.D2, the ledger entry this fix appended).

## Why This Works

**Bug 1.** The root cause is that a parser distinguishing "recognized legacy shapes" from "ordinary content" makes its default fall-through path a silent-data-loss path whenever the recognized set is defined by enumeration. The pattern fix works because it closes the enumeration against the shapes the contract itself declares retired: `KTD-?` admits the hyphenated ID without touching the separator semantics, and the second pattern recognizes the marker slot by its distinguishing feature (whitespace then `[` after the stripped ID) rather than by duplicating the heading pattern. The lookahead `(?=\s|\*\*|$)` is what keeps the two categories apart — it is satisfied by end-of-line or a bold close but not by more ID text — so `KTD-3.D1` references stay prose while `KTD-3.` and `**KTD-3:**` become warnings. Every recognizable retired shape now classifies explicitly, so the absorb path is reachable only by genuinely ordinary prose.

**Bug 2.** The root cause is an invariant over block-structured input maintained at an incomplete set of boundaries. `parse_document`'s line dispatch has three block kinds — headings, fenced lines, other non-fenced lines — and `excluding_legacy = False` ran on only two of them. The fix works because it restores the invariant at the boundary itself: a fence, like a heading, ends the preceding block, so the exclusion cannot span it. Removing the `and not excluding_legacy` guard matters as much as adding the reset — that guard converted stale state into a silent drop of exactly the content the module promises to keep (Requirements.D13). Clearing the flag at the boundary eliminates the state rather than compensating for it.

**Why one verification pass found both.** The architecture that surfaced them is the shared grammar module (plan KTD4: one grammar, two consumers accept/reject identically by construction) plus the shared fixture corpus and two-parser agreement test (U4.D1). Because both CLIs call `classify_content_line` and `parse_document`, one verification finding corrected both tools in one place, and because the corpus drives both `extract-ktds.py` and `validate-ktd-format.py` through `test_corpus_extractor_and_validator_agree`, adding the three retired-shape fixtures proved the agreement property for the new shapes rather than asserting it by inspection. The bugs were findable at all because the plan document states the contract's promises explicitly (D11: never absorbed; D13: fenced bodies stay in spec) — the verification pass tested behavior against the promises, not against the tests.

## Prevention

1. **Treat the default fall-through as a data-loss path, never a neutral one.** In any classifier that separates "recognized" from "ordinary", an unrecognized-but-shaped line should warn, never absorb. When adding a grammar classification, ask what the `None` return feeds: here it fed `current_body.append` — the absorb. If a new retired authoring shape appears, it needs a pattern joining the classification before merge, not a note in a comment.
2. **Enumerate retired shapes from the contract's own inventory, not from the pattern.** The hyphenated ID and marker slot were both named in the plan text the pattern was written from, yet omitted. Deriving the test corpus and the pattern independently from the same written inventory — and then asserting agreement — catches the omission on either side.
3. **Reset cross-line parser state at every block boundary, by structure.** State flags that span lines in a line-dispatch parser must be re-established in every branch of the dispatch (headings, fences, plain lines), not at the convenient sites. Writing the invariant down — "`excluding_legacy` is False at every block boundary" — makes the fenced branch's missing reset reviewable.
4. **Prefer clearing state at boundaries over guarding on stale state.** The buggy fenced branch guarded with `and not excluding_legacy`, which inherited whatever staleness the missed reset left. A guard reading cross-block state extends the state's blast radius; clearing the flag at the boundary removes the failure mode instead of relocating it.
5. **Extend the shared fixture corpus whenever grammar behavior changes.** `_CORPUS` in `tests/scripts/test_validate_ktd_format.py` is simultaneously the validator's accept/reject pin set and the two-parser agreement driver. New or newly-recognized shapes enter the corpus as fixtures; `test_corpus_extractor_and_validator_agree` then forces both CLIs to agree on them by construction.
6. **Pin silent-absorption with spec-absence assertions at three levels.** The assertion form that catches this class is `"legacy text" not in ktds[0]["spec"]` (extractor level), the classify-level unit pin, and the corpus-level both-CLI agreement — a test that only checks warnings fired would not have caught the fence-body drop, and a test that only checked the fence would not have caught the absorb.
