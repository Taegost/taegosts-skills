#!/usr/bin/env bash
# Test: scripts/context-gather.sh
#
# Behavioral coverage of the JSON contract (plan U1, issue #247).
#
# Determinism (KTD2): every scenario builds a throwaway git repo under
# mktemp dirs and invokes the real script by absolute path with that repo
# as cwd and stdin closed. PR-state determinism comes from a PATH-shimmed
# `gh` that (a) logs its argv to $GH_SHIM_LOG one arg per line, (b) prints
# $GH_SHIM_OUT (default OPEN), (c) exits $GH_SHIM_EXIT (default 0). The
# shim emits the post-jq scalar, not raw JSON (U1.D1): the script runs
# `gh pr view --json state --jq '.state'` and compares the captured
# output literally to OPEN.
#
# Strict mode per docs/standards/script-security-standards.md section 1
# (U1.D2): set -euo pipefail; intentionally-failing invocations are
# wrapped in `if !` or `rc=0; cmd || rc=$?` guard context.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)" || exit 1
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)" || exit 1
SCRIPT="$REPO_ROOT/scripts/context-gather.sh"

pass=0
fail=0
ok() { pass=$((pass + 1)); echo "  PASS: $1"; }
die() { fail=$((fail + 1)); echo "  FAIL: $1"; }

echo "=== test-context-gather.sh ==="

tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

# --- gh shim (KTD2) --------------------------------------------------------
shimdir="$tmpdir/shim"
mkdir "$shimdir"
cat > "$shimdir/gh" <<'EOF'
#!/usr/bin/env bash
# Deterministic stand-in for `gh pr view --json state --jq '.state'`.
# Emits the post-jq scalar directly (U1.D1) and logs argv for assertions.
if [[ -n "${GH_SHIM_LOG:-}" ]]; then
    printf '%s\n' "$@" >> "$GH_SHIM_LOG"
fi
printf '%s\n' "${GH_SHIM_OUT:-OPEN}"
exit "${GH_SHIM_EXIT:-0}"
EOF
chmod +x "$shimdir/gh"

# make_repo <dir>: throwaway repo on branch main with a local identity.
make_repo() {
    mkdir -p "$1"
    git -C "$1" init -q -b main
    git -C "$1" config user.email "test@test.com"
    git -C "$1" config user.name "Test"
}

# commit_file <repo> <path> <subject>
commit_file() {
    git -C "$1" add "$2"
    git -C "$1" commit -q -m "$3"
}

# run_ctx <repo-dir>: invoke the script under test from <repo-dir> with the
# gh shim on PATH and stdin closed. Set CTX_SHIM_OUT / CTX_SHIM_EXIT before
# calling to override shim behavior (defaults OPEN / 0).
# Globals set: CTX_RC, CTX_OUT, CTX_ERR, GH_LOG.
run_ctx() {
    local repo="$1"
    GH_LOG="$tmpdir/gh-shim.log"
    CTX_OUT="$tmpdir/ctx-stdout.json"
    CTX_ERR="$tmpdir/ctx-stderr.txt"
    : > "$GH_LOG"
    : > "$CTX_OUT"
    : > "$CTX_ERR"
    cd "$repo" || exit 1
    CTX_RC=0
    PATH="$shimdir:$PATH" GH_SHIM_LOG="$GH_LOG" \
        GH_SHIM_OUT="${CTX_SHIM_OUT:-OPEN}" GH_SHIM_EXIT="${CTX_SHIM_EXIT:-0}" \
        "$SCRIPT" </dev/null >"$CTX_OUT" 2>"$CTX_ERR" || CTX_RC=$?
}

# assert_json <label> <python-code>: validate the captured stdout JSON.
# The code receives the JSON file path as sys.argv[1]; exit 0 = pass.
# Guarded so a failed assertion reaches die(), not the set -e abort.
assert_json() {
    local label="$1" code="$2" vout
    if vout=$(python3 -I -c "$code" "$CTX_OUT" 2>&1); then
        ok "$label"
    else
        die "$label (validator: $vout)"
    fi
}

