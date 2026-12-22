---
name: cubrid-pr-merge
description: "Check readiness for a CUBRID engine PR that the user opened and is assigned to, and its bot-managed tc/pr-N testcase PRs, write and lint the engine squash commit message, and immediately execute either the green-CI engine self-merge (with automatic post-merge JIRA Resolved transition, work-tracker completion, worktree cleanup, and tc-pin stop detection) or an @mhoh3963 force-merge request comment when ready without pausing for commit-message confirmation."
argument-hint: "<engine PR number>"
disable-model-invocation: true
---

# CUBRID PR Merge

Run the final merge handoff of one `CUBRID/cubrid` PR (`pr-final-merge-handoff`), supporting both paths (since `CUBRIDQA-1742`, `tc/pr-<N>` PRs are never merged or closed manually—`tc-pin` squash-merges changed ones and `tc-branch-finalize` closes empty ones after the engine PR merges):

- **Path A (Green CI self-merge)**: when `plan` shows `Check TC PRs` and all required CI passed, engine and changed TC PR reviews/threads/comments/post-code approvals (`check_post_code_approval` & `merge_resolution_warning`) are clear, and the linted `engine` squash commit message is ready (`ready: true`, zero blockers), immediately run `execute` (verifies engine + changed `tc/pr-<N>` live, then merges **only** the engine PR and returns immediately) and then run post-merge cleanup (`work-tracker` completion, implementation worktree removal, and JIRA `Resolved (Fixed)` transition when no other open PRs, open EPIC sub-tasks, or `tc-pin stopped` blocks remain, after the post-merge follow-up gate in Step 6) without pausing for confirmation.
- **Path B (`@mhoh3963` automated force-merge request, `develop` target only)**: when required `gha-ci` failed solely due to PR-unrelated causes (`cubrid-tc-health` `likely_new == 0`, excluding `build (release)`, `Check TC PRs`, and lint failures), OR the PR changes only `unit_tests/` files (with GitHub lint checks + local `ctest` passed), OR the PR changes only tracked submodule pointers (`cubridmanager`, `cubrid-jdbc`, `cubrid-cci`), once `force-merge-plan` reports `ready: true` (zero blockers) with an optional linted `engine` squash commit message draft, immediately run `force-merge-request` (keeping TC PRs open for `tc-pin` after `@mhoh3963` merges the engine PR, and best-effort transitioning `Confirmed`/`Analysis`/`Develop` JIRA tickets forward to `Handover`) without pausing for comment-draft confirmation.

> **Note on daemon automation (`cubrid-pr-flow.service`)**: Tracked PRs with `auto_merge_pr = true` also run Path A (`plan --strict-auto` + `execute`) and Path B (`force-merge-plan --strict-auto` + `force-merge-request`) automatically with no cooldown, failing closed on any `--strict-auto` gate (self-review DB pass, consecutive pingpong pause, TC rulebook check, warning escalation, or `[no-auto-merge]`/`cubrid-no-auto-merge` opt-out) and notifying via Discord. This skill keeps `disable-model-invocation: true` for explicit manual `/cubrid-pr-merge <PR>` runs (including after daemon escalation or when overrides like `--waive-reviewer`/`--ack-review-comment` are needed).

Take the engine PR number from `$ARGUMENTS`. If it is missing, ask for it.

The handoff covers only an engine PR that the current user (the `gh api user` login) both opened and is assigned to; the author merges anyone else's PR. `pr-final-merge-handoff` enforces this with an `ownership` blocker.

Explicit user invocation of `/cubrid-pr-merge <PR>` authorizes immediate execution when `ready: true` (zero blockers). Any blocker requiring human input (such as unresolved review threads, unaddressed `review_comments`, reviewer waivers, missing local `ctest` evidence for `unit_tests_only`, or a pending force-merge request) still stops and asks the user. Note for JIRA kanban status: when `/cubrid-pr-merge` stops on a blocker after team review is already complete (e.g., CI failure, conflict, or re-review wait) or after at least one merge/force-merge request, the ticket belongs in `Handover` rather than `Develop`.

## 1. Load the policy

