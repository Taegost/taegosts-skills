---
name: ts-pr-fix-findings
description: "USE THIS when a PR has review comments (CodeRabbit, Mike, or inline findings). Do NOT manually fix findings — load this skill first. Handles dispositions, verification, thread resolution, and re-review. NOT for code review (use ts-pr-review for that)."
user_invocable: true
---

# PR Fix Findings Skill

Validates a pull request review, fixes any found issues, and updates the PR

## Usage

```bash
/ts-pr-fix-findings <number> [owner/repo]
/ts-pr-fix-findings 13 Taegost/taegosts-skills
/ts-pr-fix-findings 14 cinandriel/taegosts-skills
/ts-pr-fix-findings PR #1
/ts-pr-fix-findings 1
```

The `owner/repo` argument is **recommended**. If omitted, the skill determines the repo using Step 0 below.

## Process

**Script resolution.** On Claude Code, `${CLAUDE_PLUGIN_ROOT}` (the plugin's install directory) and `${CLAUDE_SKILL_DIR}` (this skill's own directory) are substituted at skill-load time, so the script paths below work regardless of the Bash tool's working directory. On platforms where the variables arrive unsubstituted, resolve shared-tier scripts from the loaded skill directory (`<skill-dir>/../../scripts/`) or from a taegosts-skills checkout. If still unresolvable, say so visibly and use the documented manual fallback — never silently skip.

### 0. Determine repository context

Before any work, determine which repository the PR lives in. **Do NOT guess or list repos sequentially.**

1. If the user provided `owner/repo` in the invocation, use it directly.
2. If the current directory is a git repository, try `gh pr view {number}` in CWD.
3. If neither works, check session memory for recent PR/repo context.
4. If still unresolved, **ask the user once** which repo. Do not list repos, do not check forks, do not search.

Store the resolved `owner/repo` for all subsequent `gh` commands using `-R {owner}/{repo}`.

After resolving, persist the owner/repo to session memory so future invocations can use it as a fallback. Use `create_conclusion` or equivalent.

### 0a. Load the feature plan (if available)

Before reviewing findings, attempt to load the feature plan for this PR's branch. This provides architectural context, KTD specifications, and scope boundaries for cross-referencing findings.

1. Call `/load-plan --non-interactive` (the skill uses the current branch name for discovery)
2. If a plan is found:
   - Extract KTDs by calling `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/extract-ktds.py" "<plan-path>"`
   - Extractor warnings mean non-contract content in the KTD section — treat them as signal and surface the malformation to the user; a zero-KTDs warning is surfaced rather than silently proceeding with no KTD context
   - Extract Scope Boundaries from the plan's "Scope Boundaries" section
   - Store both for cross-referencing in Step 3
3. If no plan is found, proceed without plan context (this is not an error)

**Why this matters:** Without the plan, findings are evaluated in isolation. With the plan, we can detect when a reviewer's request contradicts a KTD or asks for something explicitly out of scope.

### 1. Ensure ts-debug skill is available

If the `/ts-debug` skill is not available, stop and alert the user. Do not continue

### 2. Gather the state of the pull request

- Get the latest version of the pull request
- Review all open conversations and change requests for findings
- **Fetch inline review comments.** Run `${CLAUDE_SKILL_DIR}/scripts/fetch-review-comments.sh --repo <owner>/<repo> --pr <number>` to get the threaded findings anchored to specific file:line locations (CodeRabbit, human reviewers, etc.) — this is the primary source of findings for the rest of this step.
- For each finding, do the following:
  - Check if the finding is already resolved. If it is, then it doesn't require remediation.
  - **Check conversation resolution status.** Use the `resolved` field returned by `fetch-review-comments.sh` above (or run `${CLAUDE_SKILL_DIR}/scripts/check-thread-resolution.sh --repo <owner>/<repo> --pr <number>` for a resolution-focused view). Skip any conversation where `resolved` is true. Only unresolved conversations require remediation.
  - Validate whether the finding is valid
  - Make note of any instructions or detailed descriptions are given
  - Make note of any comments in the conversation thread. They may provide additional context.
