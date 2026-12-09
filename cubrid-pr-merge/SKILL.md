---
name: cubrid-pr-merge
description: "Show the squash commit messages for a CUBRID engine PR that the user opened and is assigned to, and its tc/pr-N testcase PRs, then on confirmation either execute the green-CI self-merge handoff or post an @mhoh3963 force-merge request comment when CI failures are verified PR-unrelated, the PR only touches unit_tests/, or only submodule pointers changed."
argument-hint: "<engine PR number>"
disable-model-invocation: true
---

# CUBRID PR Merge

Run the final merge handoff of one `CUBRID/cubrid` PR (`pr-final-merge-handoff`), supporting both paths:

- **Path A (Green CI self-merge)**: when `plan` shows all required CI passed and reviews/threads are clear, confirm squash commit messages and run `execute` (TC PRs -> `Check TC PRs` -> engine PR).
- **Path B (`@mhoh3963` automated force-merge request, `develop` target only)**: when required `gha-ci` failed solely due to PR-unrelated causes (`cubrid-tc-health` `likely_new == 0`, excluding `build (release)` and lint failures), OR the PR changes only `unit_tests/` files (with GitHub lint checks + local `ctest` passed), OR the PR changes only tracked submodule pointers (`cubridmanager`, `cubrid-jdbc`, `cubrid-cci`), confirm the `@mhoh3963` Conversation comment draft and run `force-merge-request` (keeping TC PRs open for `@mhoh3963`).

Take the engine PR number from `$ARGUMENTS`. If it is missing, ask for it.

