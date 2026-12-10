---
title: "Deterministic behavioral tests for repo tooling scripts"
date: 2026-12-10
category: docs/solutions/design-patterns
module: "scripts/ tooling behavioral test suites (context-gather.sh, locate-plan.py, run-shellcheck.sh)"
problem_type: design_pattern
component: testing_framework
severity: medium
applies_when:
  - "A repo script under test depends on external tools (gh, shellcheck) that are absent or version-drifting in CI and behavior must be pinned deterministically"
  - "A shell script under test compares captured command output literally, so the PATH shim must stand in for the filtered command (post-jq scalar) rather than the raw upstream tool"
  - "A script derives its anchor or scan root from its own location, so the test must relocate or copy the script into a fabricated tmp tree so self-anchored paths resolve to the fixture, not the real repo"
  - "A child process must run with a controlled PATH, requiring the absolute interpreter path to be resolved first instead of the naive `PATH=$dir bash script` prefix form"
  - "A test documents observed-but-unreachable behavior (defect filed) and must assert the observed contract with a finding-reference comment until the defect is fixed"
symptoms:
  - "Repo scripts had only fleet --help smoke coverage; no dedicated behavioral suites existed in tests/scripts/ or tests/skills/"
  - "Behavioral tests of tool-dependent scripts are nondeterministic when tools are missing or drift versions between local and CI environments"
  - "Coverage audits that grep tests/ for script-name references overcount: fleet-help smoke references and fixture-string mentions are not dedicated behavioral coverage, and diff-scoped detectors miss tests/skills/"
root_cause: test_isolation
resolution_type: test_fix
related_components:
  - tooling
  - development_workflow
tags:
  - behavioral-testing
  - path-shims
  - determinism
  - test-isolation
  - shell-scripts
  - ci-stability
  - coverage-audit
---

# Deterministic behavioral tests for repo tooling scripts

## Context