- **Fetch issue-level comments.** Run `${CLAUDE_SKILL_DIR}/scripts/fetch-issue-comments.sh --repo <owner>/<repo> --pr <number>` to get comments posted directly on the PR (not threaded inline). These may contain corrections, updated assessments, or context that changes the validity of review findings. Check each issue-level comment for references to specific findings and update dispositions accordingly. Compare timestamps against the review submission time to identify comments that came after the review.
- If you are unsure whether a finding is valid, prompt the user, do not make an arbitrary decision
- If you feel a particular finding is larger than a simple bug fix, alert the user and ask them what they would like to do with it. Large remediations may require a separate planning session.
- If there aren't any findings, alert the user and stop. Do not continue.

### 2a. Check for merge conflicts

Before reviewing findings, check whether the PR branch has conflicts with the base branch. If conflicts exist, prompt the user: resolve them as part of this workflow, or skip and resolve separately. Do not proceed to finding review until the user decides.

### 2b. Present finding dispositions to the user

Before planning fixes, list every finding with its proposed action: **fix**, **decline**, or **needs input**. Do not proceed until the user confirms or redirects. Findings where you are unsure of validity must be marked "needs input" — do not decline a finding on your own.

### 2c. Create Kanban board and cards

After the user confirms dispositions, set up tracking. First probe Hermes availability once (e.g., `hermes kanban boards list`; any connection/command failure means unavailable) and record the result as `HERMES_AVAILABLE=true|false` for the rest of the session — do not re-probe per step.

**Always (Hermes or not):** create the verification tracker file `docs/pull_requests/<pr#>_verification.md` with this initial content:

```markdown
# PR <pr#> verification tracker
verdict: PENDING
iteration: 0
updated: <ISO 8601 UTC>
```

This file is the authoritative structural gate for Step 7 — the PR must not be updated while its verdict is `PENDING`. It is a working artifact: do not commit it to the PR branch (add to `.git/info/exclude` or remove before final push).

**When `HERMES_AVAILABLE=true` (required, not optional):** also create a Kanban board for tracking:

1. Check if a board named `pr-fix-{pr_number}` already exists (`hermes kanban boards list`). If it exists, reuse it. If not, create it using `hermes kanban boards create`
2. For each finding, create a card with:
   - **Title:** `Finding #{id}: {severity} — {file}`
   - **Body:** Disposition (fix/decline/needs-input), the finding summary, and planned remediation
   - **Status:** `todo`
3. Create a `verification-loop-tracker` card mirroring the tracker file (verdict `PENDING`, iteration 0). The file remains authoritative; the card is the cross-session mirror.
4. This board serves as persistent working memory across sessions. If a session is interrupted, the next session can read the board to see what's been completed.

**When `HERMES_AVAILABLE=false`:** skip all Kanban operations in this and every later step (2c, 5, 6b). Card moves become no-ops; the tracker file and the remediation plan docs carry all state. Do not stop, warn once and continue.

### 3. Plan the fix for each finding

- The plan should be documented in `docs/pull_requests/<pr#>_xxx` where `<pr#>` is the number of the pull request and `xxx` is the fix iteration number, incrementing up from 001.
- If your plan to remediate a finding will have an outcome different from what the reviewer requested, that needs to be explicitly noted in the plan.

**Cross-reference against the feature plan (if loaded in Step 0a):**

For each finding, check against the plan's KTDs and Scope Boundaries:
- **KTD conflict:** Does the reviewer's request contradict a KTD specification? If yes, note the divergence in the plan. Example: "Reviewer requests changing regex format, but KTD1 specifies the exact format."
- **Scope boundary violation:** Is the reviewer asking for something explicitly out of scope per the plan? If yes, note it. Example: "Reviewer requests adding feature X, but Scope Boundaries list X as deferred."
- **Unintended side effects:** Does the proposed fix inadvertently break a requirement or violate a KTD? If yes, flag it.

Add a "Plan Divergence" column to the remediation plan noting any conflict between what the reviewer asked for and what the plan specified.