Read [Workflow policy](../cubrid-common/SKILL.md#workflow-policy), [Testcase lifecycle](../cubrid-common/references/testcase-lifecycle.md#complete-one-final-merge-handoff), and [Squash commit message convention](../cubrid-common/references/squash-message.md). Require `pr-final-merge-handoff` with `force-merge-plan` (`pr-final-merge-handoff force-merge-plan --help`) and verify the installed CLI matches the local checkout via `pr-final-merge-handoff install-check`. If missing or stale, stop and tell the user to run `just sync` in `~/gh/my-cubrid-workflow/automations/pr-final-merge-handoff`.

## 2. Inspect the handoff (and select Path A vs Path B)

```bash
pr-final-merge-handoff plan --pr "$PR" --json
```

Read `data.steps`, `data.testcases`, `data.approvals`, `data.ci_evidence`, `data.review_threads`, `data.review_comments`, `data.acknowledged_review_comments`, `data.review_ready`, `data.message_blockers`, and `data.blockers`:

- **Path A (Green CI)**: when `data.review_ready` is `true` (only `data.message_blockers` remain), continue with Steps 3–6 below.
- **Path B (Force-merge branch)**: when `plan` is blocked only by failed/missing `gha-ci` suite checks (or `Check TC PRs` + `gha-ci`) and not by `ownership` or an already-green CI, switch to **Path B (`force-merge-plan`)**:
  1. Run:
     ```bash
     pr-final-merge-handoff force-merge-plan --pr "$PR" --json
     ```
  2. If `data.blockers` reports that `cubrid-tc-health` / TCC has not synced the failing run for the current head, sync once and re-run `force-merge-plan`:
     ```bash
     cubrid-tcc sync-data --run "$RUN_ID" --revisit-limit 0
     cubrid-tc-health refresh --wait
     ```
  3. Handle blockers from `force-merge-plan`:
     - Non-`develop` base (`feature/*`, etc.): stop — automated force-merge only targets `develop`.
     - `unresolved review thread(s)`: **every** unresolved review thread (including bot threads such as Greptile, whether replied or not) blocks automated force-merge. **Never manually resolve replied Greptile threads**: run `resolve-greptile-comments` first (it posts `@greptileai review this` so Greptile resolves its own threads), then ask the user to resolve human threads and any Greptile threads still left unresolved after the re-review before requesting.
     - `unaddressed review/conversation comment(s)` (`data.review_comments`): `force-merge-plan` also checks top-level review bodies (`APPROVED`, `COMMENTED`, `CHANGES_REQUESTED` with substantive content) and non-bot PR conversation comments on both the engine PR and changed TC PRs. Show every item in `data.review_comments` (`repo`#`pr`, `id`, `kind`/`state`, `author`, `created_at`, `url`, `excerpt`; fetch the full body if truncated). Stop until addressed by a reply or non-base-merge code commit, OR — only when the user explicitly confirms in this session that specific items are already handled or intentionally waived — pass `--ack-review-comment <ID|URL>` (never auto-acknowledge).
     - `approval predates non-develop-merge commit(s)`: warn the user explicitly — `@mhoh3963`'s automated check requires approval after the last non-`develop`-merge code commit (except `submodule_pointer_only` PRs, which merge without review). **Never** automatically re-request an `APPROVED` reviewer (`cubrid-vimkim.md`).
     - `likely_new failure(s)` / `build (release)` failure / `lint check` failure: stop — cannot request force merge.
     - `testcase PR is a draft`: any changed `tc/pr-<N>` PR (`files_changed > 0`) in Draft state blocks both `force-merge-plan` and `plan`/`execute` because `@mhoh3963`'s automated check rejects Draft changed TC PRs (`files_changed == 0` empty Draft TC PRs do not block). Run `gh pr ready "$TC_PR" --repo "$TC_REPO"` before proceeding.
     - `existing_request.state == "pending"`: report the pending comment URL (`24/7 check every 30 minutes`, or `weekdays 07~15 KST` for `.github/`/`.circleci/`/`Jenkinsfile` changes; contact `@mhoh3963` on Teams if urgent); warn the user not to edit the request comment (editing withdraws it) and not to push commits after requesting (commits invalidate merge); pass `--allow-re-request` only if the user explicitly wants a new comment.
     - `existing_request.state == "withdrawn"` / `"stale_after_push"` / `"held"`: surface the reason (`hold_excerpt` when held), ensure the issue is fixed, and post a **new** comment (never edit an old comment). Withdrawing does not prevent a merge: `@mhoh3963` merged the withdrawn request of #8845 once its hold reason was cleared. When the user wants the merge stopped, offer to convert the PR to draft (after approval) or to have the user tell `@mhoh3963` directly.
     - Warning `base merge(s) after the latest approval ... changed N line(s) of the PR diff` (`data.warnings`): a `develop` merge resolved a conflict, and `@mhoh3963` can hold the request until a reviewer approves the current head (#8845). It does not clear `data.ready`, but stop before `force-merge-request`: show the warning and ask the user whether to get a re-approval first (from the reviewer they name) or to request anyway.
     - `unit_tests_only`: collect/confirm the local `ctest` result summary for `--ctest-note`.
     - `ci_config_changed`: warn that `.github/`, `.circleci/`, or `Jenkinsfile` changes only merge weekdays 07:00–15:00 KST (Teams `@mhoh3963` if urgent).
     - If a TC PR is on a branch other than `tc/pr-<N>`, pass `--extra-tc-link <URL>`.
  4. Write and lint the engine squash commit message file (`lint-message`) per Step 3 so the comment includes a ready-to-use commit message draft (optional if the user prefers the script's automatic PR summary; default is to include a linted draft; `tc/pr-<N>` PRs are squash-merged by `tc-pin` using their PR titles).
  5. Re-run `force-merge-plan` with `--message` (when provided) and `--ctest-note` / `--extra-tc-link` / `--waive-reviewer` / `--ack-review-comment` if applicable, require `data.ready == true` with zero blockers, and record `$FINGERPRINT`. Do **not** pause to ask the user to confirm the commit message drafts or `data.comment_body`.
  6. Immediately run once (with the same `--message`, `--waive-reviewer`, `--ack-review-comment`, `--ctest-note`, `--extra-tc-link`, and `--allow-re-request` flags as step 5):
     ```bash
     pr-final-merge-handoff force-merge-request --pr "$PR" --yes --expect-fingerprint "$FINGERPRINT" [--message engine="$ENGINE_FILE" ...]
     ```
     `force-merge-request` automatically performs best-effort forward-only JIRA transition to `Handover` (`Confirmed`/`Analysis` → `Start Develop` → `Develop`, `Develop` → `Accept the fix` → `Handover`, skipping `Open` or `Handover`+ statuses) right after posting the `@mhoh3963` comment, without failing the posted request if JIRA errors. If `force-merge-request` stops due to fingerprint drift or a new blocker, stop and report it.
  7. Report:
     - The approval checker output for every PR (omitted for engine PR when `submodule_pointer_only`).
     - The posted comment URL and the posted `data.comment_body` verbatim (so the user sees the commit message drafts that were posted).
     - Any JIRA `Handover` transition results (`data.jira_handover`: before/after status, skipped note, or warning if JIRA failed).
     - That linked TC PRs remain open for `tc-pin` to squash-merge changed `tc/pr-<N>` PRs after `@mhoh3963` merges the engine PR, and that `@mhoh3963`'s automated script runs every 30 minutes 24/7 (weekdays 07:00–15:00 KST for CI config changes; contact `@mhoh3963` on Teams if urgent), with a warning against editing the request comment or pushing further commits. After `@mhoh3963` merges the PR, run the Step 6 cleanup. Its notice often lists follow-up items, and the cleanup gate classifies them before it resolves JIRA.

Otherwise in Path A, handle `data.message_blockers`, `testcase PR is a draft`, `unresolved review thread(s)`, and `unaddressed review/conversation comment(s)`:

- `squash message required (--message KEY=FILE)` (`data.message_blockers`) names the engine PR (`engine`) and the `KEY` for its message. Step 3 writes it.
- `testcase PR is a draft` means a changed `tc/pr-<N>` PR (`files_changed > 0`) is still Draft (empty `files_changed == 0` TC PRs do not block). Run `gh pr ready "$TC_PR" --repo "$TC_REPO"` before proceeding.
- `unresolved review thread(s)` means GitHub will refuse that merge (`All comments must be resolved`). Settle this before merging the engine PR. The user resolves review threads personally; agents reply and leave them unresolved ([Review thread ownership](../cubrid-common/references/cubrid-vimkim.md#review-thread-ownership)). For each entry in `data.review_threads`, show the user its PR, path, first author, URL, and whether the latest reply addresses it:

  ```bash
  gh api graphql -f query='query($id: ID!) { node(id: $id) { ... on PullRequestReviewThread { comments(last: 3) { nodes { author { login } body } } } } }' -f id="$THREAD_ID"
  ```

  **Never manually resolve replied Greptile threads**: first run `resolve-greptile-comments` (it posts `@greptileai review this` so Greptile resolves its own threads). Ask the user to resolve every answered human thread and any Greptile thread still unresolved after the re-review on GitHub, then run the plan again. Resolve a thread only when the user names that human or leftover Greptile thread and asks to resolve it in this session. Never treat a blanket multi-task go-ahead (such as "다 진행해줘") as thread-resolution approval:

  ```bash
  gh api graphql -f query='mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) { thread { isResolved } } }' -f id="$THREAD_ID"
  ```

  A thread without an answer goes back to the user; the skill ends until it is addressed.
- `unaddressed review/conversation comment(s)` (`data.review_comments`) covers substantive top-level review bodies (including `APPROVED` reviews that contain requested changes, `COMMENTED`, and `CHANGES_REQUESTED`) and non-bot PR conversation comments on the engine PR and changed TC PRs. For each entry in `data.review_comments`, show the user its `repo`#`pr`, `id`, `kind`/`state`, `author`, `created_at`, `url`, and `excerpt` (fetch the full review/comment body if `excerpt` is truncated so no requested changes inside an `APPROVED` body are missed). Never silently skip or auto-acknowledge these items: wait for a reply or non-base-merge code commit and re-run `plan`, OR — only when the user explicitly confirms in this session — pass `--ack-review-comment <ID|URL>` (`review:<ID>`, `comment:<ID>`, `OWNER/REPO#N:(review|comment):<ID>`, or the full `#pullrequestreview-<ID>` / `#issuecomment-<ID>` URL) to both `plan` and `execute`.

Every other blocker stops the skill: report it with the approval checker output and end. `--waive-reviewer LOGIN` waives `LOGIN` on the engine PR only; `--waive-reviewer OWNER/REPO#N:LOGIN` waives `LOGIN` on that PR only (used only when the user names the reviewer, and the PR for a TC PR, in this session). A TC PR blocker `no remaining approval (waivers cannot replace it)` cannot be waived.

An `ownership` blocker is final. It names the author, the assignees and the login; report it and end the skill. A merge go-ahead from the user or a `--waive-reviewer` leaves it in place, and the tool checks it again before every GitHub change.

## 3. Write the messages

For `engine` (the only accepted key; `tc/pr-<N>` PRs are squash-merged by `tc-pin` using their PR titles, and passing TC repo `--message` keys is rejected), write one message file (title line, blank line, body) in a new temporary directory, following the convention reference. Use the PR title, the PR body, `gh pr diff`, and the JIRA issue as sources:

| KEY | Pull |
|---|---|
| `engine` | `CUBRID/cubrid#<PR>` |

Check the file until it passes:

```bash
pr-final-merge-handoff lint-message "$FILE" --pr "$PULL_NUMBER" --ticket "$KEY_OF_ENGINE_PR"
```

## 4. Verify the final plan

Run the plan again with the engine message:

```bash
pr-final-merge-handoff plan --pr "$PR" --message engine="$ENGINE_FILE"
```

Pass `--message engine=...` and any user-approved `--waive-reviewer` or `--ack-review-comment` flags. Require `ready` with zero blockers and empty `review_threads` and `review_comments`, and record the `fingerprint` line as `$FINGERPRINT`. It digests what execution covers: each pull's head and action, the squash message, the waivers, and any `--ack-review-comment` acknowledgments.

Do **not** pause to ask the user to review or confirm the squash commit messages or steps when `plan` is `ready` with no blockers; proceed straight to Step 5. If any new blocker appeared, stop and report it.

## 5. Execute

Immediately run once:

```bash
pr-final-merge-handoff execute --pr "$PR" --yes --expect-fingerprint "$FINGERPRINT" --message engine="$ENGINE_FILE"
```

Use the same `--message`, `--waive-reviewer`, and `--ack-review-comment` arguments as the verified plan in Step 4. `execute` inspects all three repositories again first and stops before any GitHub change when the handoff is not `ready` (for example, a changed TC PR that is still Draft or now conflicts) or its fingerprint differs from `$FINGERPRINT` (a push, a message edit, a waiver change, or an acknowledgment change between `plan` and `execute`). If `execute` stops on a fingerprint mismatch or a newly introduced blocker, report it and stop (returning to Step 4 to re-verify before retrying). Other PRs landing on a target branch do not change the fingerprint; each merge instead requires live mergeability. During execution, the tool reruns the approval checker before each change, merges only the engine PR with the linted title and body, and stops when a pull changes or becomes unmergeable (`tc-pin` and `tc-branch-finalize` handle `tc/pr-<N>` afterward).

## 6. Post-merge cleanup and report

First confirm the engine PR state with `gh pr view "$PR" --repo CUBRID/cubrid --json state,mergeCommit`. On execution failure, report which TC changes already landed and the remaining blocker from the tool output; keep the remaining branches and run a new plan before any retry (do not run cleanup).

When `execute` succeeded:

1. For each ticket extracted from the PR, check whether it still has another open PR or open EPIC sub-task:
   ```bash
   gh pr list --repo CUBRID/cubrid --state open --search "$TICKET" --json number,title
   cubrid-jira jql "parent = $TICKET AND status NOT IN (Closed, Resolved)" --max 1 --output json
   ```
2. Run cleanup automatically from a neutral working directory outside the implementation worktree (so `cubrid-worktree delete` succeeds cleanly):
   - **Normal engine PR merge (`MERGED`) with no other open PRs and 0 open EPIC sub-tasks**:
     ```bash
     pr-final-merge-handoff cleanup --pr "$PR" --jira-resolve-fixed --apply
     ```
     This marks matching `work-tracker` items `done`, deletes non-review implementation worktrees, and walks each ticket to `Resolved (Fixed)` (`Confirmed`/`Analysis` → `Start Develop` → `Accept the fix` → `Check in fix --resolution Fixed`, deriving `guava` for `develop` or requiring `--fix-version VERSION` for unmapped bases when `Fix Version/s` is empty). It first classifies post-merge follow-up items; exit status 3 means the gate skipped the resolve (step 3).
   - **Other open PRs (e.g., backport) or open EPIC sub-tasks exist**: omit `--jira-resolve-fixed` and run local cleanup only:
     ```bash
     pr-final-merge-handoff cleanup --pr "$PR" --apply
     ```
     Report the remaining open PRs/sub-tasks without prematurely resolving the JIRA issue.
   - **TC-only draft carrier PR closed without merge (`action == "close"`)**: run `pr-final-merge-handoff cleanup --pr "$PR" --apply`, and when no other open PRs or open EPIC sub-tasks exist, walk the ticket to `Resolved (Fixed)` via `cubrid-jira transition` per the `cubrid-jira` skill.
3. **Follow-up gate.** Before any JIRA write, `cleanup` classifies the post-merge follow-up items that `@mhoh3963` (or a reviewer) left on the PR (`--followups gate`, the default). With `--jira-resolve-fixed`, a non-`info` item and no `--followups-plan` make it exit **3** and skip the resolve. On exit 3:
   1. Show the user the `post-merge follow-ups` table from the output: item `id`, category, text, and suggested disposition.
   2. Settle every item's disposition with the user, starting from these defaults:

      | Category | Default disposition |
      |---|---|
      | `info` | `record-only` |
      | `verify` | `tracker`: a `후속: PR #N ...` `work-tracker` item due in 7 days |
      | `defect`, `crossteam`, `doc`, `review_followup` | `link` to a separate issue. Draft it with `cubrid-jira-issue-write`, create it only after the user approves it, and put its key in `ref` |
      | `unknown` | ask the user |

      Choose `hold` only when the original ticket's own scope is unfinished, meaning its fix still needs code under the same ticket. Follow-ups that arise after a finished fix take `record-only`, `tracker`, or `link`. A `hold` skips the resolve and leaves the ticket in `Develop` or `Handover`. The `cubrid-jira` skill's "Post-merge follow-ups" section says why a Resolved ticket is never walked backward.
   3. Write the plan file in a new temporary directory, with one entry for every non-`info` item `id` in the table (`info` items default to `record-only`):

      ```json
      {"pr": 1234, "items": [{"id": "1", "disposition": "record-only", "ref": null, "note": "why"}]}
      ```

      `disposition` is `record-only`, `tracker`, `link`, or `hold`.
   4. Rerun cleanup with the plan, and let it post the marker comment `[post-merge-followups] CUBRID/cubrid#N` on each ticket:

      ```bash
      pr-final-merge-handoff cleanup --pr "$PR" --jira-resolve-fixed --followups-plan "$PLAN" --jira-followup-comment --apply
      ```

      Without `--jira-resolve-fixed` (the open-PRs branch), cleanup never exits 3 but still prints the follow-ups; run the same command minus that flag so they are recorded. The run is done when it exits 0 and reports the posted marker comment, the added `tracker` items, and either the resolve or a warning that a `hold` skipped it.
4. Multi-ticket and follow-up `work-tracker` items stay safely in `tracker_candidates` (never closed automatically). If an unmapped non-`develop` base lacks `Fix Version/s`, `cleanup` stops JIRA writes before any transition—report the needed `--fix-version VERSION`. Pass `--jira-comment` only if the user also requested a JIRA comment.

Report:

1. The approval checker output for every PR.
2. Each squash commit message that landed, labeled with its repository and PR number.
3. Each journal entry (`merged` with its squash SHA, `closed`, gate `passed`) and the confirmed engine PR state (`MERGED` / `CLOSED`).
4. The cleanup results: JIRA before/after status, closed `work-tracker` IDs (plus any held `tracker_candidates`), deleted worktrees (or any deletion failure), each follow-up item's category and disposition (with the marker comment and any linked issue or `후속:` item), and any warnings.
