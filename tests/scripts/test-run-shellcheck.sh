#!/usr/bin/env bash
# Test: scripts/run-shellcheck.sh
#
# Exercises run-shellcheck.sh exit-code mapping and report output against a
# PATH-shimmed shellcheck (KTD2 — PATH shims and throwaway fixtures; the real
# binary is never invoked). Each scenario copies the script under test
# into a throwaway tree at <tree>/bin/run-shellcheck.sh: bin/ sits outside the
# scanned subtrees (tests/, scripts/, skills/) so the copy is never
# self-discovered (U3.D1), while SCRIPT_DIR/.. still resolves the tree root.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SRC_SCRIPT="$REPO_ROOT/scripts/run-shellcheck.sh"

pass=0
fail=0
ok() { pass=$((pass + 1)); echo "  PASS: $1"; }
die() { fail=$((fail + 1)); echo "  FAIL: $1"; }

echo "=== test-run-shellcheck.sh ==="

tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

shimdir="$tmpdir/shims"
shimlog="$tmpdir/shim.log"
out_file="$tmpdir/stdout.txt"
err_file="$tmpdir/stderr.txt"
# Absolute interpreter path resolved by this suite's PATH: a `PATH=` prefix
# assignment also affects the parent's own command lookup, so the bare-PATH
# scenario (Scenario 4) must invoke bash by absolute path.
child_bash=$(command -v bash)

# Given: a PATH shim for shellcheck that appends each argument one per line to
# $SHIM_LOG and exits 1 when any argument contains the substring in
# $SHIM_FAIL_ON (unset or empty = never fail)
mkdir -p "$shimdir"
cat >"$shimdir/shellcheck" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
for arg in "$@"; do
  printf '%s\n' "$arg" >>"$SHIM_LOG"
done
if [[ -n "${SHIM_FAIL_ON:-}" ]]; then
  for arg in "$@"; do
    if [[ "$arg" == *"$SHIM_FAIL_ON"* ]]; then
      exit 1
    fi
  done
fi
exit 0
EOF
chmod +x "$shimdir/shellcheck"

# Given: the script under test exists in the repo
if [[ -f "$SRC_SCRIPT" ]]; then
  ok "script under test found"
else
  die "script under test missing: $SRC_SCRIPT"
  echo ""
  echo "Results: $pass passed, $fail failed"
  exit 1
fi

# make_tree <root> — throwaway tree with the copied script under <root>/bin/
# (outside the scanned subtrees, per U3.D1)
make_tree() {
  mkdir -p "$1/bin"
  cp "$SRC_SCRIPT" "$1/bin/run-shellcheck.sh"
}

# fab_script <path> — fabricate a shell script for the scan to discover
fab_script() {
  mkdir -p "$(dirname "$1")"
  printf '#!/usr/bin/env bash\necho fixture\n' >"$1"
}

# run_target <tree-root> <shim-fail-substring> — run the copied script with the
# shim first on PATH and stdin closed; captures stdout/stderr to
# $out_file/$err_file and the exit code to $rc. Empty fail-substring = the
# shim never fails.
run_target() {
  : >"$shimlog"
  rc=0
  SHIM_LOG="$shimlog" SHIM_FAIL_ON="$2" PATH="$shimdir:$PATH" \
    bash "$1/bin/run-shellcheck.sh" </dev/null >"$out_file" 2>"$err_file" || rc=$?
}

# expect_rc <description> <expected-rc>
expect_rc() {
  if [[ "$rc" -eq "$2" ]]; then
    ok "$1"
  else
    die "$1 (rc=$rc, expected $2)"
  fi
}

# expect_line <description> <exact expected stdout line>
expect_line() {
  if grep -Fxq -- "$2" "$out_file"; then
    ok "$1"
  else
    die "$1 (missing line: $2; stdout: $(tr '\n' '|' <"$out_file"))"
  fi
}

# expect_no_line <description> <exact line that must not appear on stdout>
expect_no_line() {
  if grep -Fxq -- "$2" "$out_file"; then
    die "$1 (unexpected line: $2)"
  else
    ok "$1"
  fi
}

# expect_logged <description> <exact expected shim-log line>
expect_logged() {
  if grep -Fxq -- "$2" "$shimlog"; then
    ok "$1"
  else
    die "$1 (missing in shim log: $2)"
  fi
}

# --- Scenario 1: happy path — all scripts pass ---
# Given: a tree with shell scripts under tests/, scripts/, and skills/ts-x/scripts/
tree1="$tmpdir/tree1"
make_tree "$tree1"
fab_script "$tree1/tests/a.sh"
fab_script "$tree1/scripts/b.sh"
fab_script "$tree1/skills/ts-x/scripts/c.sh"
# When: run-shellcheck runs with a shim that never fails
run_target "$tree1" ""
# Then: exit 0, per-script PASS lines with root-relative paths, all-pass summary
expect_rc "s1: exit 0 when every script passes" 0
expect_line "s1: PASS line for tests/a.sh (root-relative)" "PASS: tests/a.sh"
expect_line "s1: PASS line for scripts/b.sh (root-relative)" "PASS: scripts/b.sh"
expect_line "s1: PASS line for skills/ts-x/scripts/c.sh (root-relative)" "PASS: skills/ts-x/scripts/c.sh"
expect_line "s1: all-pass summary printed" "All scripts pass shellcheck."

