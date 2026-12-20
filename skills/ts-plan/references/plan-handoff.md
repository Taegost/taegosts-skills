# Plan Handoff

This file contains post-plan-writing instructions: final checks, post-generation options, and issue creation. Load it after the plan file has been written and the confidence check (5.3.1-5.3.7) is complete.

No document review runs automatically at the end of `ts-plan`. Review is a user-routed step offered on the post-generation menu (see 5.3.9), where the recommended option launches the full interactive `ts-doc-review`.

## 5.3.8 Final Checks and Cleanup

Before proceeding to post-generation options:
- Confirm the plan is stronger in specific ways, not merely longer
- Confirm the planning boundary is intact
- Confirm origin decisions were preserved when an origin document exists

If artifact-backed mode was used:
- Clean up the temporary scratch directory after the plan is safely updated
- If cleanup is not practical on the current platform, note where the artifacts were left

Write the markdown directly per `references/markdown-rendering.md`.

After all mutations in this run have settled (initial write, deepening synthesis), the artifact at its single path reflects the final state.

**KTD format gate (post-mutation settle point).** After all mutations in this run have settled, validate the plan's Key Technical Decisions section:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate-ktd-format.py" "<plan-path>"
```

Guarded per the script-path-resolution tiers: on platforms where `${CLAUDE_PLUGIN_ROOT}` arrives unresolvable, first resolve the script from the loaded skill directory (`<skill-dir>/../../scripts/`) or from a taegosts-skills checkout (per `docs/solutions/tooling-decisions/claude-code-plugin-script-path-resolution.md`); if still unresolvable, say so visibly and use the manual fallback — check the Key Technical Decisions section against the entry contract in `references/plan-sections.md`, recorded as an advisory. This is the settle gate with baseline semantics: violations newly present after this run's edits are repaired before handoff — `convertible` violations (non-heading-form content, malformed heading-form entries) via the conversion fallback (read the section, rewrite every non-conforming entry into heading form `### KTDn. Title`, title/spec/rationale preserved as written when possible, then re-run validation; when one run reports both classes, apply the conversion fallback for all convertible violations and re-run validation BEFORE evaluating structural violations). Pre-existing structural violations — non-H2 section, stray heading, dangling `KTD<n>`-prefixed D-entry parent — that remain after conversion are recorded and surfaced to the user, not silently fixed.

## 5.3.9 Post-Generation Options

**Pipeline mode:** If invoked from an automated workflow such as LFG or any `disable-model-invocation` context, skip the interactive menu below and return control to the caller immediately. The plan file has already been written and the confidence check has already run — the caller (e.g., lfg) determines the next step, including whether and how to review the plan.

**Path format:** Use absolute paths for chat-output file references — relative paths are not auto-linked as clickable in most terminals.

**Question:** "Plan ready at `<absolute path to plan>`. What would you like to do next?"

**Options:**
1. **Run `/ts-doc-review`** (recommended) - Full interactive document review of the plan (coherence, feasibility, scope — complements the confidence check)
2. **Create Issue** - Create a tracked issue from this plan in your configured issue tracker (e.g., GitHub Issues, Linear, Jira)
3. **Done for now** - Pause; the plan file is saved and can be resumed later

**Menu rendering:** 3 options fits `AskUserQuestion` on Claude Code. On platforms with no option cap (Codex `request_user_input`, Pi `ask_user`), use the platform's blocking tool. When unavailable or errors, render as a numbered list in chat with "Pick a number or describe what you want." Never silently skip.

Based on selection:
- **Run `/ts-doc-review`** -> Terminal handoff: invoke `ts-doc-review` via the platform's skill-invocation primitive, passing the plan path and no mode argument — the full interactive walkthrough, never `mode:headless`. Fire the invocation now — do not merely tell the user to type `/ts-doc-review`. `ts-plan` is complete once the invocation fires: do not re-render this menu and do not resume `ts-plan` flow when the review finishes. The review runs standalone from that point — its own terminal question handles next-stage routing (e.g., proceeding to `ts-work` for a plan document), and its own ledger rules govern D-entry emission and verification.
- **Create Issue** -> Follow the Issue Creation section below.
- **Done for now** -> Confirm the plan file is saved and end the turn.
- **Free-form prompts targeting review** (e.g., "review", "walk through", "doc review") -> route as `Run /ts-doc-review`.
- **Other free-form input** -> Accept revisions and loop back to options.

