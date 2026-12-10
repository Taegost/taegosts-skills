---
title: "fix: Behavioral test suites for context-gather, locate-plan, and run-shellcheck"
type: fix
date: 2026-12-09
status: completed
---

# fix: Behavioral test suites for context-gather, locate-plan, and run-shellcheck

## Summary

Plan C of epic #247: dedicated behavioral suites for the three remaining targets from #199 — `scripts/context-gather.sh`, `scripts/locate-plan.py`, `scripts/run-shellcheck.sh` — plus a one-time re-enumeration of untested scripts across `scripts/` and `skills/*/scripts/`, with the residual skill-local gaps spun off to a new issue (#256). Tests-only PR closing #199; #185 stays open until #256 lands.

---

## Problem Frame

`docs/standards/testing-standards.md` requires every changed script to carry a corresponding test file, and #199 names five scripts that had none anywhere in the test tree. Two are already resolved by earlier plans of this epic: the `extract-ktds.py` suite landed with Plan A (PR #249) and `verify-ktd-literal.py` was deleted with Plan B (PR #250). #185 states the deeper problem: the only coverage these scripts had was the fleet `--help` smoke test, which proves a help flag exits cleanly and nothing else — a regression in actual behavior would pass CI. The gap also generates permanent `detect-coverage-gaps.sh` noise in ts-verify-implementation runs whenever these scripts change.

---

## Requirements

**Suites**