**Group findings for parallel remediation:**

After planning fixes, group the findings for parallel dispatch:

- **File proximity:** Findings targeting the same file go in the same group. Findings targeting files in the same directory are candidates for merging if they share a concern type.
- **Concern type:** Map to `autofix_class` categories — findings with the same `autofix_class` (e.g., both `advisory` or both `gated_auto`) and touching related code paths can share a group.
- **Independence:** Each group must be independently fixable — no group depends on another group's fix landing first. If a finding depends on another finding's fix, merge them into the same group.
- Record the group assignments in the remediation plan

### 4. Validate the plan against the findings

- Review each of your proposed remediations in the plan and verify:
  - It will remediate the finding 
  - The remediation resolves it based on the criteria given by the reviewer unless you have explicitly decided otherwise and noted it in the plan
- If your proposed fix will not properly remediate a finding, then repeat the process from step 3 for that finding
  - If you have looped a particular finding 10 times, then skip it with a note that you are having trouble finding a proper remediation for the finding and that the user should review the latest remediation plan

### 5. Remediate valid findings

Launch one ts-debug subagent per group in parallel only when each group has an isolated worktree. If worktree isolation is unavailable, serialize the groups (or create a per-group checkout) before dispatch.

For each group:
1. Move all finding Kanban cards in the group to `running`
2. Launch a ts-debug subagent with:
   - The group's findings and their fix plans
   - The relevant file context (the files being modified)
   - The plan document (if loaded)
   - Any KTD or scope boundary context from Step 3
3. After all subagents complete, consolidate results:
   - Move successfully remediated cards to `done`
   - Move failed cards back to `todo` for re-planning
4. If any subagent fails, diagnose the failure before re-dispatching

### 6. Review your remediations

For each fix you performed, verify it actually landed. Do NOT assume a fix worked just because the edit command succeeded — silent failures are common.

**Semantic verification:**
- Does it match the plan?
- Does it remediate the finding as stated in the review?

**Resolution verification (MANDATORY for each fix with disposition "fix"):**

For each finding that was dispositioned as "fix," verify the fix actually resolves the reviewer's concern — not just that the code changed:

1. **Re-read the reviewer's original concern.** What specific behavior, pattern, or issue did they call out?
2. **Check the code path the reviewer referenced.** Does the fix address the specific code the reviewer pointed at, or did it change something adjacent?
3. **Note whether the concern is resolved.** If the fix changed code but the reviewer's specific concern still applies (e.g., they flagged a missing validation and you added a comment instead), the fix is unresolved.
4. **Treat unresolvable fixes as unresolved — but do not loop.** If a fix cannot resolve the concern (e.g., the reviewer's request conflicts with a KTD or is out of scope), surface it to the user as a known residual and continue to Step 6a. Do not loop back to Step 3 for a fix that cannot succeed.

**Technical verification (MANDATORY for each fix):**
1. **Re-read the file** after editing. Confirm the expected change is present in the actual file content. Python `str.replace()` silently returns the unchanged string when the pattern doesn't match — a non-match looks identical to a successful edit.
2. **Check for control characters.** Run `cat -A <file>` on modified lines. Heredocs interpret escape sequences differently than intended — `\b` becomes a backspace character (`^H`), not a regex word boundary. `\t` and `\r` can also be mangled.
3. **Check file permissions** after any Python file write. Python's `open('w')` strips execute bits. Run `chmod +x <script>` after modifying shell scripts with Python.
4. **Test awk/sed on sample input** before committing. Pipe a representative snippet through the awk/sed command to verify it produces expected output. Escaped characters in heredocs often mangle regex patterns.
5. **Run the test suite** after all fixes. Tests passing is necessary but not sufficient — the fixes could be wrong in ways the tests don't cover.

If any verification step fails, fix the issue before proceeding. Do not commit and hope.

- If semantic, resolution, or technical verification fails for a finding, repeat the process from step 3 for that finding. Note: resolution verification is more stringent than semantic verification — it can fail when the code changed but doesn't address the reviewer's specific concern. If the failure is due to a KTD conflict or scope boundary (unresolvable), do not loop — surface it as a known residual instead.
  - If you have looped a particular finding 10 times, then skip it with a note that you are having trouble finding a proper remediation for the finding and that the user should review the latest remediation plan

### 6a. Holistic verification (ALWAYS executes — outcome depends on plan)

**This step is NOT skippable.** It runs after Step 6 in every invocation of this skill, whether or not a plan exists. What varies is the outcome, and every outcome MUST be written to the tracker file (`docs/pull_requests/<pr#>_verification.md`) before Step 7:

- **No plan was loaded in Step 0a:** write verdict `skipped-no-plan` to the tracker file (and mirror to the Kanban card when `HERMES_AVAILABLE=true`), then proceed to Step 7. Recording the skip IS the step — "no plan" without a written verdict means Step 6a did not run.
- **A plan was loaded in Step 0a:** run holistic verification against the full feature plan as follows.

After all individual finding remediations pass Step 6 verification, run holistic verification against the full feature plan:

1. Invoke `/ts-verify-implementation <plan-path>` — pass the full plan path from Step 0a (e.g., `docs/plans/2026-09-08-002-feat-review-pipeline-token-reduction-plan.md`). The skill delegates path resolution to `load-plan`, which handles explicit paths, PR body scanning, and branch name extraction.
2. If the sub-skill fails to execute (error, timeout, or unavailable), write verdict `INFRA-FAILURE` to the tracker file, log a warning, and continue to Step 7. Do not block the PR update on verification infrastructure failures — but the failure must be recorded, not silent.
3. If the sub-skill executes but returns a PARTIAL or FAIL verdict, write that verdict to the tracker file and proceed to Step 6b.
4. If the sub-skill returns PASS, write verdict `PASS` to the tracker file, then proceed to Step 7.

Mirror every tracker-file write to the `verification-loop-tracker` Kanban card when `HERMES_AVAILABLE=true`.

**Every path out of this step writes a verdict to the tracker file.** There is no path from Step 6 to Step 7 that leaves the file at `PENDING`.

**Why holistic verification matters:** Step 6 verifies each fix individually. This step catches regressions, scope creep, and plan violations that per-finding checks miss — the same 4-dimension model (correctness, completeness, scope, standards) used by `ts-do-work-loop`.

### 6b. Verification failure loop (conditional — runs when 6a returns PARTIAL or FAIL)

When `ts-verify-implementation` reports FAIL or PARTIAL:

1. **Parse the verification summary table.** The output is a consolidated table with columns `# | Severity | File | Issue` — not grouped by dimension. Extract all FAIL/PARTIAL findings from the table.
2. **Create Kanban cards for verification findings.** Use the same format as Step 2c, tagged with `[verification-round-N]` to distinguish from original review findings.
3. **Map to Step 3 format.** For each verification finding, translate it to Step 3's expected input: file path, line reference (if available), the verification concern as the reviewer note, and mark the source as `[verification-round-N]`.
4. **Present dispositions to the user.** List each verification finding with its proposed action: **fix**, **decline**, or **needs input**. Do not proceed until the user confirms. The user may decline a verification finding if they judge it acceptable.
5. **Track iteration count.** Read `iteration:` from the tracker file (`docs/pull_requests/<pr#>_verification.md`) before starting to determine whether the cap has been reached, then increment it and write it back before each round. Mirror to the `verification-loop-tracker` Kanban card when `HERMES_AVAILABLE=true`.
6. After user confirmation, re-enter the Step 3 fix-plan flow for confirmed findings.
7. After re-planning and re-fixing, re-run Step 6a.
8. **Cap at 2 iterations.** If verification still fails after 2 cycles, write verdict `FAIL-CAPPED` to the tracker file (mirror to Kanban when available), and report the remaining findings to the user. Continue to Step 7 without blocking — the user can address remaining findings in a follow-up session. Do not silently loop.

### 7. Update the pull request with your results

**HARD GATE — verify before ANY PR mutation (commenting, resolving threads, pushing):**

Read the tracker file `docs/pull_requests/<pr#>_verification.md`. Its verdict must be one of: `PASS`, `FAIL-CAPPED`, `skipped-no-plan`, or `INFRA-FAILURE`.

- Verdict is `PENDING` or the file is missing -> Step 6a was skipped. STOP. Go back to Step 6a. Do not rationalize this ("verification is effectively done", "the individual fixes were all verified") — Step 6 verifies fixes individually; Step 6a is a different check (regressions, scope creep, plan violations) and per-fix verification is NOT a substitute for it.
- Verdict is `FAIL` or `PARTIAL` without `FAIL-CAPPED` -> Step 6b is mid-loop. Return to Step 6b.
- Any valid verdict -> proceed, and carry the verdict into the Step 9 summary.

This gate reads the file only — it works identically whether or not Hermes is available.

Then:

- If the reviewer used threaded conversations for the findings, make sure you note each one with their specific notes
- For each finding, make a brief note about what your remediation was for it.
  - If you deemed it to be an invalid finding, then include your reasoning why.
  - If there is additional context required (such as an explanation as to why your remediation doesn't meet the reviewer's criteria), make sure it is added
- If the finding was part of a threaded conversation, mark that conversation as Resolved:
    ```bash
    "${CLAUDE_SKILL_DIR}/scripts/resolve-thread.sh" --pr-url "$PR_URL" --thread-id "$THREAD_ID" --reviewer "$REVIEWER"
    ```
- Post a summary comment on the PR so the notes above are visible outside threaded conversations:
    ```bash
    "${CLAUDE_SKILL_DIR}/scripts/post-pr-comment.sh" --repo "$REPO" --pr "$PR_NUMBER" --body "$SUMMARY"
    ```
- If necessary, mark the PR and/or reviewer as ready for review again

### 8. Request re-review

After pushing fixes and resolving threads, request re-review from the original reviewer(s). Do not assume they will notice the push:

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/request-reviews.sh" <pr-url> --fresh <reviewer1> [reviewer2 ...]
```

This is easy to forget — if the PR shows "Changes Requested" and you have pushed fixes, the reviewer needs to know to look again. The script handles the remove-then-add flow (via `--fresh`), falls back to `gh pr edit` if the API call fails, and posts a comment if the bot lacks write access.

For a single reviewer with no need to force a fresh notification, `${CLAUDE_SKILL_DIR}/scripts/request-re-review.sh --pr-url <pr-url> --reviewer <reviewer>` is also available as a simpler, structured-JSON-output alternative (single `gh pr edit --add-reviewer` call, no remove-then-add or comment fallback).

### 9. Display a summary to the user

- Give a brief summary of each remediation
- Include a table with the results:

| # | Severity | File | Remediation |
|---|----------|------|-------------|

**Remediation column content:** one clause naming what actually changed and why — drawn from the Step 3 fix plan for that finding, not the disposition label. State the concrete change (e.g., "Added null check before `.map()` call — reviewer flagged unguarded array access") or, for a declined finding, the reason it wasn't changed (e.g., "Declined — behavior matches KTD2, reviewer's suggestion would violate the spec"). A bare disposition word like "fix", "fixed", or "done" with no detail is not acceptable — the reader must be able to tell what happened without opening the fix plan doc.

Group by severity (Critical -> High -> Moderate -> Minor -> Info)
- Include a final verdict

**Holistic verification (always present):**
- Add a "Verification" row to the summary showing the verdict read from the tracker file: **PASS**, **FAIL-CAPPED**, **skipped-no-plan**, or **INFRA-FAILURE**. This row is mandatory in every summary — if you cannot fill it in, Step 6a did not run and the summary must not be delivered.
- If verification found issues, add a sub-table of verification findings with their resolution status:

| # | Severity | File | Verification Finding | Resolution |
|---|----------|------|---------------------|------------|

- If the loop cap was hit (Step 6b), add a note listing unresolved verification findings that remain after the cap