# --- Scenario 2: happy path — invocation contract ---
# Given: an identical fabricated tree with a fresh shim log
tree2="$tmpdir/tree2"
make_tree "$tree2"
fab_script "$tree2/tests/a.sh"
fab_script "$tree2/scripts/b.sh"
fab_script "$tree2/skills/ts-x/scripts/c.sh"
# When: run-shellcheck runs against the shim
run_target "$tree2" ""
# Then: the shim saw -x -P SCRIPTDIR plus each discovered path, one invocation
#       per discovered script (4 logged args x 3 scripts = 12 lines)
expect_rc "s2: exit 0 (precondition for log assertions)" 0
expect_logged "s2: shim saw -x flag" "-x"
expect_logged "s2: shim saw -P flag" "-P"
expect_logged "s2: shim saw SCRIPTDIR arg" "SCRIPTDIR"
expect_logged "s2: shim saw tests/a.sh path" "$tree2/tests/a.sh"
expect_logged "s2: shim saw scripts/b.sh path" "$tree2/scripts/b.sh"
expect_logged "s2: shim saw skills/ts-x/scripts/c.sh path" "$tree2/skills/ts-x/scripts/c.sh"
lines=$(wc -l <"$shimlog")
if [[ "$lines" -eq 12 ]]; then
  ok "s2: one shim invocation per discovered script (12 logged args)"
else
  die "s2: one shim invocation per discovered script (expected 12 logged args, got $lines)"
fi

# --- Scenario 3: error path — shellcheck fails on one script ---
# Given: an identical fabricated tree with the shim set to fail on b.sh
tree3="$tmpdir/tree3"
make_tree "$tree3"
fab_script "$tree3/tests/a.sh"
fab_script "$tree3/scripts/b.sh"
fab_script "$tree3/skills/ts-x/scripts/c.sh"
# When: run-shellcheck runs with SHIM_FAIL_ON=b.sh
run_target "$tree3" "b.sh"
# Then: exit 2, FAIL line for the failing script only, PASS lines for the rest,
#       issue-count summary, and no all-pass summary
expect_rc "s3: exit 2 when shellcheck reports issues" 2
expect_line "s3: FAIL line for scripts/b.sh" "FAIL: scripts/b.sh"
expect_line "s3: PASS line kept for tests/a.sh" "PASS: tests/a.sh"
expect_line "s3: PASS line kept for skills/ts-x/scripts/c.sh" "PASS: skills/ts-x/scripts/c.sh"
expect_line "s3: issue-count summary printed" "1 script(s) have shellcheck issues."
expect_no_line "s3: no all-pass summary on failure" "All scripts pass shellcheck."

# --- Scenario 4: error path — shellcheck missing from PATH ---
# Given: a PATH holding only a symlink to dirname (the sole external command
#        the script needs before its shellcheck availability check)
tree4="$tmpdir/tree4"
make_tree "$tree4"
nobin="$tmpdir/nobin"
mkdir -p "$nobin"
ln -s "$(command -v dirname)" "$nobin/dirname"
# When: the copied script runs with that bare PATH as the child's environment
#       (bash itself is invoked by absolute path, since a `PATH=` prefix would
#       otherwise break the parent's lookup of the interpreter)
rc=0
PATH="$nobin" "$child_bash" "$tree4/bin/run-shellcheck.sh" </dev/null >"$out_file" 2>"$err_file" || rc=$?
# Then: exit 1 with the not-installed error on stdout
expect_rc "s4: exit 1 when shellcheck is missing" 1
expect_line "s4: not-installed error printed" "ERROR: shellcheck is not installed."

# --- Scenario 5: edge — no shell scripts in the scanned subtrees ---
# Given: a tree whose scanned subtrees (tests/, scripts/, skills/) do not exist
tree5="$tmpdir/tree5"
make_tree "$tree5"
# When: run-shellcheck runs (find errors on the missing dirs are suppressed)
run_target "$tree5" ""
# Then: exit 0 with the no-scripts message
expect_rc "s5: exit 0 with no shell scripts" 0
expect_line "s5: no-scripts message printed" "No shell scripts found."

# --- Scenario 6: side effect — no files created in the invocation cwd ---
# Given: a scratch cwd and a populated tree in happy configuration
tree6="$tmpdir/tree6"
make_tree "$tree6"
fab_script "$tree6/tests/a.sh"
fab_script "$tree6/scripts/b.sh"
fab_script "$tree6/skills/ts-x/scripts/c.sh"
scratch="$tmpdir/scratch-cwd"
mkdir -p "$scratch"
start_dir=$(pwd)
cd "$scratch" || exit 1
# When: run-shellcheck runs from the scratch cwd
run_target "$tree6" ""
files_after=$(ls -A)
cd "$start_dir" || exit 1
# Then: exit 0 and the scratch cwd gained no files
expect_rc "s6: exit 0 (precondition for cwd check)" 0
if [[ -z "$files_after" ]]; then
  ok "s6: no files created in invocation cwd"
else
  die "s6: no files created in invocation cwd (found: $files_after)"
fi

echo ""
echo "Results: $pass passed, $fail failed"
if [[ $fail -eq 0 ]]; then
  exit 0
else
  exit 1
fi
