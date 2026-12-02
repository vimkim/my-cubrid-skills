---
name: cubrid-pr-merge
description: "Show the squash commit messages for a CUBRID engine PR that the user opened and is assigned to, and its tc/pr-N testcase PRs, then on confirmation merge the changed TC PRs, close the unchanged ones, refresh the TC gate, and merge the engine PR."
argument-hint: "<engine PR number>"
disable-model-invocation: true
---

# CUBRID PR Merge

Run the final merge handoff of one `CUBRID/cubrid` PR with squash commit messages that the user reads and confirms first. `pr-final-merge-handoff` performs every GitHub change; this skill writes the messages, shows the whole plan, and runs `execute` only after the user's confirmation in this session.

Take the engine PR number from `$ARGUMENTS`. If it is missing, ask for it.

The handoff covers only an engine PR that the current user (the `gh api user` login) both opened and is assigned to; the author merges anyone else's PR. `pr-final-merge-handoff` enforces this with an `ownership` blocker.

## 1. Load the policy

Read [Workflow policy](../cubrid-common/SKILL.md#workflow-policy), [Testcase lifecycle](../cubrid-common/references/testcase-lifecycle.md#complete-one-final-merge-handoff), and [Squash commit message convention](../cubrid-common/references/squash-message.md). Require `pr-final-merge-handoff` with the `lint-message` subcommand (`pr-final-merge-handoff lint-message --help`) and verify the installed CLI matches the local checkout via `pr-final-merge-handoff install-check`. If missing or stale, stop and tell the user to run `just sync` in `~/gh/my-cubrid-workflow/automations/pr-final-merge-handoff`.

## 2. Inspect the handoff

```bash
pr-final-merge-handoff plan --pr "$PR" --json
```

Read `data.steps`, `data.testcases`, `data.approvals`, `data.ci_evidence`, `data.review_threads`, `data.review_ready`, `data.message_blockers`, and `data.blockers`. When `data.review_ready` is `true`, only `data.message_blockers` remain and Step 3 can proceed directly; otherwise handle `data.message_blockers` and `unresolved review thread(s)`:

- `squash message required (--message KEY=FILE)` (`data.message_blockers`) names one pull that the handoff merges and the `KEY` for its message. Step 3 writes it.
- `unresolved review thread(s)` means GitHub will refuse that merge (`All comments must be resolved`). Settle this before any testcase PR changes, because the handoff merges the TC PRs first. The user resolves review threads personally; agents reply and leave them unresolved ([Review thread ownership](../cubrid-common/references/cubrid-vimkim.md#review-thread-ownership)). For each entry in `data.review_threads`, show the user its PR, path, first author, URL, and whether the latest reply addresses it:

  ```bash
  gh api graphql -f query='query($id: ID!) { node(id: $id) { ... on PullRequestReviewThread { comments(last: 3) { nodes { author { login } body } } } } }' -f id="$THREAD_ID"
  ```

  For replied Greptile threads, offer `resolve-greptile-comments`: it requests a Greptile re-review so Greptile resolves its own threads. Ask the user to resolve every other answered thread on GitHub, then run the plan again. Only when the user explicitly asks in this session to resolve a named thread for them, resolve that thread alone:

  ```bash
  gh api graphql -f query='mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) { thread { isResolved } } }' -f id="$THREAD_ID"
  ```

  A thread without an answer goes back to the user; the skill ends until it is addressed.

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

Pass only the keys from step 2. Require `ready` with no blockers and an empty `review_threads`. Record the `fingerprint` line as `$FINGERPRINT`. It digests what the confirmation covers: each pull's head and action, every squash message, and the waivers. Show the user, in this order:

1. The approval checker output for every PR.
2. Each squash message exactly as it will land, labeled with its repository and PR number.
3. The steps: each TC merge, each TC close (0 changed files), the `TC Merge Gate / Check TC PRs` rerun, and the engine merge.

Ask the user to confirm. When the user asks for a change, edit the file, run `lint-message` and the plan again, and show the changed message and the new `$FINGERPRINT` before asking again. The confirmation covers the messages and steps shown; a changed engine head, TC content, approval, or blocker needs a new plan and a new confirmation.

## 5. Execute

After the user confirms, run once:

```bash
pr-final-merge-handoff execute --pr "$PR" --yes --expect-fingerprint "$FINGERPRINT" --message engine="$ENGINE_FILE" --message cubrid-testcases="$TC_FILE"
```

Use the same `--message` and `--waive-reviewer` arguments as the confirmed plan. The confirmation can come long after the plan, so `execute` inspects all three repositories again first and stops before any GitHub change when the handoff is not `ready` (for example, a TC PR that now conflicts) or its fingerprint differs from `$FINGERPRINT` (a push, a message edit, or a waiver change after confirmation). Either stop goes back to step 4 for a new plan and a new confirmation. Other PRs landing on a target branch do not change the fingerprint; each merge instead requires live mergeability. During execution, the tool reruns the approval checker before each change, merges with the confirmed title and body, waits for a passing gate rerun, and stops when a pull changes or becomes unmergeable.

## 6. Report

Report each journal entry (`merged` with its squash SHA, `closed`, gate `passed`) and confirm the engine PR state with `gh pr view "$PR" --repo CUBRID/cubrid --json state,mergeCommit`. On failure, report which TC changes already landed and the remaining blocker from the tool output; keep the remaining branches and run a new plan before any retry.

Then show the cleanup preview:

```bash
pr-final-merge-handoff cleanup --pr "$PR" --jira-resolve-fixed
```

It walks each ticket to `Resolved` (`Fixed`) per the `cubrid-jira` skill's "Resolve an issue after its fix merges" workflow: it derives `guava` for `develop` PRs and accepts `--fix-version VERSION` for other base branches (for tickets lacking `Fix Version/s`). Multi-ticket work-tracker items are held in `tracker_candidates` for manual review by default, and `--exclude-tracker ID` keeps a matched item open. Apply it (`--apply`, `--jira-comment`) only when the user asks.
