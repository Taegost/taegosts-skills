#!/usr/bin/env bash
# test-build-pr-body.sh -- tests for build-pr-body.sh
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SCRIPT="$REPO_ROOT/scripts/build-pr-body.sh"

pass=0
fail=0
ok() { pass=$((pass + 1)); echo "  PASS: $1"; }
die() { fail=$((fail + 1)); echo "  FAIL: $1"; }

tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

echo "=== test-build-pr-body.sh ==="

# --help flag works
output=$("$SCRIPT" --help 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] && echo "$output" | grep -q "Usage"; then
  ok "--help flag works"
else
  die "--help flag (rc=$rc)"
fi

# -h flag works
output=$("$SCRIPT" -h 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] && echo "$output" | grep -q "Usage"; then
  ok "-h flag works"
else
  die "-h flag (rc=$rc)"
fi

# No arguments exits 1
output=$("$SCRIPT" 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 1 ]] && echo "$output" | grep -q "required"; then
  ok "no arguments exits 1"
else
  die "no arguments (rc=$rc, output=$output)"
fi

# Missing --plan-path exits 1
output=$("$SCRIPT" --pr-number 123 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 1 ]] && echo "$output" | grep -q "plan-path"; then
  ok "missing --plan-path exits 1"
else
  die "missing --plan-path (rc=$rc, output=$output)"
fi

# Missing --pr-number exits 1
echo "test" > "$tmpdir/plan.md"
output=$("$SCRIPT" --plan-path "$tmpdir/plan.md" 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 1 ]] && echo "$output" | grep -q "pr-number"; then
  ok "missing --pr-number exits 1"
else
  die "missing --pr-number (rc=$rc, output=$output)"
fi

# Non-existent plan file exits 1
output=$("$SCRIPT" --plan-path "/nonexistent/plan.md" --pr-number 123 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 1 ]] && echo "$output" | grep -q "not found"; then
  ok "non-existent plan file exits 1"
else
  die "non-existent plan file (rc=$rc, output=$output)"
fi

# Non-numeric PR number exits 1
output=$("$SCRIPT" --plan-path "$tmpdir/plan.md" --pr-number "abc" 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 1 ]] && echo "$output" | grep -q "number"; then
  ok "non-numeric PR number exits 1"
else
  die "non-numeric PR number (rc=$rc, output=$output)"
fi

# Unknown argument exits 1
output=$("$SCRIPT" --plan-path "$tmpdir/plan.md" --pr-number 123 --bogus 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 1 ]]; then
  ok "unknown argument exits 1"
else
  die "unknown argument (rc=$rc, output=$output)"
fi

# Valid plan with frontmatter produces output
cat > "$tmpdir/plan.md" <<'PLANEOF'
---
title: "feat: Test Plan"
type: feat
date: 2026-07-07
---

# feat: Test Plan

## Summary

This is a test plan for validating the PR body builder.

## Requirements

- W2-R1. First requirement description
- W2-R2. Second requirement description
- W2-R3. Third requirement description

## Key Technical Decisions

### KTD1. First decision

Description of first decision.

### KTD2. Second decision

Description of second decision.
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/plan.md" --pr-number 456 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]]; then
  if echo "$output" | grep -q "Test Plan" && echo "$output" | grep -q "W2-R1" \
    && echo "$output" | grep -qF -- "- **KTD1**: First decision" \
    && echo "$output" | grep -qF -- "- **KTD2**: Second decision" \
    && ! echo "$output" | grep -q "Description of first decision"; then
    ok "valid plan produces formatted output"
  else
    die "valid plan output missing expected content (output=$output)"
  fi
else
  die "valid plan (rc=$rc, output=$output)"
fi

# KTD heading inside a fenced code block is not collected; section continues after the fence
cat > "$tmpdir/ktd-fence.md" <<'PLANEOF'
# Fence Plan

## Summary

Fence handling test.

## Key Technical Decisions

### KTD1. First decision

Body text with a fenced example:

```markdown
### KTD9. example
```

### KTD2. Second decision
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/ktd-fence.md" --pr-number 101 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] \
  && echo "$output" | grep -qF -- "- **KTD1**: First decision" \
  && echo "$output" | grep -qF -- "- **KTD2**: Second decision" \
  && ! echo "$output" | grep -q "KTD9"; then
  ok "KTD heading inside fenced code block is not collected"
else
  die "KTD fence handling (rc=$rc, output=$output)"
fi

# D-entry H4 heading inside the KTD section is not collected as a KTD
cat > "$tmpdir/ktd-dentry.md" <<'PLANEOF'
# D Entry Plan

## Summary

D-entry handling test.

## Key Technical Decisions

### KTD1. Chosen approach

The chosen approach description.

#### KTD1.D1. Rejected alternative

Why it was rejected.
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/ktd-dentry.md" --pr-number 102 2>&1) && rc=0 || rc=$?
ktd_count=$(echo "$output" | grep -cF -- "- **KTD" || true)
if [[ $rc -eq 0 && $ktd_count -eq 1 ]] \
  && echo "$output" | grep -qF -- "- **KTD1**: Chosen approach" \
  && ! echo "$output" | grep -q "KTD1.D1"; then
  ok "D-entry H4 heading is not collected as a KTD"
else
  die "KTD D-entry handling (rc=$rc, count=$ktd_count, output=$output)"
fi

# Multi-digit KTD IDs collect correctly
cat > "$tmpdir/ktd-multidigit.md" <<'PLANEOF'
# Multi Digit Plan

## Summary

Multi-digit ID test.

## Key Technical Decisions

### KTD9. Ninth decision

Ninth body.

### KTD10. Tenth decision

Tenth body.