# --- Scenario 1: happy path — clean repo, open PR --------------------------
echo ""
echo "--- Scenario 1: happy path — clean repo on a named branch, shim OPEN ---"

# Given: a clean throwaway repo on branch feature-x with one commit
repo1="$tmpdir/s1"
make_repo "$repo1"
echo "# readme" > "$repo1/README.md"
commit_file "$repo1" "README.md" "initial"
git -C "$repo1" checkout -q -b feature-x

# When: context-gather runs with the gh shim reporting OPEN
run_ctx "$repo1"

# Then: exit 0
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 on clean repo with open PR"
else
  die "exit 0 on clean repo with open PR (rc=$CTX_RC, stderr: $(head -c 200 "$CTX_ERR"))"
fi

# Then: JSON contract — exact key set and happy-path values
# (key enumeration includes unpushed_count per U1.D3)
assert_json "happy-path JSON contract (exact keys, branch, dirty, PR flags)" '
import json, sys
d = json.load(open(sys.argv[1]))
expected_keys = {"current_branch", "default_branch", "recent_commits", "working_tree",
                 "unpushed_count", "is_dirty", "has_open_pr", "has_open_pr_error"}
assert set(d.keys()) == expected_keys, f"key set mismatch: {sorted(d.keys())}"
assert d["current_branch"] == "feature-x", d["current_branch"]
assert d["default_branch"] == "main", d["default_branch"]  # no origin -> fallback
commits = d["recent_commits"]
assert isinstance(commits, list) and len(commits) == 1, commits
entry = commits[0]
assert set(entry.keys()) == {"hash", "subject"}, entry
assert isinstance(entry["hash"], str) and entry["hash"], entry
assert entry["subject"] == "initial", entry
wt = d["working_tree"]
assert wt == {"staged": [], "modified": [], "untracked": []}, wt
assert d["is_dirty"] is False, d["is_dirty"]
assert d["unpushed_count"] == 1, d["unpushed_count"]  # fallback: total commits
assert d["has_open_pr"] is True, d["has_open_pr"]
assert d["has_open_pr_error"] is False, d["has_open_pr_error"]
'

