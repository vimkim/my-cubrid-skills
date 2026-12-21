---
name: cubrid-pr-merges
description: "Run the cubrid-pr-merge handoff in parallel for up to 10 CUBRID engine PRs, spawning one subagent per PR and aggregating merge results and blockers."
argument-hint: "<pr1> [pr2 ... up to 10]"
disable-model-invocation: true
---

# CUBRID PR Batch Merge

Run the final merge handoff (`../cubrid-pr-merge/SKILL.md`) concurrently across up to 10 `CUBRID/cubrid` engine PRs by launching one isolated subagent per PR. Every PR keeps the same safety rules, ownership enforcement, approval gates, and human-blocker stops as `/cubrid-pr-merge`.

Explicit user invocation of `/cubrid-pr-merges <PR1> [<PR2> ...]` authorizes immediate execution (`execute` or `force-merge-request`) on each listed PR whose automated checks pass (`ready: true` with zero blockers), while stopping without mutating any PR that hits a human blocker.

## Step 1: Parse and validate the PR list

Extract PR numbers from `$ARGUMENTS`:

- Accept whitespace- or comma-separated PR references: bare numbers (`9289`), `#9289`, `CUBRID/cubrid#9289`, or `https://github.com/CUBRID/cubrid/pull/9289`.
- Deduplicate while preserving the user's input order.
- Enforce `1 <= N <= 10`:
  - If `N == 0`, ask the user for the PR numbers and stop.
  - If `N > 10`, refuse and ask the user to split the list into batches of at most 10 PRs so concurrent subagent fan-out stays bounded.
- Note any PR-specific confirmations already granted by the user in the current session (such as explicit `--ack-review-comment`, `--waive-reviewer`, `--ctest-note`, or `--allow-re-request` per PR). Never carry approvals over from earlier sessions or apply one PR's confirmation to another PR.

## Step 2: Pre-flight CLI check (once in parent)

Verify the shared CLI once before fanning out:

```bash
pr-final-merge-handoff force-merge-plan --help >/dev/null
pr-final-merge-handoff install-check
```

If `pr-final-merge-handoff` is missing or `install-check` reports a stale installation, stop and instruct the user to run `just sync` in `~/gh/my-cubrid-workflow/automations/pr-final-merge-handoff`.

## Step 3: Fan out one subagent per PR in parallel

Launch all `N` subagents in a single turn using the host harness's subagent tool (`invoke_subagent` with `Model: "inherit"` in Antigravity, `Agent` in Claude Code, or Codex subagents). Do not use background shell loops or `sleep` polling.

Each subagent handles **exactly one** `<PR>` and receives this brief:

1. **Single-PR workflow**: Read `../cubrid-pr-merge/SKILL.md` (and the references it loads in Step 1) and run the handoff for `CUBRID/cubrid#<PR>` only, using a private `mktemp -d` directory for squash commit message files. Only pass user-confirmed flags explicitly provided for `<PR>` in this session.
2. **Path A cleanup serialization**: If Path A `pr-final-merge-handoff execute` merges `<PR>`, do **not** run `pr-final-merge-handoff cleanup --apply` inside the subagent (concurrent cleanups contend on `~/gh/cb/develop/.git` worktree locks and `work-tracker` SQLite state). Instead:
   - Verify the merge with `gh pr view <PR> --repo CUBRID/cubrid --json state,mergeCommit`.
   - Run the Step 6.1 ticket check for other open PRs (`gh pr list --repo CUBRID/cubrid --state open --search "$TICKET" --json number,title`) and open EPIC sub-tasks (`cubrid-jira jql "parent = $TICKET AND status NOT IN (Closed, Resolved)" --max 1 --output json`).
   - Return `needs_cleanup: true` and the `open_prs_or_subtasks` result so the parent runs `cleanup` serially.
