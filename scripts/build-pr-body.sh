#!/usr/bin/env bash
# build-pr-body.sh -- Build a formatted PR body from a plan file
# Input: --plan-path <path> --pr-number <number>
# Output: Formatted markdown for PR body on stdout
# Exit codes: 0 success, 1 error

set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  cat <<'EOF'
Usage: build-pr-body.sh --plan-path <path> --pr-number <number>

Build a formatted PR body from a plan file.

Arguments:
  --plan-path <path>      Path to the plan markdown file (required)
  --pr-number <number>    PR number for the body (required)

Output: Formatted markdown on stdout containing:
  - Plan title and summary
  - Completed units
  - Key technical decisions
  - Files created/modified

Exit codes:
  0 - success
  1 - error (missing args, file not found, parse error)

Examples:
  build-pr-body.sh --plan-path docs/plans/2026-07-05-001-plan.md --pr-number 123
  build-pr-body.sh --plan-path plan.md --pr-number 456
EOF
  exit 0
fi

# Parse arguments
plan_path="" pr_number=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --plan-path)
      [[ $# -ge 2 ]] || { echo "Error: --plan-path requires a value" >&2; exit 1; }
      plan_path="$2"; shift 2 ;;
    --pr-number)
      [[ $# -ge 2 ]] || { echo "Error: --pr-number requires a value" >&2; exit 1; }
      pr_number="$2"; shift 2 ;;
    -h|--help)
      echo "Run with --help for usage information." >&2; exit 0 ;;
    *)
      echo "Error: unknown argument: $1" >&2; exit 1 ;;
  esac
done

# Validate required arguments
if [[ -z "$plan_path" ]]; then
  echo "Error: --plan-path is required" >&2
  exit 1
fi

if [[ -z "$pr_number" ]]; then
  echo "Error: --pr-number is required" >&2
  exit 1
fi

# Validate PR number is numeric
if ! [[ "$pr_number" =~ ^[0-9]+$ ]]; then
  echo "Error: --pr-number must be a number" >&2
  exit 1
fi

# Validate plan file exists
if [[ ! -f "$plan_path" ]]; then
  echo "Error: plan file not found: $plan_path" >&2
  exit 1
fi

# Read plan content
plan_content=$(cat "$plan_path")

# Extract title from YAML frontmatter or first heading
title=""
if echo "$plan_content" | grep -q '^title:' 2>/dev/null; then
  title=$(echo "$plan_content" | grep '^title:' | head -1 | sed 's/^title:[[:space:]]*//' | sed 's/^"//' | sed 's/"$//')
fi
if [[ -z "$title" ]]; then
  title=$(echo "$plan_content" | grep '^#' | head -1 | sed 's/^#[[:space:]]*//' || true)
fi
title="${title:-Untitled Plan}"

# Extract summary (first paragraph after the title heading)
summary=""
in_summary=false
while IFS= read -r line; do
  # Skip frontmatter
  if [[ "$line" == "---" ]]; then
    continue
  fi
  # Start collecting after ## Summary
  if [[ "$line" == "## Summary" ]]; then
    in_summary=true
    continue
  fi
  # Stop at next heading
  if [[ "$in_summary" == true ]] && [[ "$line" =~ ^## ]]; then
    break
  fi
  # Collect summary lines
  if [[ "$in_summary" == true ]] && [[ -n "$line" ]]; then
    if [[ -n "$summary" ]]; then
      summary="$summary $line"
    else
      summary="$line"
    fi
  fi
done <<< "$plan_content"

# Extract completed units from Requirements section
units=""
in_requirements=false
while IFS= read -r line; do
  # Start collecting after ## Requirements
  if [[ "$line" == "## Requirements" ]]; then
    in_requirements=true
    continue
  fi
  # Stop at next major heading
  if [[ "$in_requirements" == true ]] && [[ "$line" =~ ^##[[:space:]] ]] && [[ "$line" != "## Requirements" ]]; then
    break
  fi
  # Collect requirement items (lines starting with - W2-R or similar)
  if [[ "$in_requirements" == true ]] && [[ "$line" =~ ^-[[:space:]]W[0-9]+-R ]]; then
    # Extract requirement ID and description (use grep -E for portability — no -P on BSD/macOS)
    req_id=$(echo "$line" | grep -oE 'W[0-9]+-R[0-9]+' | head -1)
    # shellcheck disable=SC2001 # quantified regex (needs extglob to express as ${var//pattern/}); sed keeps this POSIX-portable
    req_desc=$(echo "$line" | sed 's/^-[[:space:]]*W[0-9]*-R[0-9]*\.[[:space:]]*//')
    if [[ -n "$req_id" ]]; then
      units+="- **$req_id**: $req_desc"$'\n'
    fi
  fi
done <<< "$plan_content"

# Extract key technical decisions
# KTDs are H3 headings (`### KTDn. Title`) inside the section, per the
# entry contract owned by skills/ts-plan/references/plan-sections.md;
# D-entry H4 headings and non-heading content are not KTDs. Fenced code
# blocks are content, never structure -- heading lines inside them are
# neither section boundaries nor KTD entries. Fence tracking mirrors
# ktd_contract.py (_opening_fence/_closing_fence, U2.D5): an opener is
# 0-3 leading spaces then a run of 3+ backticks or tildes (a backtick
# opener's info string may not contain backticks); a line closes the
# open fence only when it uses the same character, is at least as long,
# and carries nothing but whitespace after the run. Opener-shaped runs
# of the other character inside a fence are content, never re-openers.
# Heading anchors accept 0-3 leading spaces, mirroring U3.D4's grammar
# widening (U2.D6): section discovery, termination, and entry collection
# all see the same headings the shared grammar does.
decisions=""
in_decisions=false
in_fence=false
fence_char=""
fence_len=0
fence_open_re='^ {0,3}(`{3,}|~{3,})'
fence_close_re=''
ktd_section_re='^ {0,3}##[[:space:]]+Key Technical Decisions[[:space:]]*$'
while IFS= read -r line; do
  # Inside a fence: only a matching closer ends it; everything else
  # (including opener-shaped runs) is content, never structure
  if [[ "$in_fence" == true ]]; then
    if [[ "$line" =~ $fence_close_re ]]; then
      in_fence=false
    fi
    continue
  fi
  if [[ "$line" =~ $fence_open_re ]]; then
    fence_run="${BASH_REMATCH[1]}"
    fence_rest="${line:${#BASH_REMATCH[0]}}"
    # A backtick fence's info string may not contain backticks; such a
    # line is ordinary content, not a fence opener
    if [[ "${fence_run:0:1}" != '`' || "$fence_rest" != *'`'* ]]; then
      in_fence=true
      fence_char="${fence_run:0:1}"
      fence_len="${#fence_run}"
      # Closer: same character, at least as long, whitespace-only after
      fence_close_re="^ {0,3}${fence_char}{${fence_len},}[[:space:]]*\$"
    fi
    if [[ "$in_fence" == true ]]; then
      continue
    fi
    # Not an opener: fall through and treat as ordinary content
  fi
  # Start collecting after ## Key Technical Decisions (0-3 leading
  # spaces allowed, U2.D6)
  if [[ "$line" =~ $ktd_section_re ]]; then
    in_decisions=true
    continue
  fi
  # Stop at next major heading (0-3 leading spaces allowed, U2.D6)
  if [[ "$in_decisions" == true ]] && [[ "$line" =~ ^\ {0,3}##[[:space:]] ]] && ! [[ "$line" =~ $ktd_section_re ]]; then
    break
  fi
  # Collect KTD entries: H3 headings `### KTDn. Title` (use grep -E for portability)
  if [[ "$in_decisions" == true ]] && [[ "$line" =~ ^\ {0,3}###[[:space:]]+KTD[0-9]+\.[[:space:]]+ ]]; then
    ktd_id=$(echo "$line" | grep -oE 'KTD[0-9]+' | head -1)
    # shellcheck disable=SC2001 # quantified regex (needs extglob to express as ${var//pattern/}); sed keeps this POSIX-portable
    ktd_title=$(echo "$line" | sed 's/^ \{0,3\}###[[:space:]]*KTD[0-9]*\.[[:space:]]*//')
    if [[ -n "$ktd_id" ]]; then
      decisions+="- **$ktd_id**: $ktd_title"$'\n'
    fi
  fi
done <<< "$plan_content"

# Build the PR body using awk ENVIRON for safe template substitution:
# ENVIRON reads values from environment variables directly without shell expansion,
# so $title/$summary/$units/$decisions containing backticks or $(...) cannot trigger
# command injection (unlike an unquoted heredoc).
# This also correctly handles multi-line content (heredoc-safe).
DEFAULT_SUMMARY="No summary available."
DEFAULT_UNITS="No requirements listed."
DEFAULT_DECISIONS="No key technical decisions listed."

TMPL_TITLE="$title" \
TMPL_SUMMARY="${summary:-$DEFAULT_SUMMARY}" \
TMPL_UNITS="${units:-$DEFAULT_UNITS}" \
TMPL_DECISIONS="${decisions:-$DEFAULT_DECISIONS}" \
TMPL_PLAN_PATH="$plan_path" \
awk 'BEGIN {
    title = ENVIRON["TMPL_TITLE"]
    summary = ENVIRON["TMPL_SUMMARY"]
    units = ENVIRON["TMPL_UNITS"]
    decisions = ENVIRON["TMPL_DECISIONS"]
    plan_path = ENVIRON["TMPL_PLAN_PATH"]

    print "# " title ""
    print ""
    print "## Summary"
    print ""
    print summary
    print ""
    print "## Completed Requirements"
    print ""
    print units
    print "## Key Technical Decisions"
    print ""
    print decisions
    print ""
    print "---"
    print ""
    print "*This PR body was auto-generated from the plan file: `" plan_path "`*"
}'
