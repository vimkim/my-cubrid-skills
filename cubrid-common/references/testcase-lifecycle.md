# Preserve TC isolation until the engine merge

Keep each engine PR's testcase changes on `tc/pr-<engine PR number>` in both `CUBRID/cubrid-testcases` and `CUBRID/cubrid-testcases-private-ex`. Keep the associated TC PRs open during development, review, and CI, including TC PRs with no changes. Finalize them only in the last handoff immediately before the engine PR merge.

For TC-only changes with no engine code edits targeting `develop` or `feature/**`, follow [TC-only changes (CI-carrier draft engine PR)](#tc-only-changes-ci-carrier-draft-engine-pr) instead of opening a standalone PR directly in a testcase repository.

## Interpret the gate at the right stage

Before acting, inspect the selected base's current TC sync, merge-gate, and finalization workflows. The `develop` workflow uses `TC Merge Gate / Check TC PRs`. Do not assume that feature or release bases use the same gate. Use the [PR approval gate](../SKILL.md#pr-approval-gate) for the engine PR and each TC PR that needs a merge.

| Observed state | Next action |
|---|---|
| Review is unfinished on the engine PR or a changed TC PR, a changed TC PR is still draft, another applicable CI check is pending or failed, or the current revisions are unverified | Keep the TC PRs open. Finish review, ready-for-review status, verification, or CI work. |
| The TC gate reports open TC PRs while review or other CI continues | Report the gate as deferred to the final merge handoff. Do not ask the user to close or merge TC PRs now. |
| The gate cannot read a repository or reports unexplained unlanded content | Report the lookup or content problem. Resolve the uncertainty while preserving the TC branches. |
| `pr-final-merge-handoff plan --pr <N> --json` reports `data.review_ready: true` (reviews complete on the engine PR and every changed TC PR — ready for review, with at least one non-waivable `APPROVED` review from someone other than the engine PR author — and other applicable CI passed), with no engine merge authorized or executing | Keep TC PRs open. Report readiness for `/cubrid-pr-merge <N>` without requesting TC closure now. |
| `develop` PR where required `gha-ci` failed solely from verified PR-unrelated causes (`cubrid-tc-health` `likely_new == 0`, no `build (release)` or lint failure), OR PR only touches `unit_tests/` (lint + local `ctest` passed), OR PR only updates submodule pointers (`cubridmanager`, `cubrid-jdbc`, `cubrid-cci`), with `force-merge-plan` ready (including zero unresolved review threads, even bots) | Keep TC PRs open (`Check TC PRs` failure is expected and ignored). Direct the user to `/cubrid-pr-merge <N>` to post a `@mhoh3963` force-merge request comment; the automated script checks every 30 minutes 24/7 (weekdays 07–15 KST for `.github`/`.circleci`/`Jenkinsfile` changes; Teams `@mhoh3963` if urgent) and merges changed TC PRs first, then the engine PR. |
| `pr-final-merge-handoff plan --pr <N> --json` reports `data.review_ready: true` (reviews complete on the engine PR and every changed TC PR, and all other applicable CI passed), and the engine merge is authorized and ready to execute | Begin the final handoff below. |

An isolation-related TC gate failure is not a regression-suite failure. Report both the observed gate result and its deferred action. Do not call the PR fully green or mergeable while this gate remains blocked. A status request, CI trigger, or CI analysis does not authorize TC finalization or an engine merge.

## Write a TC by the testcase repo rulebook

Each testcase repository has its own rulebook, and it overrides this collection, the neighboring TCs, and any skill's older convention. A Claude or Codex session loads a repository's `AGENTS.md` or `CLAUDE.md` only for files under its working directory. A session that runs in the engine worktree and writes TCs with Bash or `cp` never loads them: CUBRID/cubrid-testcases#4582 was rejected for this reason (CBRD-28051).

1. Before you write or change a TC, use Read on these files of the testcase checkout, even when another session wrote them into memory:
   - SQL (`CUBRID/cubrid-testcases`): `AGENTS.md`, `sql/AGENTS.md`, `sql/rules/test-perspectives.md`, `sql/rules/writing-rules.md`.
   - Shell (`CUBRID/cubrid-testcases-private-ex`): `AGENTS.md`, `shell/AGENTS.md`, `shell/rules/test-perspectives.md`, `shell/rules/writing-rules.md`.
   - Medium: `medium/AGENTS.md` and `medium/rules/` when they exist.
2. Follow the rulebook when it differs from a neighboring TC. Most existing SQL TCs predate it: only about 2% of them have `evaluate 'Case N: ...';` labels.
3. Before each commit or push to `tc/pr-<N>`, run the format checker on the branch. Set `CUBRID_COMMON_DIR` to the directory containing `SKILL.md` (`~/my-cubrid/bin/cubrid-tc-rules-check` runs the installed copy):

   ```bash
   "$CUBRID_COMMON_DIR/scripts/cubrid-tc-rules-check" --repo "$TC_CHECKOUT" --branch "tc/pr-$PR_NUMBER" [--base origin/<engine PR base>]
   ```

   It checks each `sql/**/cases/*.sql` that the branch adds or changes against its merge-base with the base (default `origin/develop`). It checks the header block, the `Coverage:` numbering, the `evaluate` labels, the labels in the answer file, the statement and comment forms, the control lines, the file pairs, and the encoding. Exit `0`: no error (warnings print). Exit `1`: fix each error, then regenerate the answer files with CTP. Exit `2`: the checker could not run. Fix that before you push. `--json` prints one object for tools. The checker does not check shell or medium TCs yet; it lists them as `skipped`.
4. A changed old TC (status `M`) also gets the checks (writing-rules "Changing an existing TC"). Use `--waive <path>:<reason>` only when the user approves that waiver, and put the reason in the TC PR body. For the `cubrid-pr-flow` gate, add the same waiver to its `config.json` as `"tc_rules_waivers": {"<PR>": ["<path>:<reason>"]}`.
5. Put the checker's summary line in the TC PR evidence. A passing run proves the format only. Check by reading that the labels and Coverage match what each query and its answer file show, that the TC exercises the bug path, and that its placement, file split, and any known wrong results follow the rulebook. The self-review covers these points too.

`cubrid-pr-flow` runs the same checker before it posts `/run` and blocks CI with `tc_rules_violation` on exit `1`. Commit message warnings (`Add sql testcase for …` / `Revise testcase for …`, `sql/AGENTS.md`) apply to the next commit only. Do not rewrite pushed `tc/pr-<N>` history to fix them.

## Push TC branches against pinned CI

`pr-final-merge-handoff` pins CI evidence to the engine head and to both `tc/pr-<N>` heads that a run actually tested. Treat every `tc/pr-<N>` push as a change that needs CI:

- A push to either `tc/pr-<N>` after a run makes that run stale for the final handoff (`run <id> did not test the pinned engine and testcase revisions`). This holds even when the run passed and the pushed content already exists on `develop`. Before the push, name the run that will cover the new TC heads; report a TC push as needing that run.
- To pick up testcase fixes that landed on `develop`, sync instead of cherry-picking: merge `origin/develop` into both `tc/pr-<N>` branches. When the engine head lags `develop`, also bring the engine branch level with `develop` (a non-force merge unless the user asks for a rebase), then run `/run all`. A merge whose content equals `develop` keeps the TC PR at `changed_files: 0`. A cherry-pick of `develop` commits makes the TC PR carry changes (`changed_files > 0`), so it then needs ready-for-review status and an approval under the approval gate.

### Resetting a `tc/pr-<N>` branch to its base

- **Never force-push a bare base SHA** (such as `origin/develop` or `origin/<base>`) to `tc/pr-<N>`. When `head == base` (`0` commits ahead), GitHub immediately auto-closes the TC PR, breaking TC isolation and flipping `TC Merge Gate / Check TC PRs` to pass prematurely.
- When resetting `tc/pr-<N>` to drop stale commits onto `<base>` (only with explicit authorization for the force-with-lease push), create one empty init commit on top of `<base>` and push that commit atomically in a single push:

  ```bash
  init_sha=$(git commit-tree "<base>^{tree}" -p "<base>" -m "chore: Initialize TC branch for PR #<N>")
  git push origin --force-with-lease="refs/heads/tc/pr-<N>:<old_tip>" "$init_sha:refs/heads/tc/pr-<N>"
  ```

- If a bare-base push already caused GitHub to auto-close the TC PR, push the empty init commit on top of `<base>` to `tc/pr-<N>` first, then reopen the PR with `gh pr reopen <tc_pr> --repo <tc_repo>`.

## Complete one final merge handoff

This handoff applies only to an engine PR that the current user both opened and is assigned to ([PR approval gate](../SKILL.md#pr-approval-gate)). For anyone else's PR, report review and CI readiness and leave the merge to its author.

**Entry point:** Run this handoff exclusively through the user-invoked `/cubrid-pr-merge <engine PR>` skill (`pr-final-merge-handoff`), which verifies all gates, lints every squash commit message, and executes immediately when `plan` is `ready` (zero blockers) without a separate commit-message confirmation step. Each merge uses a message from the [Squash commit message convention](squash-message.md), never GitHub's default commit list. Outside `/cubrid-pr-merge`, once `pr-final-merge-handoff plan --pr <engine PR> --json` reports `data.review_ready: true` (no blockers other than squash messages, covering engine and changed TC PR reviews), direct the user to run `/cubrid-pr-merge <engine PR>` rather than requesting ad-hoc merge permission, proposing a manual TC-close/merge sequence, or running `gh pr merge` directly.

Inside `/cubrid-pr-merge`, `pr-final-merge-handoff` enforces these five steps:

1. Recheck the engine PR's current head and base, completed reviews, and all other applicable CI results. Include required checks and any additional CI the user requested. Confirm that evidence covers the intended engine and TC revisions. Missing, stale, or unexplained results leave the handoff unready.
2. Inspect both testcase repositories' current `tc/pr-N` tips, TC PR diffs, and actual target branches. Apply the approval gate to every planned merge immediately before changing either TC PR. Because the user directly invoked `/cubrid-pr-merge`, proceed directly once `plan` reports `ready: true` (zero blockers), stopping only when a blocker requires user input.
3. Rerun the approval checker immediately before each TC merge and show the result. Merge TC PRs carrying changes into their intended testcase targets once the gate is satisfied (with at least one `APPROVED` review from someone other than the engine author, passing `--exclude <ENGINE_AUTHOR>`; waivers cannot replace it and can only lift additional blocked reviewers). Close a TC PR without merging only after proving it has no unlanded changes. A closed TC PR alone does not prove that its content landed.
4. Refresh the applicable TC gate. For `develop`, rerun `TC Merge Gate / Check TC PRs` and verify its fresh verdict for the current engine head. A rerun of unrelated CI does not rejudge this gate. Confirm that neither testcase branch retains unlanded changes.
5. Recheck the engine head, mergeability, and applicable checks. Rerun the approval checker and show the result immediately before the authorized engine merge. A changed head, changed TC content, or new blocker returns the task to verification. Another PR landing on `develop` alone does not, while the engine PR stays mergeable.

GitHub does not provide a transaction across these repositories. Prepare and verify all checks before step 3 to keep the handoff close to atomic. `execute` re-inspects every repository immediately after `plan` and requires the verified plan's fingerprint, so a conflict or push that appears between `plan` and `execute` stops the handoff before any TC change. If the engine merge fails or must wait after TC finalization, report which TC changes already landed and the remaining blocker. Preserve the remaining branches and reassess readiness before retrying. Do not claim continued isolation or automatically revert published TC changes.

The engine's TC finalizer can close remaining TC PRs and delete `tc/pr-N` after the engine PR closes. Preserve changed cases through the TC merge before relying on that cleanup.

After the fix lands in `/cubrid-pr-merge` Path A, `/cubrid-pr-merge` automatically runs `pr-final-merge-handoff cleanup --pr <N> --jira-resolve-fixed --apply` (omitting `--jira-resolve-fixed` if other open PRs or open EPIC sub-tasks remain) per the `cubrid-jira` skill's "Resolve an issue after its fix merges" workflow. Elsewhere, recommend or run those transitions with user approval.

## TC-only changes (CI-carrier draft engine PR)

`gha-ci` runs only against an open `CUBRID/cubrid` PR targeting `develop` or `feature/**` and checks out `tc/pr-<engine PR number>` from both `CUBRID/cubrid-testcases` and `CUBRID/cubrid-testcases-private-ex`. A standalone PR opened directly in a testcase repository has no linked `CUBRID/cubrid` PR or `tc/pr-<N>` branch, so `gha-ci` cannot test it directly. Use a CI-carrier draft engine PR for TC-only changes targeting `develop` or `feature/**`. Bases without `TC Branch Sync` or `gha-ci` (such as `release/*` backports) remain standalone TC-repository PRs unless the user instructs otherwise.

1. **Create a CI-carrier draft engine PR**: Create a ticket branch off `origin/<base>` (`develop` or `feature/<name>`) in `CUBRID/cubrid` (for example, `CBRD-NNNNN` or `CBRD-NNNNN-<summary>`; skip build setup such as `cubrid-worktree create <branch> --base origin/<base> --no-prepare` because no engine files change). Record one empty commit (`git commit --allow-empty -m "[CBRD-NNNNN] ..."`) so GitHub accepts the PR. Prepare and, after user confirmation, open a **draft** PR in `CUBRID/cubrid` targeting `<base>` via `cubrid-pr-create`. State clearly in `Remarks` that the draft engine PR exists only to provision `tc/pr-<N>` and run `gha-ci`, that only the TC PR will be merged, and that the draft engine PR will be closed without merging.
2. **Wait for `TC Branch Sync` and push TC changes to `tc/pr-<N>`**: Opening the draft engine PR triggers `TC Branch Sync` (`tc-branch-sync.yml`), which creates `tc/pr-<N>` (with an empty init commit) and a draft TC PR in both `CUBRID/cubrid-testcases` and `CUBRID/cubrid-testcases-private-ex` (branching from `<base>`, falling back to `develop` when `<base>` does not exist in a TC repository). Wait for `TC Branch Sync` to finish and verify the created `tc/pr-<N>` branches and PRs. In each affected TC repository, fetch `origin`, apply and commit the TC changes on top of `origin/tc/pr-<N>`, and push to `origin tc/pr-<N>` once push authorization is established. Update the changed TC PR's title and body, mark it ready for review, and request review from someone other than the engine PR author; leave any unchanged TC PR as draft.
3. **Verify with `cubrid-ci-trigger`**: Trigger `gha-ci` on the draft engine PR (`CUBRID/cubrid#<N>`) via `cubrid-ci-trigger` (such as `/run <affected-suite>` or `/run all` for the first run, and `/run rerun <run-id>` for subsequent TC-only edits under `cases/` or `answers/` on the same engine head). Expect `TC Merge Gate / Check TC PRs` to report blocked while TC PRs remain open; this does not block closing the draft engine PR because the engine PR is never merged.
4. **Approve and merge ONLY the changed TC PR(s), then close the engine PR**: Apply the [PR approval gate](../SKILL.md#pr-approval-gate) (`cubrid-pr-approval-check --exclude <ENGINE_AUTHOR>`, requiring at least one non-waivable `APPROVED` review) to every TC PR carrying changes before requesting merge permission and again immediately before each TC merge. **Always merge the approved changed TC PR(s) first, before closing the draft engine PR.** Squash-merge each with a message from the [Squash commit message convention](squash-message.md) (`gh pr merge <n> --squash --subject "<title>" --body-file <body>` after `pr-final-merge-handoff lint-message`). Once every changed TC PR is merged, close the draft engine PR without merging (`gh pr close <N> --repo CUBRID/cubrid`); do not merge the empty-commit engine PR.
5. **Automatic cleanup**: Closing the engine PR triggers `TC Branch Finalize` (`tc-branch-finalize.yml`), which closes any remaining open draft TC PR (the unchanged repository's draft PR) and deletes `tc/pr-<N>` in both testcase repositories. Closing the engine PR before merging a changed TC PR closes that TC PR unmerged and deletes `tc/pr-<N>`, losing unlanded TC changes. Once the changed TC PR has merged, resolve the JIRA issue per the `cubrid-jira` skill's "Resolve an issue after its fix merges" workflow.

## Urgent flaky/broken TC quarantine (`shell/_25_unstable`)

- **Shell suite (`CUBRID/cubrid-testcases-private-ex`)**: When CI must be stabilized immediately, move the offending shell TC to `shell/_25_unstable` via PR (using the CI-carrier draft engine PR workflow on `develop`) and request review from `twkang` and `swi0110`.
- **Keep the original issue open and restore on fix**: Never close the tracking `CBRD`/`CUBRIDQA` issue when moving a TC to `shell/_25_unstable`. Whoever fixes the TC or engine also restores the TC to its original path as part of the fix.
- **TCR note**: Record `cubrid-tcr note <path> --suite shell --reason unstable --body "..." --ref <PR_URL>` and run `cubrid-tc-health refresh --wait`.
- **SQL and Medium suites (`CUBRID/cubrid-testcases`)**: Do not move failing TCs to an unstable directory; file or track a `CUBRIDQA` (TC defect) or `CBRD` (engine-suspected/borderline) issue directly.