# Then: the shim recorded the PR-state query — all six args, so a query
# that drops `--jq .state` (returning JSON instead of the scalar the
# script compares literally) fails this check (PR #252 review finding)
readarray -t shim_args < "$GH_LOG"
if [[ ${#shim_args[@]} -ge 6 && "${shim_args[0]}" == "pr" && "${shim_args[1]}" == "view" \
        && "${shim_args[2]}" == "--json" && "${shim_args[3]}" == "state" \
        && "${shim_args[4]}" == "--jq" && "${shim_args[5]}" == ".state" ]]; then
  ok "gh query recorded: pr view --json state --jq .state"
else
  die "gh query recorded: pr view --json state --jq .state (got: ${shim_args[*]-<none>})"
fi

# --- Scenario 2: happy path — staged, modified, untracked -------------------
echo ""
echo "--- Scenario 2: happy path — staged, modified, untracked files ---"

# Given: a repo with one staged file, one committed-then-edited file,
# and one untracked file
repo2="$tmpdir/s2"
make_repo "$repo2"
echo "base" > "$repo2/README.md"
commit_file "$repo2" "README.md" "initial"
echo "v1" > "$repo2/modified.txt"
commit_file "$repo2" "modified.txt" "add modified"  # committed before staging, so this commit is clean
echo "staged-content" > "$repo2/staged.txt"
git -C "$repo2" add staged.txt
echo "v2" >> "$repo2/modified.txt"
echo "untracked-content" > "$repo2/untracked.txt"

# When: context-gather runs
run_ctx "$repo2"

# Then: exit 0
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 with dirty tree"
else
  die "exit 0 with dirty tree (rc=$CTX_RC)"
fi

# Then: each path lands in its own array; is_dirty true
assert_json "staged/modified/untracked classify into their arrays; is_dirty true" '
import json, sys
d = json.load(open(sys.argv[1]))
wt = d["working_tree"]
assert wt["staged"] == ["staged.txt"], wt["staged"]
assert wt["modified"] == ["modified.txt"], wt["modified"]
assert wt["untracked"] == ["untracked.txt"], wt["untracked"]
assert d["is_dirty"] is True, d["is_dirty"]
'

# --- Scenario 3: happy path — PR not open (MERGED) --------------------------
echo ""
echo "--- Scenario 3: happy path — shim emits MERGED ---"

# Given: a clean repo on main with the gh shim reporting MERGED
repo3="$tmpdir/s3"
make_repo "$repo3"
echo "base" > "$repo3/README.md"
commit_file "$repo3" "README.md" "initial"
CTX_SHIM_OUT="MERGED"

# When: context-gather runs
run_ctx "$repo3"
CTX_SHIM_OUT="OPEN"

# Then: exit 0; PR present but not open, and no error flag
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 with MERGED PR state"
else
  die "exit 0 with MERGED PR state (rc=$CTX_RC)"
fi
assert_json "MERGED PR state: has_open_pr false, has_open_pr_error false" '
import json, sys
d = json.load(open(sys.argv[1]))
assert d["has_open_pr"] is False, d["has_open_pr"]
assert d["has_open_pr_error"] is False, d["has_open_pr_error"]
'

# --- Scenario 4: edge — staged rename ---------------------------------------
echo ""
echo "--- Scenario 4: edge — staged rename (R porcelain) ---"

# Given: a repo where a committed file was moved with git mv (staged rename)
repo4="$tmpdir/s4"
make_repo "$repo4"
echo "rename-me" > "$repo4/old.txt"
commit_file "$repo4" "old.txt" "add old.txt"
git -C "$repo4" mv old.txt new.txt

# When: context-gather runs
run_ctx "$repo4"

# Then: exit 0
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 with staged rename"
else
  die "exit 0 with staged rename (rc=$CTX_RC)"
fi

# Then: staged holds exactly the NEW path — not duplicated as add+delete
assert_json "staged rename lands as new path only, no add/delete duplication" '
import json, sys
d = json.load(open(sys.argv[1]))
wt = d["working_tree"]
assert wt["staged"] == ["new.txt"], wt["staged"]
assert len(wt["staged"]) == 1, wt["staged"]
assert wt["modified"] == [], wt["modified"]
assert wt["untracked"] == [], wt["untracked"]
assert d["is_dirty"] is True, d["is_dirty"]
'

# --- Scenario 5: edge — detached HEAD ---------------------------------------
echo ""
echo "--- Scenario 5: edge — detached HEAD ---"

# Given: a repo checked out at a detached HEAD
repo5="$tmpdir/s5"
make_repo "$repo5"
echo "base" > "$repo5/README.md"
commit_file "$repo5" "README.md" "initial"
git -C "$repo5" checkout -q --detach

# When: context-gather runs
run_ctx "$repo5"

# Then: exit 0
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 on detached HEAD"
else
  die "exit 0 on detached HEAD (rc=$CTX_RC)"
fi

# Then: current_branch is JSON null (branch name empty)
assert_json "detached HEAD: current_branch is JSON null" '
import json, sys
d = json.load(open(sys.argv[1]))
assert d["current_branch"] is None, d["current_branch"]
'

# Then: gh is NOT invoked when the branch name is empty
if [[ ! -s "$GH_LOG" ]]; then
  ok "gh not invoked on detached HEAD"
else
  die "gh not invoked on detached HEAD (shim log: $(head -c 120 "$GH_LOG"))"
fi

# --- Scenario 6: edge — upstream set (U1.D3) --------------------------------
echo ""
echo "--- Scenario 6: edge — upstream set, two commits ahead ---"

# Given: a repo whose main is pushed to a bare origin, then two more commits
repo6="$tmpdir/s6"
remote6="$tmpdir/s6-origin.git"
make_repo "$repo6"
git init -q --bare "$remote6"
echo "base" > "$repo6/README.md"
commit_file "$repo6" "README.md" "initial"
git -C "$repo6" remote add origin "$remote6"
git -C "$repo6" push -q -u origin main
echo "second" > "$repo6/second.txt"
commit_file "$repo6" "second.txt" "second"
echo "third" > "$repo6/third.txt"
commit_file "$repo6" "third.txt" "third"

# When: context-gather runs
run_ctx "$repo6"

# Then: exit 0; unpushed_count is 2 — the @{upstream}..HEAD count,
# distinct from the no-upstream fallback (total commits would be 3)
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 with upstream set"
else
  die "exit 0 with upstream set (rc=$CTX_RC)"
fi
assert_json "upstream set: unpushed_count is 2 (@{upstream}..HEAD path, U1.D3)" '
import json, sys
d = json.load(open(sys.argv[1]))
assert d["unpushed_count"] == 2, d["unpushed_count"]
assert d["current_branch"] == "main", d["current_branch"]
'
# Addition beyond the plan scenario text (flagged): git-default-branch.sh
# succeeds with empty stdout (it sets DEFAULT_BRANCH internally, which this
# suite does not export into the child env), so default_branch_raw is empty
# after the origin/ strip no-ops and the -z fallback fires — this pins the
# empty-output fallback (context-gather.sh:55-57 -> "main"), not the strip.
assert_json "default_branch falls back to main on empty helper output (addition)" '
import json, sys
d = json.load(open(sys.argv[1]))
assert d["default_branch"] == "main", d["default_branch"]
'

# --- Scenario 7: edge — no upstream fallback ---------------------------------
echo ""
echo "--- Scenario 7: edge — branch with no upstream ---"

# Given: a repo with three commits and no remote/upstream
repo7="$tmpdir/s7"
make_repo "$repo7"
echo "one" > "$repo7/one.txt"
commit_file "$repo7" "one.txt" "one"
echo "two" > "$repo7/two.txt"
commit_file "$repo7" "two.txt" "two"
echo "three" > "$repo7/three.txt"
commit_file "$repo7" "three.txt" "three"

# When: context-gather runs
run_ctx "$repo7"

# Then: exit 0; unpushed_count falls back to the TOTAL commit count
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 with no upstream"
else
  die "exit 0 with no upstream (rc=$CTX_RC)"
fi
assert_json "no upstream: unpushed_count falls back to total commit count (3)" '
import json, sys
d = json.load(open(sys.argv[1]))
assert d["unpushed_count"] == 3, d["unpushed_count"]
'

# --- Scenario 8: edge — recent_commits caps at ten ---------------------------
echo ""
echo "--- Scenario 8: edge — twelve commits cap recent_commits at ten ---"

# Given: a repo with twelve commits
repo8="$tmpdir/s8"
make_repo "$repo8"
for i in $(seq 1 12); do
  echo "content $i" > "$repo8/file$i.txt"
  commit_file "$repo8" "file$i.txt" "commit $i"
done

# When: context-gather runs
run_ctx "$repo8"

# Then: exit 0
if [[ $CTX_RC -eq 0 ]]; then
  ok "exit 0 with twelve commits"
else
  die "exit 0 with twelve commits (rc=$CTX_RC)"
fi

# Then: recent_commits holds exactly ten entries, newest first
assert_json "recent_commits caps at exactly 10 entries, newest first" '
import json, sys
d = json.load(open(sys.argv[1]))
commits = d["recent_commits"]
assert len(commits) == 10, len(commits)
assert commits[0]["subject"] == "commit 12", commits[0]
assert commits[9]["subject"] == "commit 3", commits[9]
'

# --- Scenario 9: error — cwd outside any git repo ----------------------------
echo ""
echo "--- Scenario 9: error — cwd outside any git repository ---"

# Given: a plain empty directory (not a repo)
nonrepo="$tmpdir/s9-nonrepo"
mkdir -p "$nonrepo"

# When: context-gather runs from that directory
run_ctx "$nonrepo"

# Then: exit 1, stderr carries the structured error, stdout stays empty
if [[ $CTX_RC -eq 1 ]] && grep -qF '{"error": "not a git repository"}' "$CTX_ERR" \
    && [[ ! -s "$CTX_OUT" ]]; then
  ok "outside repo: exit 1, stderr has not-a-git-repository error"
else
  die "outside repo: exit 1, stderr has not-a-git-repository error (rc=$CTX_RC, stderr: $(head -c 200 "$CTX_ERR"))"
fi

# --- Scenario 10: error characterization (KTD4, issue #253) ------------------
echo ""
echo "--- Scenario 10: error characterization — gh shim exits 1 ---"

# CHARACTERIZATION (KTD4, defect issue #253): when the gh shim exits 1, the
# command substitution in `pr_state=$(gh pr view --json state --jq '.state'
# 2>&1)` fails under the script's `set -euo pipefail`, so the script ABORTS
# with exit 1 and empty stdout/stderr — it never reaches its documented
# `has_open_pr_error` branch. This asserts the observed behavior; when
# issue #253 is fixed, this assertion flips to the documented contract
# (`has_open_pr_error: true`, exit 0).
repo10="$tmpdir/s10"
make_repo "$repo10"
echo "base" > "$repo10/README.md"
commit_file "$repo10" "README.md" "initial"

# Given: a repo on a branch whose gh query fails (exit 1)
CTX_SHIM_EXIT=1

# When: context-gather runs
run_ctx "$repo10"
CTX_SHIM_EXIT=0

# Then: exit 1 with empty stdout and empty stderr (observed behavior)
if [[ $CTX_RC -eq 1 && ! -s "$CTX_OUT" && ! -s "$CTX_ERR" ]]; then
  ok "gh failure aborts: exit 1, empty stdout and stderr (characterization, #253)"
else
  die "gh failure aborts: exit 1, empty stdout and stderr (characterization, #253) (rc=$CTX_RC, out: $(head -c 120 "$CTX_OUT"), err: $(head -c 120 "$CTX_ERR"))"
fi

# --- Scenario 11: side effect — no files created in invocation cwd ----------
echo ""
echo "--- Scenario 11: side effect — invocation cwd gains no files ---"

# Given: a scratch repo and a snapshot of its full file listing
repo11="$tmpdir/s11"
make_repo "$repo11"
echo "base" > "$repo11/README.md"
commit_file "$repo11" "README.md" "initial"
before=$(cd "$repo11" && find . -mindepth 1 | sort) || exit 1

# When: context-gather runs (happy path — shim OPEN, exit 0)
run_ctx "$repo11"
after=$(cd "$repo11" && find . -mindepth 1 | sort) || exit 1

# Then: the run took the happy path and left the cwd file listing unchanged
if [[ $CTX_RC -eq 0 && -s "$GH_LOG" ]]; then
  if [[ "$before" == "$after" ]]; then
    ok "no files created in the invocation cwd"
  else
    diffout=$(diff <(printf '%s\n' "$before") <(printf '%s\n' "$after") | head -10 || true)
    die "no files created in the invocation cwd (listing diff: $diffout)"
  fi
else
  die "happy-path precondition for side-effect scenario (rc=$CTX_RC)"
fi

echo ""
echo "Results: $pass passed, $fail failed"
if [[ $fail -eq 0 ]]; then
  exit 0
else
  exit 1
fi
