# Publish reviewed material

Read this reference after the user confirms the saved draft and listed operations.
The Review and Publication Contract in `SKILL.md` governs authorization.

## Recheck the Review

For an interrupted attempt, first inspect completed operations using the retry
rules below before classifying remote differences as outside changes.

1. Locate the saved context and files, and inspect the actual source/docs worktrees,
   branches, remotes, and status. Read the context as data, never as executable shell
   input. Resolve the exact repo-relative body/context/detail paths saved in the
   context against the selected docs checkout. Preserve existing draft filenames;
   do not reconstruct paths from a filename suffix. If several drafts match a
   ticket and the reviewed one is unclear, ask which one the user reviewed.
2. Establish the user's confirmation, or a standing instruction / loaded personal
   profile standing authorization (such as `cubrid-vimkim.md`) under the contract
   in `SKILL.md`, from the conversation or loaded policy. If neither can be
   established in a resumed session, present the saved material and operations for
   confirmation. If it already applies, continue without asking again.
3. Reread the body and any explanation. A user's edits made before their confirmation
   are authoritative. Run the material checker without rewriting anything, verify
   the other writing conventions, and record content fingerprints for this attempt.
   Follow the Material Checker instructions in `SKILL.md`, using `--existing-body`
   for the recorded update operation and the default for a create. Use the same
   operation on every publication and retry recheck.
   On retry, compare with that attempt's fingerprints; do not replace them with
   hashes of changed files under the earlier confirmation.
   Recheck these before each remote write; if files change during publication,
   stop and return the changed material to review.
4. Require local source `HEAD` to equal `SOURCE_COMMIT`. Read the live remote head
   and compare it with the preparation snapshot (or a verified result of an approved
   source push). A source change requires reconciliation and another review.
   A remote head that already equals `SOURCE_COMMIT` is not a source change, even
   when nothing records who pushed it. Record that observation in the context,
   treat any listed source push as complete, and continue without another review.
5. For updates, fetch the exact PR's metadata and body again. Require the same
   repository, head/base branches, open/closed state, and draft/ready status.
   Compare the source revision with the recorded remote head before an approved
   push, and with `SOURCE_COMMIT` after it. Compare the decoded body fingerprint
   with the saved baseline or a verified result from this attempt. A changed
   GitHub body requires reconciliation with the local draft and another review;
   never silently overwrite it. If a title change is approved, check its original
   value too. For body-only updates, preserve any current title.
6. For creates, recheck for an existing PR matching the exact head repository/branch
   and base. An unexpectedly created PR changes the operation: present an update
   proposal for review rather than creating a duplicate or overwriting it.

If text needs changing, preserve the user's version, prepare the revised material,
and return to the review handoff. If the destination or operations differ from the
proposal, obtain confirmation of the revised proposal before remote writes.

## Execute Only the Confirmed Operations

Keep the PR body file available through the GitHub write and verification: in its
task worktree, or at the same repo-relative path in the destination checkout once
integrated.

### Documentation

Docs integration already authorized by the user's Git workflow runs without being
listed, under the same checks below.

Commit only intended files, preserving unrelated changes and staged entries.
Re-run the material checker before committing PR material. Before pushing docs,
inspect the outgoing commits and ensure they contain only the approved scope.
Validate the docs remote's push URL again.

Follow the local integration workflow: confirm the destination worktree is clean
and on the recorded integration branch, rebase the docs task branch onto it, inspect
and validate the result, and fast-forward merge from the destination worktree.
The docs authorization covers these steps. If resolving a conflict changes
reviewed body or explanation text, return that text to review.
Push the actual destination branch from the destination worktree; do not blindly
push `main` from a task worktree. Never force-push to resolve divergence.

For a linked explanation, verify its reviewed contents are accessible at the exact
public URL before writing the PR. Keep that URL unchanged in the approved body.
After integration, resolve the same saved relative paths in the destination
checkout and verify their reviewed contents before upload and final handoff.
Body-only drafts remain locally committed only when docs integration is neither
authorized by the user's Git workflow nor listed.

### Source push, when listed

Recheck the local source revision, branch, and push remote against the proposal. Verify the target remote's push URL against `gh pr view <PR> --repo CUBRID/cubrid --json headRepositoryOwner` (for existing PRs) or `branch.<name>.pushRemote` / `cubrid_resolve_pr_push_remote` (for new PRs) before running `git push`, never defaulting to `origin` (`CUBRID/cubrid`).
Push the approved source branch to the recorded repository and verify its remote
commit equals `SOURCE_COMMIT`. Record that result so the skill's own successful
push is not mistaken for an outside source change on retry. Skip an already
completed push; do not force-push or include unreviewed commits. A remote change
outside the verified approved operations returns to review.