### KTD11. Eleventh decision

Eleventh body.
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/ktd-multidigit.md" --pr-number 103 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] \
  && echo "$output" | grep -qF -- "- **KTD9**: Ninth decision" \
  && echo "$output" | grep -qF -- "- **KTD10**: Tenth decision" \
  && echo "$output" | grep -qF -- "- **KTD11**: Eleventh decision"; then
  ok "multi-digit KTD IDs collect correctly"
else
  die "KTD multi-digit IDs (rc=$rc, output=$output)"
fi

# Four-backtick fence (U2.D5): an inner ``` line must not close the
# outer fence early -- the whole fence body is skipped and real KTDs
# outside the fence still collect
cat > "$tmpdir/ktd-fence-four.md" <<'PLANEOF'
# Four Backtick Plan

## Summary

Four-backtick fence handling test.

## Key Technical Decisions

### KTD1. First real decision

Real body before the outer fence.

````markdown
Nested triple-backtick example:

```
### KTD99. Inside fence
````

### KTD2. Second real decision

Real body after the outer fence.
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/ktd-fence-four.md" --pr-number 104 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] \
  && echo "$output" | grep -qF -- "- **KTD1**: First real decision" \
  && echo "$output" | grep -qF -- "- **KTD2**: Second real decision" \
  && ! echo "$output" | grep -q "KTD99"; then
  ok "four-backtick fence survives an inner triple-backtick line"
else
  die "four-backtick fence handling (rc=$rc, output=$output)"
fi

# Tilde fence (U2.D5): backtick runs inside a tilde-fenced block must
# not toggle the tracker -- the tilde fence body is skipped entirely
cat > "$tmpdir/ktd-fence-tilde.md" <<'PLANEOF'
# Tilde Fence Plan

## Summary

Tilde fence handling test.

## Key Technical Decisions

### KTD1. First real decision

Real body before the tilde fence.

~~~text
```markdown
sample fenced code
```

### KTD98. In tilde fence

More tilde-fenced prose.
~~~

### KTD2. Second real decision

Real body after the tilde fence.
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/ktd-fence-tilde.md" --pr-number 105 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] \
  && echo "$output" | grep -qF -- "- **KTD1**: First real decision" \
  && echo "$output" | grep -qF -- "- **KTD2**: Second real decision" \
  && ! echo "$output" | grep -q "KTD98"; then
  ok "tilde fence is not toggled by inner backtick runs"
else
  die "tilde fence handling (rc=$rc, output=$output)"
fi

# Regression guard (U2.D5): a plain ``` fence around a fake KTD heading
# is still skipped
cat > "$tmpdir/ktd-fence-plain.md" <<'PLANEOF'
# Plain Fence Plan

## Summary

Plain fence regression test.

## Key Technical Decisions

### KTD1. First real decision

Real body before the fence.

```markdown
### KTD97. Also fenced
```

### KTD2. Second real decision

Real body after the fence.
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/ktd-fence-plain.md" --pr-number 106 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] \
  && echo "$output" | grep -qF -- "- **KTD1**: First real decision" \
  && echo "$output" | grep -qF -- "- **KTD2**: Second real decision" \
  && ! echo "$output" | grep -q "KTD97"; then
  ok "plain triple-backtick fence still skipped"
else
  die "plain fence regression (rc=$rc, output=$output)"
fi

# Plan with heading-only title works
cat > "$tmpdir/minimal.md" <<'PLANEOF'
# Simple Plan

## Summary

A minimal plan.

## Requirements

- W2-R1. Only requirement
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/minimal.md" --pr-number 789 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] && echo "$output" | grep -q "Simple Plan"; then
  ok "heading-only title works"
else
  die "heading-only title (rc=$rc, output=$output)"
fi

# Empty plan file produces minimal output
: > "$tmpdir/empty.md"
output=$("$SCRIPT" --plan-path "$tmpdir/empty.md" --pr-number 1 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] && echo "$output" | grep -q "Untitled Plan"; then
  ok "empty plan produces minimal output"
else
  die "empty plan (rc=$rc, output=$output)"
fi

# Indented headings (0-3 leading spaces, U2.D6): entries collect and an
# indented H2 terminates the section, mirroring the shared grammar (U3.D4)
cat > "$tmpdir/indented.md" <<'PLANEOF'
---
title: "Indented Probe"
---

# Indented Probe

## Summary

Probe.

## Key Technical Decisions

### KTD1. First

Body.

  ### KTD2. Indented heading

Body two.

   ## Next Section

### KTD3. After terminator
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/indented.md" --pr-number 321 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] && echo "$output" | grep -q "KTD2.*Indented heading" && ! echo "$output" | grep -q "KTD3"; then
  ok "indented KTD headings collect; indented H2 terminates"
else
  die "indented headings (rc=$rc, output=$output)"
fi

# Multi-space section heading (U2.D6 alignment with the grammar's \s+):
# `##  Key Technical Decisions` still starts collection
cat > "$tmpdir/doublespace.md" <<'PLANEOF'
---
title: "Double Space Probe"
---

# Double Space Probe

## Summary

Probe.

##  Key Technical Decisions

### KTD1. Only entry
PLANEOF

output=$("$SCRIPT" --plan-path "$tmpdir/doublespace.md" --pr-number 322 2>&1) && rc=0 || rc=$?
if [[ $rc -eq 0 ]] && echo "$output" | grep -q "KTD1.*Only entry"; then
  ok "multi-space section heading collects"
else
  die "multi-space section heading (rc=$rc, output=$output)"
fi

echo ""
echo "Results: $pass passed, $fail failed"
[[ $fail -eq 0 ]] && exit 0 || exit 1