The handoff covers only an engine PR that the current user (the `gh api user` login) both opened and is assigned to; the author merges anyone else's PR. `pr-final-merge-handoff` enforces this with an `ownership` blocker.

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
     - `existing_request.state == "pending"`: report the pending comment URL (`24/7 check every 30 minutes`, or `weekdays 07~15 KST` for `.github/`/`.circleci/`/`Jenkinsfile` changes; contact `@mhoh3963` on Teams if urgent); warn the user not to edit the request comment (editing withdraws it) and not to push commits after requesting (commits invalidate merge); pass `--allow-re-request` only if the user explicitly wants a new comment.
     - `existing_request.state == "withdrawn"` / `"stale_after_push"` / `"held"`: surface the reason (`hold_excerpt` when held), ensure the issue is fixed, and post a **new** comment (never edit an old comment).
     - `unit_tests_only`: collect/confirm the local `ctest` result summary for `--ctest-note`.
     - `ci_config_changed`: warn that `.github/`, `.circleci/`, or `Jenkinsfile` changes only merge weekdays 07:00–15:00 KST (Teams `@mhoh3963` if urgent).
     - If a TC PR is on a branch other than `tc/pr-<N>`, pass `--extra-tc-link <URL>`.
  4. Write and lint squash commit message files (`lint-message`) per Step 3 for the engine PR and any changed TC PRs so the comment includes ready-to-use commit message drafts (optional if the user prefers the script's automatic PR summary; default is to include linted drafts).
  5. Re-run `force-merge-plan` with `--message` (when provided) and `--ctest-note` / `--extra-tc-link` / `--waive-reviewer` / `--ack-review-comment` if applicable, require `data.ready == true`, and record `$FINGERPRINT`. Show the user:
     - The approval checker output for every PR (omitted for engine PR when `submodule_pointer_only`).
     - The exact `data.comment_body` verbatim (to be posted as a **new Conversation comment** on `CUBRID/cubrid#<PR>`).
     - Note that linked TC PRs remain open for `@mhoh3963`'s script to merge TC PRs first and then the engine PR.
  6. Ask the user to confirm. On confirmation, run once (with the same `--waive-reviewer` / `--ack-review-comment` flags as the confirmed plan):
     ```bash
     pr-final-merge-handoff force-merge-request --pr "$PR" --yes --expect-fingerprint "$FINGERPRINT" [--message engine="$ENGINE_FILE" ...]
     ```
  7. Report the posted comment URL and note that `@mhoh3963`'s automated script runs every 30 minutes 24/7 (weekdays 07:00–15:00 KST for CI config changes; contact `@mhoh3963` on Teams if urgent), and warn against editing the request comment or pushing further commits. After `@mhoh3963` merges the PR, run `pr-final-merge-handoff cleanup --pr "$PR" --jira-resolve-fixed` to inspect any post-merge follow-up comments (e.g., manual update notices) and clean up worktrees, `work-tracker`, and JIRA.

Otherwise in Path A, handle `data.message_blockers`, `unresolved review thread(s)`, and `unaddressed review/conversation comment(s)`:

- `squash message required (--message KEY=FILE)` (`data.message_blockers`) names one pull that the handoff merges and the `KEY` for its message. Step 3 writes it.
- `unresolved review thread(s)` means GitHub will refuse that merge (`All comments must be resolved`). Settle this before any testcase PR changes, because the handoff merges the TC PRs first. The user resolves review threads personally; agents reply and leave them unresolved ([Review thread ownership](../cubrid-common/references/cubrid-vimkim.md#review-thread-ownership)). For each entry in `data.review_threads`, show the user its PR, path, first author, URL, and whether the latest reply addresses it:

  ```bash
  gh api graphql -f query='query($id: ID!) { node(id: $id) { ... on PullRequestReviewThread { comments(last: 3) { nodes { author { login } body } } } } }' -f id="$THREAD_ID"
  ```

  **Never manually resolve replied Greptile threads**: first run `resolve-greptile-comments` (it posts `@greptileai review this` so Greptile resolves its own threads). Ask the user to resolve every answered human thread and any Greptile thread still unresolved after the re-review on GitHub, then run the plan again. Only when the user explicitly asks in this session to resolve a named human thread or a post-re-review leftover Greptile thread for them, resolve that thread alone:

  ```bash
  gh api graphql -f query='mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) { thread { isResolved } } }' -f id="$THREAD_ID"
  ```

  A thread without an answer goes back to the user; the skill ends until it is addressed.
- `unaddressed review/conversation comment(s)` (`data.review_comments`) covers substantive top-level review bodies (including `APPROVED` reviews that contain requested changes, `COMMENTED`, and `CHANGES_REQUESTED`) and non-bot PR conversation comments on the engine PR and changed TC PRs. For each entry in `data.review_comments`, show the user its `repo`#`pr`, `id`, `kind`/`state`, `author`, `created_at`, `url`, and `excerpt` (fetch the full review/comment body if `excerpt` is truncated so no requested changes inside an `APPROVED` body are missed). Never silently skip or auto-acknowledge these items: wait for a reply or non-base-merge code commit and re-run `plan`, OR — only when the user explicitly confirms in this session — pass `--ack-review-comment <ID|URL>` (`review:<ID>`, `comment:<ID>`, `OWNER/REPO#N:(review|comment):<ID>`, or the full `#pullrequestreview-<ID>` / `#issuecomment-<ID>` URL) to both `plan` and `execute`.

Every other blocker stops the skill: report it with the approval checker output and end. `--waive-reviewer LOGIN` waives `LOGIN` on the engine PR only; `--waive-reviewer OWNER/REPO#N:LOGIN` waives `LOGIN` on that PR only (used only when the user names the reviewer, and the PR for a TC PR, in this session). A TC PR blocker `no remaining approval (waivers cannot replace it)` cannot be waived.

An `ownership` blocker is final. It names the author, the assignees and the login; report it and end the skill. A merge go-ahead from the user or a `--waive-reviewer` leaves it in place, and the tool checks it again before every GitHub change.

## 3. Write the messages

For each required `KEY`, write one message file (title line, blank line, body) in a new temporary directory, following the convention reference. Use the PR title, the PR body, `gh pr diff`, and the JIRA issue as sources:

| KEY | Pull |
|---|---|
| `engine` | `CUBRID/cubrid#<PR>` |
| `cubrid-testcases` | the changed TC PR in `CUBRID/cubrid-testcases` |
| `cubrid-testcases-private-ex` | the changed TC PR in `CUBRID/cubrid-testcases-private-ex` |

Check each file until it passes:

```bash
pr-final-merge-handoff lint-message "$FILE" --pr "$PULL_NUMBER" --ticket "$KEY_OF_ENGINE_PR"
```

## 4. Show the plan and ask once

Run the plan again with every message:

```bash
pr-final-merge-handoff plan --pr "$PR" --message engine="$ENGINE_FILE" --message cubrid-testcases="$TC_FILE"
```

Pass only the keys from step 2. Require `ready` with no blockers and empty `review_threads` and `review_comments`. Record the `fingerprint` line as `$FINGERPRINT`. It digests what the confirmation covers: each pull's head and action, every squash message, the waivers, and any `--ack-review-comment` acknowledgments. Show the user, in this order:

1. The approval checker output for every PR.
2. Each squash message exactly as it will land, labeled with its repository and PR number.
3. The steps: each TC merge, each TC close (0 changed files), the `TC Merge Gate / Check TC PRs` rerun, and the engine merge.

Ask the user to confirm. When the user asks for a change, edit the file, run `lint-message` and the plan again, and show the changed message and the new `$FINGERPRINT` before asking again. The confirmation covers the messages and steps shown; a changed engine head, TC content, approval, or blocker needs a new plan and a new confirmation.

## 5. Execute

After the user confirms, run once:

```bash
pr-final-merge-handoff execute --pr "$PR" --yes --expect-fingerprint "$FINGERPRINT" --message engine="$ENGINE_FILE" --message cubrid-testcases="$TC_FILE"
```

Use the same `--message`, `--waive-reviewer`, and `--ack-review-comment` arguments as the confirmed plan. The confirmation can come long after the plan, so `execute` inspects all three repositories again first and stops before any GitHub change when the handoff is not `ready` (for example, a TC PR that now conflicts) or its fingerprint differs from `$FINGERPRINT` (a push, a message edit, a waiver change, or an acknowledgment change after confirmation). Either stop goes back to step 4 for a new plan and a new confirmation. Other PRs landing on a target branch do not change the fingerprint; each merge instead requires live mergeability. During execution, the tool reruns the approval checker before each change, merges with the confirmed title and body, waits for a passing gate rerun, and stops when a pull changes or becomes unmergeable.

## 6. Report

Report each journal entry (`merged` with its squash SHA, `closed`, gate `passed`) and confirm the engine PR state with `gh pr view "$PR" --repo CUBRID/cubrid --json state,mergeCommit`. On failure, report which TC changes already landed and the remaining blocker from the tool output; keep the remaining branches and run a new plan before any retry.

Then show the cleanup preview:

```bash
pr-final-merge-handoff cleanup --pr "$PR" --jira-resolve-fixed
```

It walks each ticket to `Resolved` (`Fixed`) per the `cubrid-jira` skill's "Resolve an issue after its fix merges" workflow: it derives `guava` for `develop` PRs and accepts `--fix-version VERSION` for other base branches (for tickets lacking `Fix Version/s`). Multi-ticket work-tracker items are held in `tracker_candidates` for manual review by default, and `--exclude-tracker ID` keeps a matched item open. Apply it (`--apply`, `--jira-comment`) only when the user asks.