3. **Hard stop on human blockers**: Stop without running `execute` or `force-merge-request` if any human blocker appears (`ownership`, unresolved review threads, unacknowledged `data.review_comments`, missing reviewer approvals or waivers, `base merge(s) after the latest approval ... changed N line(s) of the PR diff` warning, `unit_tests_only` missing `--ctest-note`, existing `pending`/`held` force-merge request, fingerprint drift, or merge conflict). Never auto-acknowledge `review_comments`, never manually resolve review threads, and never re-request `APPROVED` reviewers.
4. **Structured return payload**: Return all of the following fields cleanly:
   - `pr`: integer PR number
   - `ticket`: ticket key(s) (e.g. `CBRD-28874`)
   - `path`: `"A"` | `"B"` | `"blocked"` | `"error"`
   - `status`: `"merged"` | `"force_merge_requested"` | `"blocked"` | `"error"`
   - `needs_cleanup`: boolean (`true` only when `status == "merged"`)
   - `open_prs_or_subtasks`: whether `--jira-resolve-fixed` must be omitted during cleanup
   - `approvals`: per-PR approval checker output (engine + changed TC PRs)
   - `squash_messages`: landed or posted commit message drafts keyed by repository and PR number
   - `url`: merge commit SHA/URL (Path A) or posted `@mhoh3963` comment URL + verbatim `comment_body` (Path B)
   - `jira_handover`: `data.jira_handover` summary for Path B when present
   - `blockers`: exact blocker list/reasons when stopped
   - `review_threads`: unresolved threads (PR, path, first author, URL, latest reply check)
   - `review_comments`: unaddressed `data.review_comments` (`repo#pr`, `id`, `kind/state`, `author`, `created_at`, `url`, full/non-truncated excerpt)
   - `warnings`: any warnings (e.g. `ci_config_changed` weekday 07–15 KST window, base-merge diff warning)

## Step 4: Collect results and run Path A cleanup serially

Wait reactively for all `N` subagent results to arrive.

From a neutral working directory outside `~/gh/cb/*`, iterate serially over every PR with `status == "merged"` and `needs_cleanup == true`:

1. Run Step 6.2 of `../cubrid-pr-merge/SKILL.md`:
   - `pr-final-merge-handoff cleanup --pr "$PR" --jira-resolve-fixed --apply` when `open_prs_or_subtasks` is empty.
   - `pr-final-merge-handoff cleanup --pr "$PR" --apply` when other open PRs or open EPIC sub-tasks exist.
2. If `cleanup` exits with status `3` (non-`info` post-merge follow-up items found), leave JIRA unresolved for that PR and include its `post-merge follow-ups` table in Step 5 so the user can settle dispositions before running `--followups-plan`.

## Step 5: Consolidated batch report

Present one top-level summary table across all `N` PRs, followed by detailed sections:

1. **Summary table**: `PR | Ticket | Path | Status | URL / Merge SHA | JIRA | Blocker / Next Action`
2. **Completed PRs**:
   - Path A (`merged`): approval checker outputs, landed squash commit messages, confirmed `MERGED` state and SHA, and serial cleanup results (JIRA transition, `work-tracker` IDs, removed worktrees, or exit-3 follow-ups tables).
   - Path B (`force_merge_requested`): approval checker outputs, posted `@mhoh3963` comment URL and `comment_body` verbatim, `data.jira_handover` transition result, and reminder not to edit the request comment or push further commits.
3. **Blocked or errored PRs**:
   - Exact blocker reasons, approval checker outputs, unresolved thread URLs, and full `data.review_comments` details (`repo#pr`, `id`, author, URL, excerpt) so the user can either address them or confirm `--ack-review-comment` / `--ctest-note` / waiver flags.
4. **Next batch command**: When any PRs remain blocked, print a plain-text, copy-pasteable `/cubrid-pr-merges <remaining-PRs>` line (or `/cubrid-pr-merge <PR>` if only one remains) once blockers are cleared.