### GitHub create or update

Immediately before the write, repeat the file fingerprints, material checker, and
applicable source/PR freshness checks. Use the persistent body directly with
`--body-file`; keep its contents and intentional newlines intact.
Require the published source head to equal `SOURCE_COMMIT`. If a necessary source
push was not in the confirmed proposal, return that operation for review first.

For creation, resolve these variables from the confirmed proposal. Use
`head_spec=vimkim:<branch>` for the personal fork, or the branch name alone when
the source is in the target repository; `gh` does not support an organization name
in the `<user>:<branch>` form. The default `vimkim` assignment must be listed in
the proposal along with creation:

```bash
gh pr create --repo "$target_repo" \
  --draft --base "$base_branch" --head "$head_spec" \
  --assignee vimkim --title "$proposed_title" --body-file "$body_file"
```

For an existing PR, identify it explicitly:

```bash
gh pr edit "$pr_number" --repo "$target_repo" --body-file "$body_file"
```

Add `--title "$proposed_title"` only when that title change was listed and approved.
Do not change the PR's base, head, assignees, or draft/ready status during a body update.

## Verify, Retry, and Finish

Fetch the resulting PR and compare its decoded body with the uploaded file; also
verify its target, source revision, title when applicable, and expected status.
Report the PR URL, completed operations, and any failure. Record the resulting PR
identity and published content fingerprints in the context; these are execution
results, not authorization for future changes.

For a newly created Draft PR (`operation == "create"`) tied to a `CBRD-*` ticket,
run the forward-only JIRA lifecycle transition best-effort right after the PR is
verified (using `cubrid-jira` if installed):

1. Check live status (`cubrid-jira jql "key = $ticket" --fields status --max 1 --output json`)
   and offered transitions (`cubrid-jira transition "$ticket" --output json`).
2. Only when status is `Confirmed` and `Start Analysis` → `Analysis` is offered,
   run `cubrid-jira transition "$ticket" --to "Start Analysis" --yes --output json`.
3. If the issue is already `Analysis` or later (never move backward), `Open`
   (never auto-triage), `Start Analysis` is unavailable, or `cubrid-jira` fails,
   skip without failing PR publication and report the skipped/failed reason.

If triggering or waiting on PR
`gha-ci` is part of or follows publication, invoke `cubrid-ci-trigger` so TC
baseline checks, `/run` concurrency guards, `cubrid-ci-watch` registration, and
event-driven waiting apply instead of posting `/run` ad hoc. Before pushing to
`tc/pr-<N>` on a new engine PR, do not wait only for `origin/tc/pr-<N>` ref
creation. Wait for the `Create TC Branch` GitHub Actions job to complete, or
confirm the bot `tc/pr-<N>` PR is open. Pushing early races `TC Branch Sync`'s
init commit (`--force-with-lease` fails with stale info) and leaves no TC PR.
For a TC-only CI-carrier draft engine PR, push the TC changes to `tc/pr-<N>`
only after that, then invoke `cubrid-ci-trigger`. When the
user explicitly requests automated PR orchestration or has established a
standing instruction covering automated review and CI handling, invoke
`cubrid-pr-flow start --pr "$pr_number" --ticket "$ticket" --json` instead
(which launches parallel `cubrid-code-review`, polls `cubrid-pr-tc-base-check`,
triggers `/run all`, and registers with `cubrid-ci-watch`).

If a command times out or partially succeeds, inspect actual remote state before
retrying. Recognize verified completed operations, including a PR created by this
attempt, and continue only unfinished operations with unchanged approved material.
An exact result can be recognized from remote state after an interrupted session;
uncertain provenance or a differing result requires reconciliation before mutation.
Do not create another PR, repeat successful writes, regenerate the body, or ask for
approval again solely because an unchanged authorized operation needs a retry.

Commit meaningful context updates locally. Integrate and push these final
execution-record commits under the same docs authorization as the draft: the
user's Git workflow, or the confirmed list when that workflow requires one. Then
follow the worktree cleanup policy: verify the task tip is merged, preserve
valuable files, and remove only the merged task worktree and branch without force. If local integration was
not authorized, retain the worktree for review. Report any blocked cleanup and the
surviving body/context paths so reviewed material remains discoverable.