- R1. Each of `scripts/context-gather.sh`, `scripts/locate-plan.py`, and `scripts/run-shellcheck.sh` has a dedicated behavioral suite under `tests/scripts/` that `scripts/run-test-suites.sh` discovers by glob and (for the Python suite) bare `pytest tests/` collects, with no registration step anywhere. (Closes the #199 remainder.)
- R2. Suites assert exit codes plus happy, edge, and error paths per the bash and Python conformance checklists in `docs/standards/testing-standards.md` — coverage of real behavior, not `--help` shape. (Closes #185 for these scripts.)
- R3. The new bash suites are themselves shellcheck-clean under the repo `.shellcheckrc` at shellcheck 0.10.0 semantics, because `scripts/run-shellcheck.sh` scans `tests/` too.

**Corpus audit and findings**

- R4. A re-enumeration of untested scripts across `scripts/` and `skills/*/scripts/`, checked against both `tests/scripts/` and `tests/skills/` (plus the `tests/` root suites), is recorded in the PR body; every residual untested script beyond the five tracked in #199 is listed in a new spin-off issue. (Closes #185.)
- R5. Script defects exposed while writing the suites are recorded as findings with reproduction notes and spun off — not fixed in this PR.
- R6. The PR body carries explicit `Closes #199` and `Closes #185` lines so both auto-close on merge, per the epic's PR rule.

---

## Key Technical Decisions

### KTD1. Suite language mirrors script language, with the repo's two naming rules

Bash suites are dash-named (`tests/scripts/test-context-gather.sh`, `tests/scripts/test-run-shellcheck.sh`); the Python suite is underscore-named (`tests/scripts/test_locate_plan.py`). The aggregate runner discovers only `tests/scripts/test-*.sh`, `tests/skills/*/test-*.sh`, and `tests/scripts/*.bats`, and pytest collects only `test_*.py` — a dash-named Python suite is silently invisible and produces a false green.

### KTD2. Determinism via PATH shims and throwaway fixtures, never real external tools

`context-gather.sh` scenarios run against a PATH-shimmed `gh`; `run-shellcheck.sh` scenarios run against a PATH-shimmed `shellcheck`; git fixtures are throwaway tmp repositories. Real `gh` is absent in CI and real shellcheck behavior drifts across the pinned 0.10.0 and runner-preinstalled 0.9.0 — suites must not depend on either.

### KTD3. locate-plan.py suite is two-tier, with auto-discovery exercised from a copied script

Function tier imports the module via the importlib bootstrap (hyphenated filename blocks normal import; `tests/scripts/test_extract_ktds.py` is the precedent) and tests `extract_keywords_from_branch` and `find_plan_by_keywords` directly. CLI tier drives the script as a subprocess over `tmp_path` fixtures for explicit-path mode. Auto-discovery mode anchors `docs/plans` to the script's own repo root, not cwd, so end-to-end discovery scenarios copy the script into a fabricated tmp repo tree.

### KTD4. Characterization stance where documented contract and actual behavior diverge

Where a target script's behavior conforms to its documented contract, the suite asserts the contract. Where research found divergence — the `gh`-failure path in `context-gather.sh` aborts the script under `set -euo pipefail` instead of reaching its documented `has_open_pr_error` branch — the suite asserts the currently observed behavior, with a comment naming the finding, so the PR lands green. The contract assertion replaces the characterization when the spin-off fix lands. Tests-only scope is a user-confirmed constraint (2026-12-09 scope gate).

### KTD5. Re-enumeration is a one-time two-tree audit, not detector tooling

The audit is performed manually — every script in `scripts/` and `skills/*/scripts/` checked against `tests/scripts/`, `tests/skills/`, and the `tests/` root suites, pruning hidden directories (a live `.claude/worktrees/` checkout once quadrupled a corpus scan) — and its result is recorded in the PR body and the spin-off issue. `scripts/detect-coverage-gaps.sh` stays diff-scoped: it is blind to `tests/skills/` by construction, so enumeration correctness comes from the audit, not from extending the detector. One-time audit rather than a new corpus-wide mode is a user-confirmed constraint (2026-12-09 scope gate).

#### KTD5.D1. Audit checks three test locations, not two
**Decision:** The audit checks scripts against `tests/scripts/`, `tests/skills/`, and the `tests/` root suites.
**Why:** The original two-tree wording missed scripts covered only by a `tests/` root suite (e.g. `tests/test_split_ratification_csv.py`), which would file a false gap into the spin-off issue; R4 and U4 already stated three locations.
**Source:** review agent coherence, 2026-12-09 ts-doc-review headless round 1

---

## Scope Boundaries

- In scope: three suites, the re-enumeration record, spin-off issues for residual gaps and discovered defects.
- No target script, detector script, runner, CI workflow, or fleet-help list is modified. New suites need no registration.
- Fleet `--help` smoke coverage stays as-is; it remains the smoke layer only.

### Deferred to Follow-Up Work

- Behavioral suites for the residual untested skill-local scripts (research pre-enumeration 2026-12-09: concentrated under `skills/ts-compound/` and `skills/ts-compound-refresh/`; the executed audit in U4 is authoritative) — new issue per R4.
- Fix for the `context-gather.sh` `gh`-failure abort — new defect issue per R5.
- `detect-coverage-gaps.sh` blind spot for `tests/skills/` and the `locate-plan.py` docstring key drift — dedicated spin-off issues created in U4 before U1/U2 land, recorded as findings in the PR body, cross-linked as notes on the spin-off issues; no code change here.
- Fleet-wide migration of existing `set -uo pipefail` test suites to `set -euo pipefail` with `if` guards — #251; this plan's new suites already comply.

---

## Risks & Dependencies

- Characterized-bug baseline: the `context-gather.sh` `gh`-failure assertion locks in buggy behavior until the fix lands — the spin-off issue must state that its test flips from characterization to contract assertion. Mitigated: assertion carries a finding-reference comment.
- Suite self-application: new bash suites enter the corpus `run-shellcheck.sh` scans; a shellcheck violation in a suite fails CI. Mitigated: R3 and the pre-commit hook catch it before push.
- Corpus drift: scripts added between plan and execution change the residual set. Mitigated: U4's executed audit is authoritative; counts are not hardcoded as contract.

---

## Implementation Units

### U1. Bash suite for context-gather.sh

**Goal:** `tests/scripts/test-context-gather.sh` gives `scripts/context-gather.sh` behavioral coverage of its JSON contract.
**Requirements:** R1 (glob-discovered suite), R2 (exit codes + happy/edge/error paths), R3 (shellcheck-clean).
**Dependencies:** none.
**Files:** `tests/scripts/test-context-gather.sh` (create). Script under test is not modified.
**Approach:** Mirror the `tests/scripts/test-detect-coverage-gaps.sh` skeleton with one deviation: `set -euo pipefail` per `docs/standards/script-security-standards.md` §1, wrapping intentionally-failing invocations in `if !` / `|| status=$?` guards (`-e` exempts conditional context; migrating the older `set -uo pipefail` suites is tracked in #251). Inline `ok()`/`die()` counters, `mktemp -d` with an EXIT trap, guarded `cd`, Results summary, Given/When/Then comments. Each scenario builds a throwaway git repo and invokes the script with stdin closed; a PATH-shimmed `gh` (recording its arguments) provides PR-state determinism per KTD2 (PATH shims and throwaway fixtures). JSON outputs are asserted via `python3 -c` validators over captured stdout. The `gh`-failure scenario asserts observed behavior per KTD4 (characterization on divergence).
**Patterns to follow:** `tests/scripts/test-detect-coverage-gaps.sh`; trap conventions verified by `tests/scripts/test-cleanup-traps.sh`.
**Test scenarios:**
- Happy path: clean repo on a named branch, shimmed `gh` emits the post-jq scalar `OPEN` on stdout (the script invokes `gh pr view --json state --jq '.state'` and compares the output literally, so the shim stands in for the filtered command, not raw `gh`) — exit 0; JSON carries `current_branch`, `default_branch`, `recent_commits` (each entry `hash` + `subject`), `working_tree` with `staged`/`modified`/`untracked`, `is_dirty: false`, `unpushed_count`, `has_open_pr: true`, `has_open_pr_error: false`.
- Happy path: repo with one staged, one modified, one untracked file — the three paths land in their respective arrays; `is_dirty: true`.
- Happy path: shimmed `gh` emits a non-OPEN scalar (e.g. `MERGED`) — `has_open_pr: false`, `has_open_pr_error: false`.
- Edge: staged rename (`R` porcelain status) — parsed as a rename entry, not duplicated add/delete.
- Edge: detached HEAD — `current_branch: null`, exit 0.
- Edge: upstream set — bare remote as origin, branch pushed, two more commits added — `unpushed_count: 2` (the `@{upstream}..HEAD` count), exercising the primary path against a value distinct from the fallback.
- Edge: branch with no upstream — `unpushed_count` falls back to total commit count.
- Edge: more than ten commits — `recent_commits` caps at ten entries.
- Error path: cwd outside any git repo — exit 1, stderr carries `{"error": "not a git repository"}`.
- Error path (characterization, KTD4): shimmed `gh` exits 1 ("no pull requests found") — currently the script aborts with exit 1 and empty stdout/stderr, never reaching `has_open_pr_error`; assert observed behavior with a finding-reference comment.
- Side effect: no files created in the invocation cwd.
**Verification:** suite passes standalone, is discovered by `scripts/run-test-suites.sh`, and the suite itself passes shellcheck.

#### U1.D1. gh shim emits post-jq scalar output
**Decision:** The shimmed `gh` emits the post-jq scalar (`OPEN`, `MERGED`) on stdout, not raw JSON.
**Why:** `context-gather.sh` invokes `gh pr view --json state --jq '.state'` and compares the captured output literally to `OPEN`; a shim emitting raw JSON would fail every PR-state scenario on first run. The shim stands in for the filtered command per KTD2.
**Source:** user, 2026-12-10 approved review agent coherence's proposal (coherence, feasibility, and test-documentation all flagged it)

#### U1.D2. Suites comply with script-security-standards §1
**Decision:** The suite runs `set -euo pipefail` with `if !` / `|| status=$?` guards around intentionally-failing invocations, deviating from the `set -uo pipefail` exemplar skeleton.
**Why:** `docs/standards/script-security-standards.md` §1 forbids `set -uo pipefail` without `-e`; user ruling (2026-12-10): new suites comply with the standard using guard context rather than the standard gaining a test-suite exemption. Migrating the existing `set -uo pipefail` suites is tracked in #251.
**Source:** user, 2026-12-10 ruling (override of review agent documentation's exemption proposal)

#### U1.D3. Upstream-set unpushed_count scenario added
**Decision:** U1 gains an upstream-set edge scenario (bare remote, pushed branch, two commits ahead → `unpushed_count: 2`), and the happy-path key enumeration includes `unpushed_count`.
**Why:** Only the no-upstream fallback was tested; the primary `@{upstream}..HEAD` path had no scenario, and the JSON contract's `unpushed_count` key was missing from the enumerated assertions.
**Source:** user, 2026-12-10 approved review agent test-documentation's proposal (coherence concurred)

### U2. Pytest suite for locate-plan.py

**Goal:** `tests/scripts/test_locate_plan.py` covers `scripts/locate-plan.py` behavior at both function and CLI level.
**Requirements:** R1 (pytest-collected suite), R2 (exit codes + happy/edge/error paths).
**Dependencies:** none.
**Files:** `tests/scripts/test_locate_plan.py` (create). Script under test is not modified.
**Approach:** Two-tier per KTD3 (two-tier locate-plan suite): function tests via the importlib bootstrap; CLI tests via a subprocess helper returning `(stdout, stderr, returncode)` over `tmp_path` fixtures. Auto-discovery scenarios copy the script into a fabricated tmp repo (`<tmp>/scripts/locate-plan.py` plus `<tmp>/docs/plans/…`) so the script's repo-root anchoring resolves inside the fixture. Plain `test_*` functions only; no module-level execution; the ambiguous output asserts the actual key set `path`/`status`/`candidates` (the `status` and `candidates` keys are the docstring drift), and the no-match output asserts `path`/`error`, with a comment noting the docstring drift finding.
**Patterns to follow:** `tests/scripts/test_extract_ktds.py` (importlib bootstrap, subprocess helper, tmp_path usage).
**Test scenarios:**
- Happy path: `--help` — exit 0, usage text on stdout.
- Happy path: explicit path to an existing file — `{"path": <absolute resolved path>, "error": ""}`, exit 0.
- Happy path (auto-discovery): branch `fix-alpha-widget` uniquely matches a plan named `<date>-001-fix-alpha-widget-plan.md` — `path` to that plan, exit 0.
- Happy path (auto-discovery): two plans share the distinguishing token — `status: "ambiguous"` with a `candidates` list, exit 0 (ambiguity is not an error).
- Happy path (auto-discovery): branch tokens match no plan — empty `path` and empty `error`, exit 0.
- Edge (function tier): keyword extraction strips type prefixes (`feature/`, `fix/`, `docs/`, `test/`, …) and a leading ticket number, splits on `-`/`_`, drops tokens shorter than three characters and stop words.
- Edge (function tier): plan scoring strips the leading date-and-sequence prefix before token comparison.
- Error path: explicit path missing — `error` names the file, exit 1.
- Error path: explicit path exists but is not a file — `error` says "Path is not a file", exit 1.
- Error path: detached HEAD — `error` mentions the branch could not be determined, exit 1.
**Verification:** bare `pytest tests/scripts/test_locate_plan.py` passes; suite collected by bare `pytest tests/` in CI.

#### U2.D1. Correct no-match output key set
**Decision:** The U2 Approach asserts the ambiguous output keys as `path`/`status`/`candidates` and the no-match output keys as `path`/`error`.
**Why:** The original text implied the no-match payload carries `status`/`candidates`; the script's actual no-match payload is empty `path`/`error`, and asserting the wrong keys would fail on first run or get loosened into uselessness.
**Source:** review agent coherence, 2026-12-09 ts-doc-review headless round 1

### U3. Bash suite for run-shellcheck.sh

**Goal:** `tests/scripts/test-run-shellcheck.sh` covers `scripts/run-shellcheck.sh` exit-code mapping and report output.
**Requirements:** R1 (glob-discovered suite), R2 (exit codes + happy/edge/error paths), R3 (shellcheck-clean).
**Dependencies:** none.
**Files:** `tests/scripts/test-run-shellcheck.sh` (create). Script under test is not modified.
**Approach:** The script derives its repo root from its own location, so each scenario copies it into a tmp tree per KTD2 (PATH shims and throwaway fixtures), placing the copy under a non-scanned single-level dir (e.g. `<tmp>/bin/run-shellcheck.sh`): repo-root derivation (`SCRIPT_DIR/..`) still resolves to the tmp root, and the copy is never self-discovered by the scan. Populated trees get fabricated `*.sh` files under `tests/`/`scripts/`/`skills/`; the zero-scripts scenario uses a tree with none of those subtrees. The suite runs `set -euo pipefail` per `docs/standards/script-security-standards.md` §1 with `if !` / `|| status=$?` guards on intentionally-failing invocations, same as U1. A PATH-shimmed `shellcheck` (recording arguments, exit code configurable) drives the outcomes; real shellcheck is never required.
**Patterns to follow:** `tests/scripts/test-detect-coverage-gaps.sh` skeleton and output assertions.
**Test scenarios:**
- Happy path: shimmed shellcheck exits 0 over a tree with shell scripts — per-script `PASS:` lines, `All scripts pass shellcheck.`, exit 0.
- Happy path: shim invoked with `-x -P SCRIPTDIR` plus each discovered script path — invocation contract asserted from the shim's argument log.
- Error path: shimmed shellcheck exits nonzero on one script — `FAIL:` line for that script, issue-count summary, exit 2.
- Error path: no `shellcheck` on PATH — exit 1.
- Edge: tree with zero shell scripts — `No shell scripts found.`, exit 0.
- Side effect: no files created outside the tmp tree.
**Verification:** suite passes standalone, discovered by `scripts/run-test-suites.sh`, shellcheck-clean itself.

#### U3.D1. Copied script placed outside scanned subtrees
**Decision:** The copied `run-shellcheck.sh` lives under a non-scanned dir such as `<tmp>/bin/`, not `<tmp>/scripts/`.
**Why:** The script scans `tests/`, `scripts/`, and `skills/` with no self-exclusion, so a copy at `<tmp>/scripts/run-shellcheck.sh` is always ≥1 discovered script and the "No shell scripts found." branch is unreachable. `SCRIPT_DIR/..` still resolves the tmp root from `<tmp>/bin/`. Set-flag compliance (`set -euo pipefail` + guards) mirrors U1.D2.
**Source:** user, 2026-12-10 approved review agent feasibility's proposal

### U4. Re-enumeration, findings record, and spin-off issues

**Goal:** The #185 corpus audit is executed and recorded; residual gaps and discovered defects land as tracked issues; the PR body carries the close lines.
**Requirements:** R4 (two-tree audit recorded, residual gaps spun off), R5 (defects recorded, not fixed), R6 (PR close lines).
**Dependencies:** U1 (context-gather suite), U2 (locate-plan suite), U3 (run-shellcheck suite) — the audit's authoritative state includes the landed suites.
**Files:** none created in-repo; outputs are the PR body, spin-off issues, and issue comments.
**Approach:** Run the two-tree audit per KTD5 (one-time two-tree audit): enumerate every script in `scripts/` and `skills/*/scripts/` (pruning hidden directories), check each against `tests/scripts/`, `tests/skills/`, and the `tests/` root suites, and reuse the full/lib/skip scope vocabulary from `scripts/verify-scripts.sh` to classify results. Create the residual-gap issue listing every untested script the audit finds. Create a defect issue for the `context-gather.sh` `gh`-failure abort (reproduction: PATH-shim `gh` exiting 1 on a branch without a PR aborts the script with empty stdout and stderr), stating that U1's characterization assertion flips to the documented contract when fixed. Open a dedicated issue for each remaining finding before U1/U2 land so test comments cite the numbers: the `detect-coverage-gaps.sh` `tests/skills/` blind spot and the `locate-plan.py` docstring key drift (each with reproduction notes; the blind-spot issue records the limitation — extending the detector stays out of scope per KTD5). Cross-link both as comments on the spin-off issues. PR body carries the audit table, the findings record (both findings with reproduction notes and issue links), plus `Closes #199` and `Closes #185`.
**Test expectation:** none — documentation and tracker work; no behavioral change.
**Verification:** every script the audit lists as untested appears in the spin-off issue; dedicated issues exist for both findings before U1/U2 land; PR body carries audit table, findings record, and close lines; #199's five-script list fully accounted for (three suites here, one suite in Plan A, one deletion in Plan B).

#### U4.D1. Dedicated issues for both research findings
**Decision:** U4 opens a dedicated issue per finding (`detect-coverage-gaps.sh` `tests/skills/` blind spot, `locate-plan.py` docstring key drift) before U1/U2 land, instead of recording them only as comments on other issues.
**Why:** U1/U2 test comments reference "the finding" and need an issue number to cite; a PR body is not a durable tracker home. Extending the detector stays out of scope per KTD5 — the blind-spot issue records the limitation without mandating extension.
**Source:** user, 2026-12-10 approved review agent scope-guardian's proposal

#### U4.D2. PR body carries the findings record
**Decision:** U4's PR-body spec includes the findings record (both findings, reproduction notes, issue links) alongside the audit table and close lines.
**Why:** The Approach named only the audit table and `Closes` lines while the Deferred section already promised findings in the PR body; the executable unit now matches that intent and R5's record rule, keeping findings visible at merge review.
**Source:** user, 2026-12-10 approved review agent coherence's proposal

#### U4.D3. #185 close line removed at review
**Decision:** The PR body carries only `Closes #199`; the `Closes #185` line is removed.
**Why:** #185's acceptance criteria require a behavioral test or documented exemption for every command-surface script, and the audit found 7 residual untested skill-local scripts (spun off as #256) — closing #185 on merge would be premature. This supersedes R6's close-line pair and R4's "(Closes #185.)" gloss.
**Source:** CodeRabbit review finding on PR #252, user-confirmed disposition, 2026-12-10

---

## Sources & Research

- Issues #247 (epic — Plan C row, execution rules), #199 (five-script list, acceptance criteria), #185 (two-tree enumeration requirement, exemption rule); PRs #249 (Plan A) and #250 (Plan B) for what already landed.
- `docs/standards/testing-standards.md` — naming rules, bash and Python conformance checklists.
- Exemplars: `tests/scripts/test-detect-coverage-gaps.sh` (bash skeleton), `tests/scripts/test_extract_ktds.py` (pytest two-tier), `tests/scripts/test-cleanup-traps.sh` (trap verification).
- `docs/solutions/tooling-decisions/compliance-gate-scope-classification.md` — runner discovery globs, stdin-closed invocation trap, tool version pins (shellcheck 0.10.0, bats 1.13.0, pytest 9.1.0), corpus-scan pruning.
- `docs/solutions/tooling-decisions/claude-code-plugin-script-path-resolution.md` — `context-gather.sh` path-resolution history (why callers invoke it guarded).
- `docs/solutions/conventions/scheme-retirement-supersession-banner-sanctioned-residue.md` — detector counting deletions as changes (post-fix detector only), plugin-cache text lag.
- `scripts/run-test-suites.sh` (discovery globs), `.github/workflows/ci.yml` (CI steps and pins), `.pre-commit-config.yaml` (commit-gate hooks).