The test-debt remainder plan (Plan C, issue #247) audited the fleet's 62 scripts for behavioral coverage and found three core tooling scripts with no dedicated suite: `scripts/context-gather.sh`, `scripts/run-shellcheck.sh`, and `scripts/locate-plan.py`. Each presented a different obstacle to a plain "run the real script" test:

1. **External tools that vary by environment.** `context-gather.sh` shells out to `gh` (`gh pr view --json state --jq '.state'`), which is absent or unauthenticated in CI. `run-shellcheck.sh` shells out to `shellcheck`, whose version drifts between the repo-pinned 0.10.0 and whatever a runner has installed (0.9.0). A suite invoking the real binaries is either unrunnable in CI or sensitive to tool version.
2. **Scripts anchored to their own location.** `run-shellcheck.sh` derives `REPO_ROOT` from `dirname "$0"`/.. (`scripts/run-shellcheck.sh:30-31`) and scans `tests/`, `scripts/`, and `skills/` with no self-exclusion (`:45`). `locate-plan.py` anchors auto-discovery's plans dir to `Path(__file__).parent.parent / 'docs' / 'plans'` (`scripts/locate-plan.py:171-174`), ignoring the cwd. Running either in place against a fabricated tree either self-discovers or reads the real repo's files.
3. **Documented contract diverging from observed behavior.** `context-gather.sh` documents a `has_open_pr_error` flag on gh failure, but that branch is unreachable under the script's own `set -euo pipefail` (defect #253). `locate-plan.py`'s docstring documents only `path`/`error` output keys, while the ambiguous-discovery payload carries `path`/`status`/`candidates` (drift #255).
4. **Audit blind spots.** Reference-grep over `tests/` mistook fleet `--help` smoke references and fixture-string mentions for coverage, and the diff-scoped detector never looked under `tests/skills/` (#254).

The three landed suites — `tests/scripts/test-context-gather.sh`, `tests/scripts/test-run-shellcheck.sh`, `tests/scripts/test_locate_plan.py` — solve each obstacle with a pattern that generalizes to the rest of the fleet.

## Guidance

### 1. PATH shims for external-tool determinism

Give every externally-invoked tool a shim: an executable stand-in placed first on PATH for one invocation only (`PATH="$shimdir:$PATH" cmd`), never mutating the parent shell. The landed shim contract has three parts, all driven by environment variables so each scenario reconfigures it without rebuilding it:

- **argv logging** — append each argument one per line to a log file named by an env var (`GH_SHIM_LOG`, `SHIM_LOG`). The log turns "did the script call the tool correctly?" into a file assertion.
- **configurable stdout** — print the value of an env var, with a default (`printf '%s\n' "${GH_SHIM_OUT:-OPEN}"`).
- **configurable exit code** — `exit "${GH_SHIM_EXIT:-0}"`, or a selective form: fail only when some argument contains a substring (`SHIM_FAIL_ON`), so one fabricated script fails while its siblings pass.

**The load-bearing detail: the shim must emit the post-filter form the script consumes, not the tool's raw output.** `context-gather.sh` runs `gh pr view --json state --jq '.state'` — the jq filter is an argument to gh, so there is no separate jq binary to shim and the command's stdout is already the scalar — then compares the captured output literally: `[[ "$pr_state" == "OPEN" ]]` (`scripts/context-gather.sh:83-87`). A shim that dumps raw `{"state": ...}` JSON therefore fails *every* PR-state scenario (the literal comparison never sees `OPEN`), and the failure reads as a script bug rather than a fixture bug. The shim stands in for the already-filtered command: emit `OPEN`/`MERGED`, not the JSON document.

The argv log then pins the invocation contract for free: `test-context-gather.sh` scenario 1 reads the log and asserts the full six-argument query (`pr view --json state --jq .state`, `tests/scripts/test-context-gather.sh:139-150`), and `test-run-shellcheck.sh` scenario 2 asserts flag presence plus per-script invocation count — every token (`-x`, `-P`, `SCRIPTDIR`, each discovered path) appears in the log, and 4 args x 3 scripts = 12 lines proves one invocation per script. That is token membership plus a total count, not argument order: an invocation with swapped arguments would still pass, so strengthen to ordered per-invocation groups if order matters to the contract (`tests/scripts/test-run-shellcheck.sh:150-165`).

### 2. Self-anchoring scripts are tested via a placed copy

A script that resolves paths from its own location must be tested through a copy, placed so two constraints hold simultaneously: `SCRIPT_DIR`/.. still resolves the fabricated root, and the copy is not discovered by the script's own scan.

- **`run-shellcheck.sh`:** a copy under `<tmp>/scripts/` would always be at least one discovered script, making the zero-scripts branch (`"No shell scripts found."`, exit 0, `scripts/run-shellcheck.sh:47-50`) unreachable by construction. The landed placement is `<tmp>/bin/run-shellcheck.sh` — `bin/` is outside the scanned subtrees (`tests/`, `scripts/`, `skills/`), while `SCRIPT_DIR/..` still resolves the tmp root (`tests/scripts/test-run-shellcheck.sh:66-71`, scenario 5 at `:202-210`).
- **`locate-plan.py`:** auto-discovery anchors to the script's own file location, so those scenarios fabricate a whole tmp repo — `<tmp>/repo/scripts/locate-plan.py` (copied with `shutil.copy2`), `<tmp>/repo/docs/plans/*.md`, then `git init -q -b <branch>`, local identity config, `git add .`, one commit — and run the **copy** with cwd inside the repo (`_make_tmp_repo` + `run_copied`, `tests/scripts/test_locate_plan.py:76-119`). Detached-HEAD scenarios reuse the same fixture plus a `git checkout --detach`.
- **Choose per scenario, not per script.** Only scenarios exercising the anchored paths need the copy. `context-gather.sh` also self-anchors — but its anchor locates its companion `git-default-branch.sh`, a real-repo asset the script *should* use — so that suite runs the real script by absolute path and lets cwd supply the throwaway git repo (`tests/scripts/test-context-gather.sh:22,67-80`). Copy when the anchor must point *into* the fixture; run in place when the anchor resolves repo assets that should be used as-is.
- **Explicit-path scenarios skip the machinery.** `locate-plan.py`'s explicit-path CLI tests use the real script and plain `tmp_path` files — no git, no copy (`test_locate_plan.py:203-230`).

### 3. The bare-PATH trap: resolve the interpreter before stripping PATH

Empirically, `PATH="$dir" bash <script>` fails with rc=127, not the script's own exit code. The `PATH=` prefix assignment is applied to the command's environment *before* the parent bash resolves the command word `bash` — so the parent looks up `bash` on the stripped PATH, finds nothing, and exits 127 before the child starts. On first sight this reads as "the shim dir is missing something"; it is the harness's own lookup failing.

Fix — two lines, recorded as a comment at the top of the suite (`tests/scripts/test-run-shellcheck.sh:30-33`):

```bash
child_bash=$(command -v bash)                 # resolve while PATH is intact
PATH="$dir" "$child_bash" "$script" </dev/null
```

The tool-absent scenario then needs only the external commands the script runs *before* its availability check. `run-shellcheck.sh` calls `dirname` (inside the `SCRIPT_DIR` resolution, `:30`) before `command -v shellcheck` (`:34`); `cd`/`pwd` are builtins. So the bare PATH is one directory holding one symlink (`tests/scripts/test-run-shellcheck.sh:190-197`):

```bash
mkdir -p "$nobin"
ln -s "$(command -v dirname)" "$nobin/dirname"
PATH="$nobin" "$child_bash" "$tree4/bin/run-shellcheck.sh" </dev/null ...
```

The child reaches its own availability check, prints `ERROR: shellcheck is not installed.`, and exits 1 — the branch under test, exercised without uninstalling anything.

### 4. Characterize contract divergence; let CI flip the assertion

Where a script's documented contract diverges from its actual behavior, a tests-only PR cannot fix the product (that needs its own reviewed change), but a suite asserting the *documented* contract can never go green. The landed stance: **assert the observed behavior, with a comment at the assertion citing the defect issue and stating the flip condition.** The suite lands green now; when a behavior-changing fix lands, CI fails at the characterization assertion and the fix PR flips it to the contract assertion in the same change. One exception: a fix that only corrects documentation (like #255's docstring rewrite — the payload itself is the contract, so the fix changes no runtime behavior) leaves the assertions green; there the assertion comment's flip is a manual edit in the fix PR, not a CI tripwire.

Landed instances:

- **Unreachable error branch (#253).** `context-gather.sh` documents `has_open_pr_error: true` on gh failure (`:77-78`), and the code has the branch (`:91-94`) — but it is dead: `pr_state=$(gh pr view ... 2>&1)` is a plain command substitution under the script's `set -euo pipefail` (`:17`), so a nonzero gh exit aborts the script immediately with exit 1 and empty stdout/stderr. The `gh_exit=$?` on the next line (`:84`) is never reached. Scenario 10 asserts exactly that observed triple — rc=1, `! -s` stdout, `! -s` stderr — with the comment naming #253 and the flip: "when issue #253 is fixed, this assertion flips to the documented contract (`has_open_pr_error: true`, exit 0)" (`tests/scripts/test-context-gather.sh:407-435`).
- **Docstring drift (#255).** `locate-plan.py`'s docstring documents only `path`/`error`, but the ambiguous payload is `{path, status, candidates}` with no `error` (`scripts/locate-plan.py:184-191`); the no-match payload really is just `{path, error}` (`:192-198`). The suite asserts **exact key sets** on both — `set(payload.keys()) == {"path", "status", "candidates"}` and `== {"path", "error"}` — with comments citing the finding (`tests/scripts/test_locate_plan.py:250-292`).

Both divergences stay visible in code and both spin-off issues (#253, #255) carry the fix, while the tests-only PR lands independently and green.

### 5. Audit coverage by location, not by grep

Reference-grep over `tests/` is not a coverage audit. Fleet `--help` smoke suites reference every script by name (a hit that exercises no behavior), and fixture files contain script-name strings. A behavioral-coverage census must:

1. **Enumerate all suite locations** — `tests/scripts/`, `tests/skills/`, and the `tests/` root. The diff-scoped detector keyed on `tests/scripts/` and was blind to suites living under `tests/skills/` (#254).
2. **Classify every name hit** — dedicated behavioral suite vs smoke reference vs fixture-string mention. Only the first counts.
3. **Quantify the residual** — 62 scripts audited, 7 residual gaps spun off (#256). Those seven are separate from and untouched by the three suites this learning documents: the suites covered the three #199 targets, and the residual set is what remained after they landed — all seven skill-local.

### Shared suite scaffolding (repo conventions these suites follow)

- `set -euo pipefail` with every intentionally-failing invocation in guard context (`rc=0; cmd || rc=$?` or `if !`) per `docs/standards/script-security-standards.md` §1 — an expected failure reaches `die()`, never a set -e abort.
- `ok()`/`die()` pass-fail counters, a final `Results:` line, exit 1 on any fail.
- `mktemp -d` + `trap 'rm -rf "$tmpdir"' EXIT` for the whole fixture tree; guarded `cd` (`cd "$repo" || exit 1`); stdin closed on every target invocation (`</dev/null`) so the script cannot block on a tty.
- stdout/stderr captured to files, so assertions can require emptiness (`! -s`) as well as content.
- JSON payloads validated by `python3 -I -c` with the file path as `sys.argv[1]`, wrapped in an `if` so a failing validator dies with its message instead of aborting (`assert_json`, `tests/scripts/test-context-gather.sh:85-92`).
- Exact key-set assertions (`set(d.keys()) == {...}`) — a new undocumented key fails loudly, which is precisely what surfaced #255.
- pytest side: `tmp_path` fixtures; an importlib `spec_from_file_location` bootstrap for hyphenated filenames (`locate-plan.py` is not a valid module name), mirroring `tests/scripts/test_extract_ktds.py` (`tests/scripts/test_locate_plan.py:48-64`); subprocess helpers returning `(stdout, stderr, rc)` tuples.

## Why This Matters

**Shims make CI-runnable suites out of environment-dependent scripts.** `gh` needs auth and `shellcheck` versions drift between machines; without shims the suites are flaky, skipped, or red for reasons unrelated to the code under test. The argv log converts the shim from a behavior fixture into an invocation-contract assertion at the same time — flags, paths, and invocation counts all become checkable facts.

**The post-filter emission rule is the difference between a shim and a broken one.** A raw-JSON `gh` shim fails every PR-state scenario, and because `has_open_pr` comes out `false` rather than erroring, the failure pattern invites "the script's comparison is wrong" — a misdiagnosis loop. Emitting what the script *consumes* (the post-`--jq` scalar) tests the real contract.

**Copy placement decides which branches exist to test.** A copy under `<tmp>/scripts/` guarantees the scanner finds it, so the zero-scripts branch is unreachable no matter what the scenario does — and worse, every "scan" scenario silently counts the copy, corrupting invocation-count assertions. `<tmp>/bin/` keeps `SCRIPT_DIR/..` semantics intact while leaving the scanned subtrees fully under fixture control.

**The bare-PATH 127 is misattributed on first sight.** It looks like the fixture is incomplete; the real cause is the parent shell's own lookup of `bash` under the prefix assignment. Pre-resolving the interpreter is a one-line fix, and recording it in a suite comment (`tests/scripts/test-run-shellcheck.sh:30-33`) saves the next author the same empirical detour.

**Characterization keeps tests-only PRs landable without cementing defects.** Asserting the documented contract cannot go green (#253's branch is unreachable — the suite would block its own landing), and skipping the scenario leaves the divergence invisible. Pinning observed behavior with a named issue and flip condition makes CI — not anyone's memory — the tripwire that forces the assertion to be revisited when a behavior-changing fix lands. For documentation-only fixes (like #255's docstring correction, where the runtime payload is already the de-facto contract), CI stays green and the assertion comment flip rides along manually in the fix PR.

**Location-complete, hit-classified audits produce a countable debt number.** Grep-based coverage said "covered" about scripts that only had smoke references, and the single-location scan missed entire suites under `tests/skills/` (#254). The three-location census produced an honest residual — 7 gaps across 62 scripts (#256) — that could be spun off as issues instead of lurking.

## When to Apply

- A repo script shells out to an external tool whose presence, auth, or version varies across machines (`gh`, `shellcheck`, `docker`, ...) → PATH-shim it for the invocation, emitting the **post-filter** form the script consumes, with argv logging and env-var-configured stdout/exit.
- A script anchors paths to its own location (`SCRIPT_DIR`/.. or `Path(__file__)`) → test a copy placed **outside every subtree the script scans** but inside the fabricated root it should anchor to; fabricate the anchored subtree and, when the script reads git state, `git init` + identity + one commit, running the copy with cwd inside. Run in place instead when the anchor resolves real-repo assets the script should use (companion helpers).
- A scenario must strip PATH to expose an availability/not-installed branch → resolve `bash` (and any pre-check externals, e.g. `dirname`) while PATH is intact, invoke the interpreter by absolute path, and put only those pre-check externals on the bare PATH.
- Documented contract and observed behavior diverge in a tests-only change → assert observed behavior, cite the issue at the assertion, state the flip condition.
- Counting behavioral coverage across a fleet → enumerate every suite location (here: `tests/scripts/`, `tests/skills/`, `tests/` root), classify each name hit, and treat smoke references and fixture-string mentions as non-evidence.
- Writing any new suite in this repo → adopt the shared scaffolding above (strict mode with guard context, counters, mktemp/trap, closed stdin, captured streams, exact key-set assertions).

## Examples

The `gh` shim — argv log, configurable scalar stdout, configurable exit (`tests/scripts/test-context-gather.sh:37-47`):

```bash
cat > "$shimdir/gh" <<'EOF'
#!/usr/bin/env bash
if [[ -n "${GH_SHIM_LOG:-}" ]]; then
    printf '%s\n' "$@" >> "$GH_SHIM_LOG"
fi
printf '%s\n' "${GH_SHIM_OUT:-OPEN}"
exit "${GH_SHIM_EXIT:-0}"
EOF
chmod +x "$shimdir/gh"
```

Why the shim emits the scalar, not raw JSON — the script's literal comparison (`scripts/context-gather.sh:83,87`):

```bash
pr_state=$(gh pr view --json state --jq '.state' 2>&1)
if [[ "$pr_state" == "OPEN" ]]; then
```

The harness invocation: shim first on PATH, shim config via env, closed stdin, rc captured in guard context, streams captured to files (`tests/scripts/test-context-gather.sh:76-79`):

```bash
CTX_RC=0
PATH="$shimdir:$PATH" GH_SHIM_LOG="$GH_LOG" \
    GH_SHIM_OUT="${CTX_SHIM_OUT:-OPEN}" GH_SHIM_EXIT="${CTX_SHIM_EXIT:-0}" \
    "$SCRIPT" </dev/null >"$CTX_OUT" 2>"$CTX_ERR" || CTX_RC=$?
```

Copy placement for the self-scanning script — `bin/` is outside `tests/`/`scripts/`/`skills/` but inside the anchored root (`tests/scripts/test-run-shellcheck.sh:68-71`):

```bash
make_tree() {
  mkdir -p "$1/bin"
  cp "$SRC_SCRIPT" "$1/bin/run-shellcheck.sh"
}
```

The full tmp-repo fixture for the `Path(__file__)`-anchored Python script — copy, plans dir, git init with branch and identity, one commit (`tests/scripts/test_locate_plan.py:82-109`, abbreviated):

```python
repo = tmp_path / "repo"
(repo / "scripts").mkdir(parents=True)
(repo / "docs" / "plans").mkdir(parents=True)
shutil.copy2(_SCRIPT, repo / "scripts" / "locate-plan.py")
# ... write plan files ...
subprocess.run(["git", "init", "-q", "-b", branch, str(repo)], ..., check=True)
subprocess.run(["git", "-C", str(repo), "config", "user.email", ...], ..., check=True)
subprocess.run(["git", "-C", str(repo), "add", "."], ..., check=True)
subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "fixture"], ..., check=True)
```

The bare-PATH scenario — interpreter pre-resolved (`child_bash=$(command -v bash)` at `:33`), bare PATH carrying only `dirname` (`tests/scripts/test-run-shellcheck.sh:190-197`):

```bash
ln -s "$(command -v dirname)" "$nobin/dirname"
PATH="$nobin" "$child_bash" "$tree4/bin/run-shellcheck.sh" </dev/null \
    >"$out_file" 2>"$err_file" || rc=$?
# Then: exit 1, stdout has "ERROR: shellcheck is not installed."
```

Characterization of the unreachable branch — observed triple asserted, issue named, flip condition stated (`tests/scripts/test-context-gather.sh:411-417,430-435`):

```bash
# CHARACTERIZATION (KTD4, defect issue #253): when the gh shim exits 1, the
# command substitution ... fails under the script's `set -euo pipefail`, so the
# script ABORTS with exit 1 and empty stdout/stderr — it never reaches its
# documented `has_open_pr_error` branch. ... when issue #253 is fixed, this
# assertion flips to the documented contract (`has_open_pr_error: true`, exit 0).
if [[ $CTX_RC -eq 1 && ! -s "$CTX_OUT" && ! -s "$CTX_ERR" ]]; then
```

Exact key-set assertion pinning the undocumented ambiguous payload (`tests/scripts/test_locate_plan.py:267-273`):

```python
assert set(payload.keys()) == {"path", "status", "candidates"}   # docstring says path/error only (#255)
assert payload["path"] == ""
assert payload["status"] == "ambiguous"
```

## Related

- [Compliance gate scope classification and enforcement wiring](../tooling-decisions/compliance-gate-scope-classification.md) — direct precursor: "gate greps; suites assert behavior" is the principle behind this doc's audit rule; the fleet `--help` smoke suite is the layer these behavioral suites complement; also documents the naming rules, runner discovery, and shellcheck 0.10.0 pinning the new suites rely on
- [Automatic test dispatch](../conventions/automatic-test-dispatch.md) — testing-conventions neighbor; its `detect-coverage-gaps.sh` backstop is now known blind to `tests/skills/` (#254), which the three-location audit methodology here addresses
- [Claude Code plugin script path resolution](../tooling-decisions/claude-code-plugin-script-path-resolution.md) — same trap family as the bare-PATH interpreter lesson; `$SCRIPT_DIR`-relative self-anchoring is its documented exception tier, and the copy-placement technique targets exactly those scripts
- [KTD grammar legacy shapes and fence boundary data loss](../logic-errors/ktd-grammar-legacy-shapes-fence-boundary-data-loss.md) — bug-track precedent for characterization-with-issue-citation on documented-contract divergence
- [Retiring a verification scheme: supersession banners plus sanctioned residue](../conventions/scheme-retirement-supersession-banner-sanctioned-residue.md) — complementary drift-handling pattern: supersession banners handle ruled retirement; characterization handles observed divergence with a filed defect
- Issues [#247](https://github.com/Taegost/taegosts-skills/issues/247) (epic), [#199](https://github.com/Taegost/taegosts-skills/issues/199) / [#185](https://github.com/Taegost/taegosts-skills/issues/185) (the test-debt this closes), [#253](https://github.com/Taegost/taegosts-skills/issues/253) / [#255](https://github.com/Taegost/taegosts-skills/issues/255) (characterized defects), [#254](https://github.com/Taegost/taegosts-skills/issues/254) / [#256](https://github.com/Taegost/taegosts-skills/issues/256) (detector blind spot and residual gaps)
