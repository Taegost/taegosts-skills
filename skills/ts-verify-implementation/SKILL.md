---
name: ts-verify-implementation
description: "Verify a feature branch implementation against its plan. Reviews for correctness, completeness, scope, and standards compliance."
user_invocable: true
---

# Verify Implementation Skill

Reviews a feature branch against its plan by delegating to parallel review agents via bootstrap dispatch (file paths, not inline content): correctness, completeness, scope, and standards.

## Usage

```bash
/ts-verify-implementation <plan-filename>
/ts-verify-implementation 2026-06-18-003-feat-migration-to-knap-dir-plan.md
/ts-verify-implementation
```

The plan filename in the second example is just an example — the specified file may not exist in this repository.

If no argument is provided, list available plans and prompt the user to specify one.

## Dispatch Model

This skill uses the **bootstrap dispatch pattern** — reviewers receive file paths, not inline content. Each reviewer reads its own operating contract, role prompt, and schema from disk.

**Bootstrap pattern:** load skill → execute → return result.

When locating scripts, consult `docs/ROUTING.md` first to find the correct paths via INDEX.md files:
- Core scripts: `scripts/INDEX.md`
- Skill-specific scripts: `${CLAUDE_PLUGIN_ROOT}/skills/ts-verify-implementation/scripts/INDEX.md`
- Reviewer agents: `references/agents/` (read directly)

**Script resolution.** `${CLAUDE_PLUGIN_ROOT}` is substituted to the plugin's install directory at skill-load time on Claude Code, so plugin-rooted script paths work regardless of the Bash tool's working directory. On platforms where it arrives unsubstituted, resolve shared-tier scripts from the loaded skill directory (`<skill-dir>/../../scripts/`) or from a taegosts-skills checkout. If still unresolvable, say so visibly and use the documented manual fallback — never silently skip.

## Process

### 1. Determine base branch

```bash
base_branch=$("${CLAUDE_PLUGIN_ROOT}/scripts/context-gather.sh" | python3 -c "import sys, json; print(json.load(sys.stdin)['default_branch'])")
```

**Verification scope:** This skill verifies `git diff ${base_branch}...HEAD` plus staged/unstaged changes in the main working tree. It does not verify content under `.claude/worktrees/` — those are isolated checkouts for implementation-in-progress work from other sessions, not part of this branch's diff. If `git worktree list` shows entries besides the main tree, exclude their paths from every file-scanning step below (subagent dispatch, coverage-gap detection).

### 2. Load the plan

Invoke `/load-plan` to discover and load the plan. The skill resolves the plan path through explicit path (if provided), PR body scanning, or branch name extraction:
- If `$ARGUMENTS` is provided, pass it as an explicit path: `/load-plan plan:$ARGUMENTS`
- If `$ARGUMENTS` is empty, use auto-discovery: `/load-plan`

Store the returned **plan path** and **plan content** for all subsequent steps.

**Extract KTD specifications:**

After loading the plan, extract the Key Technical Decisions section using the plan path returned by `load-plan`:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/extract-ktds.py" "<plan-path>"
```

This returns a JSON object with `plan`, `ktds`, `count`, `dentries`, and `warnings` fields. Each `ktds` entry carries `{id, title, spec, files}` — `spec` spans the KTD's whole body — and `dentries` holds the plan's decision-log entries. Store the `ktds` array for cross-referencing in Step 4. Extractor warnings mean non-contract content in the KTD section — surface the malformation to the user; a zero-KTDs `empty-section` warning is surfaced rather than silently skipping KTD verification.

### 3. Get feature branch changes

```bash
git diff ${base_branch}...HEAD
```

### 3a. Detect missing vs. awaiting manual step

After getting the diff, check whether files listed in the plan that are absent from the diff exist on disk (even if gitignored). Distinguish between:
- **Missing entirely** — file does not exist on disk (Critical)
- **Awaiting manual step** — file exists on disk but is gitignored, e.g. SealedSecret templates awaiting kubeseal (Warning, not Critical)
- **Committed** — file is in the diff (Pass)

### 4. Launch 4 parallel subagents

Each subagent receives the plan content, the git diff, and the extracted KTD list. If this is a re-verification run (commits after initial implementation), pass context about what was previously found and fixed so subagents can focus on verifying fixes landed correctly and checking for NEW issues. Do not re-verify already-fixed findings.

**KTD verification workflow:**

Every KTD extracted in Step 2 is verified by subagent judgment against `docs/solutions/ktd-verification-criteria.md`. The subagent evaluates whether the implementation follows the intent of each decision, and its verdict incorporates the KTD verification results. A KTD violation found in the implementation is a blocking finding, never a suggestion.

**Structured KTD input format:** specs are whole bodies now, not line-shaped, so compact each KTD to title plus first sentence plus a pointer to the full spec:

```text
KTD<n>: <title> — <first sentence of spec> (full spec: see KTD<n> in the plan's Key Technical Decisions section)
```

Example: `KTD3: Use the framework's Deprecated field — hand-rolled deprecation flags drift from framework semantics. (full spec: see KTD3 in the plan's Key Technical Decisions section)`

Launch all verifiers in parallel. For each verifier, read the corresponding agent file from `references/agents/` and spawn a generic subagent using the subagent template at `references/subagent-template.md`.

| Verifier | Agent file | Focus |
|----------|-----------|-------|
| Correctness | `references/agents/correctness-verifier.md` | Logic errors, behavioral deviations, plan contradictions |
| Completeness | `references/agents/completeness-verifier.md` | Missing, partially done, or skipped plan items |
| Scope | `references/agents/scope-verifier.md` | Changes not called for in the plan |
| Standards | `references/agents/standards-verifier.md` | Convention, naming, style violations |

Each subagent receives:
- The agent file content (identity, scope, calibration, suppress conditions)
- The full plan content
- The git diff of all changes
- The structured KTD list
- Re-verification context (if re-verifying a prior round's findings)
- An explicit instruction that verification scope is limited to the git diff and the main working tree — any Grep/Glob results under `.claude/worktrees/` must be ignored and never cited in findings

### 5. Run coverage-gap detection

Run the coverage-gap detector to flag changed scripts without corresponding test files:

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/detect-coverage-gaps.sh" "$base_branch"
```

The detector autonomously discovers changed files via `git diff` and checks whether each changed script has a corresponding test file in `tests/`. No line threshold — if a script was changed, it needs a test. Add any gaps found as findings in the results (severity: Major).

### 6. Consolidate results

Each subagent outputs a verdict (PASS / FAIL / PARTIAL) followed by a bulleted list of findings with file and line references. Consolidate into a single summary table:

| # | Severity | File | Issue |
|---|----------|------|-------|

Group by severity (Critical → Major → Minor). Include a final verdict and list of items confirmed correct.