## Issue Creation

When the user selects "Create Issue":

1. **Identify the project's issue tracker from the active instructions and conventions already in your context** — the issue / project-management tool the project uses (e.g., GitHub Issues, Linear, Jira). Don't open or name specific instruction files to do this; the project's instructions are already available to you. Look for an explicit `project_tracker:` declaration (`github`, `linear`, …) or any documented tracker convention. Only if your context doesn't already carry the project's instructions (e.g., you're a fresh subagent) or they're silent, consult supplementary signals: `README.md`, `CONTRIBUTING.md`, PR templates under `.github/`, or visible tracker URLs.

2. **Create the issue through whatever interface that tracker actually exposes in this environment** — a platform connector/MCP tool, documented API/GraphQL credentials, or a documented CLI. First actively discover what's available: use the platform's tool-discovery primitive (e.g., `ToolSearch` in Claude Code) to look for a tracker connector or MCP tool before assuming none exists — lazy-loaded connectors and credentials stored outside the shell won't surface in a passive check. Do not assume a tracker means a particular CLI, and do not treat a missing binary, env var, or unloaded MCP server as proof the tracker is unavailable — those are false negatives when access comes through a connector or a raw API with credentials stored outside the shell. When using a direct API, never print secret values; read the plan body from disk and send it as the issue's markdown/description per the API contract. Worked examples for the common cases:
   - **GitHub** — `gh issue create --title "<type>: <title>" --body-file <plan_path>`
   - **Linear** (no guaranteed first-party CLI) — prefer, in order: a Linear connector or MCP tool that can create issues → documented direct API/GraphQL credentials and endpoint → a documented local Linear CLI, only when the project or user explicitly states it is installed and authenticated.

3. If no tracker is configured, ask the user which tracker they use with the platform's blocking question tool (see Interaction Method in SKILL.md). Offer three explicit options — `GitHub`, `Linear`, `Skip` — and let them name a different tracker (Jira, etc.) through the tool's built-in free-form / "Other" input: `AskUserQuestion` always provides it, and `request_user_input` / `ask_user` supply their own. Don't add an explicit fourth `Other` option — that's redundant where the tool already offers free-form and can exceed the option cap on tools that accept only 2–3 explicit choices (e.g., Codex `request_user_input`). When the tool exposes no free-form path, capture the other-tracker name via the chat fallback. Then:
   - Proceed with the chosen tracker's creation path above
   - If the user names a different tracker through the free-form path, ask for its reachable interface if they didn't say, then create the issue via the capability path in step 2
   - Offer to persist the choice by adding a `project_tracker: <value>` declaration to the project's root agent-instructions file (e.g., `AGENTS.md`; if it `@`-includes another file, write to the substantive one). Use the lowercase tracker key (`github`, `linear`, `jira`, …) — not the display label — so future runs match step 1 and skip this prompt
   - If `Skip`, return to the options without creating an issue

4. If the detected tracker has no reachable interface after actively discovering available connector/MCP tools and following its documented access method — no working connector, MCP tool, CLI, or API path — surface a clear error (e.g., "`gh` CLI not found or not authenticated for GitHub Issues"; "Linear is documented for this project, but no connector, MCP tool, or API credentials were found") and return to the options. Do not silently fall back to a local issue-plan document unless the user explicitly asks for a local-only artifact.

After issue creation:
- Display the issue URL
- Ask whether to proceed to `/ts-doc-review` using the platform's blocking question tool. A yes routes as `Run /ts-doc-review` above — the same terminal handoff.
