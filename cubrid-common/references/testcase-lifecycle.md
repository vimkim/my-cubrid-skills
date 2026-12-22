# Let the bot finalize `tc/pr-<N>` after the engine merge (`CUBRIDQA-1742`)

Keep each engine PR's testcase changes on `tc/pr-<engine PR number>` in both `CUBRID/cubrid-testcases` and `CUBRID/cubrid-testcases-private-ex` during development, review, and CI, including TC PRs with no changes. **Never manually merge or close a `tc/pr-<N>` PR**: the `develop` rulesets in both repositories require `tc-sync-bot: merge-guard` (app `cubrid-tc-sync-bot`, no bypass), which is held at `failure` (`Do not merge by hand`) on `tc/pr-*` PRs. When the engine PR merges, `tc-pin.yml` (`app/cubrid-tc-sync-bot`) automatically squash-merges changed `tc/pr-<N>` PRs (appending `Co-authored-by: <engine PR author>`) and `tc-branch-finalize.yml` closes empty ones. `CUBRID/cubrid-testcases-private` is unchanged.

For TC-only changes with no engine code edits targeting `develop` or `feature/**`, follow [TC-only changes (non-`tc/pr-*` PR and optional CI-carrier)](#tc-only-changes-non-tcpr--pr-and-optional-ci-carrier) rather than attempting to manually merge `tc/pr-<N>`.

## Interpret the gate at the right stage

Before acting, inspect the selected base's current TC sync, merge-gate, and finalization workflows. The `develop` and `feature/**` workflows use `TC Merge Gate / Check TC PRs`. Since `CUBRIDQA-1742` (`CUBRID/cubrid#9130`), `Check TC PRs` blocks **only** when the bot would fail to merge after the engine PR (conflict with TC base, TC PR base differing from the engine PR base, or `tc/pr-<N>` holding files absent on the TC base without an open TC PR); empty or behind-base TC PRs pass. Do **not** dismiss `Check TC PRs` failures as "expected until TC merges". Use the [PR approval gate](../SKILL.md#pr-approval-gate) for the engine PR and each changed `tc/pr-<N>` PR before merging the engine PR.

| Observed state | Next action |
|---|---|
| Review is unfinished on the engine PR or a changed `tc/pr-<N>` PR, another applicable CI check is pending or failed, or the current revisions are unverified | Keep the TC PRs open. Finish review, verification, or CI work. (Legacy Draft TC PRs are auto-undrafted by `tc-pin`, though marking changed TC PRs Ready and assigning `hornetmj` is recommended.) |
| `TC Merge Gate / Check TC PRs` reports `FAILURE` on `develop` or `feature/**` | Inspect the gate comment: fix TC conflicts (merge TC base into `tc/pr-<N>`) or TC base mismatch, or push a new commit to the engine PR if a legacy pre-2026-12-17 failure remains (reruns work only within 30 days). |
| The gate cannot read a repository or reports unexplained unlanded content | Report the lookup or content problem. Resolve the uncertainty while preserving the TC branches. |
| `pr-final-merge-handoff plan --pr <N> --json` reports `data.review_ready: true` (reviews complete on the engine PR and every changed `tc/pr-<N>` PR — at least one non-waivable `APPROVED` review from someone other than the engine PR author — and `Check TC PRs` + other applicable CI passed), with no engine merge authorized or executing | Keep TC PRs open. Report readiness for `/cubrid-pr-merge <N>` without merging or closing TC PRs. |
| `develop` PR where required `gha-ci` failed solely from verified PR-unrelated causes (`cubrid-tc-health` `likely_new == 0`, no `build (release)` or lint failure), OR PR only touches `unit_tests/` (lint + local `ctest` passed), OR PR only updates submodule pointers (`cubridmanager`, `cubrid-jdbc`, `cubrid-cci`), with `force-merge-plan` ready (including `Check TC PRs` passing and zero unresolved review threads, even bots) | Keep TC PRs open. Direct the user to `/cubrid-pr-merge <N>` to post a `@mhoh3963` force-merge request comment; the automated script checks every 30 minutes 24/7 (weekdays 07–15 KST for `.github`/`.circleci`/`Jenkinsfile` changes; Teams `@mhoh3963` if urgent) and merges the engine PR, after which `tc-pin` automatically merges changed `tc/pr-<N>` PRs. |
| `pr-final-merge-handoff plan --pr <N> --json` reports `data.review_ready: true` and the engine merge is authorized and ready to execute | Begin the final handoff below (merges only the engine PR; `tc-pin` handles `tc/pr-<N>`). |
| After engine PR merge, `github-actions[bot]` posts `<!-- tc-pin stopped ... -->` on the engine PR | The base branch `tc-pin` table has stopped. Do not manually merge/close `tc/pr-<N>` and do not resolve JIRA yet; fix the conflict or base branch on `tc/pr-<N>` and wait for `tc-pin`'s 5-minute retry. |
| Opening a revert engine PR while the original `tc/pr-<N>` PR still has unmerged changes | Wait until `tc-pin` merges or closes the original `tc/pr-<N>` PR, then re-run the failed `tc-branch-sync` revert job (or follow its manual procedure after 30 days) before merging the revert PR. |

An isolation-related TC gate failure is now a real merge blocker (conflict, base mismatch, or pre-12/17 stale gate). Do not ignore `Check TC PRs` failures or ask the user to manually merge/close `tc/pr-<N>` (human closures within 7 days are automatically reopened by `tc-pin.yml`).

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

`cubrid-pr-flow` runs the same checker before it posts `/run` and blocks CI with `tc_rules_violation` on exit `1`. Commit message warnings (`Add|Stabilize|Revise|Extend|Refactor|Fix testcase for …`, `sql/AGENTS.md`, `shell/AGENTS.md`) apply to the next commit only. Do not rewrite pushed `tc/pr-<N>` history to fix them.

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

**Entry point:** Run this handoff exclusively through the user-invoked `/cubrid-pr-merge <engine PR>` skill (`pr-final-merge-handoff`), which verifies all gates, lints the engine squash commit message, and executes immediately when `plan` is `ready` (zero blockers) without a separate commit-message confirmation step. Write the engine message using the [Squash commit message convention](squash-message.md), never GitHub's default commit list; `tc/pr-<N>` PRs are squash-merged by `tc-pin.yml` using the TC PR title, commit list, and `Co-authored-by`. Outside `/cubrid-pr-merge`, once `pr-final-merge-handoff plan --pr <engine PR> --json` reports `data.review_ready: true` (no blockers other than `engine` squash-message blockers, covering engine and changed TC PR reviews), direct the user to run `/cubrid-pr-merge <engine PR>` rather than requesting ad-hoc merge permission, proposing manual TC-close/merge steps, or running `gh pr merge` directly.

Inside `/cubrid-pr-merge`, `pr-final-merge-handoff` enforces these steps:

1. Recheck the engine PR's current head and base, completed reviews, `Check TC PRs`, and all other applicable CI results. Include required checks and any additional CI the user requested. Confirm that evidence covers the intended engine and TC revisions. Missing, stale, or unexplained results leave the handoff unready.
2. Inspect both testcase repositories' current `tc/pr-N` tips, TC PR diffs, and actual target branches. Apply the approval gate (`cubrid-pr-approval-check --exclude <ENGINE_AUTHOR>`, requiring at least one non-waivable `APPROVED` review), `MERGEABLE` conflict check, unresolved review threads, and unaddressed comments to every changed `tc/pr-<N>` PR (`action == "bot_merge"`). Legacy Draft status or a `Draft:` title prefix on `tc/pr-<N>` emits a warning only (`tc-pin` auto-undrafts before merging). Ignore `tc-sync-bot: merge-guard` (`FAILURE`) on `tc/pr-*` PRs.
3. Re-inspect every changed `tc/pr-<N>` PR live immediately before merging the engine PR (approval, mergeability, unresolved threads, unaddressed comments). Never manually merge or close `tc/pr-<N>` PRs.
4. Recheck the engine head, `Check TC PRs`, `verified_suites`, mergeability, and engine approval checker immediately before the authorized engine squash merge, then merge **only the engine PR** and exit immediately without polling `tc-pin`.
5. After the engine PR merges, `tc-pin.yml` squash-merges changed `tc/pr-<N>` PRs and deletes `tc/pr-<N>`, and `tc-branch-finalize.yml` closes empty ones. In `cleanup` / `followups`, check for any `<!-- tc-pin stopped ... -->` comments (`tc_pin_blocked` -> `hold` blocks `--jira-resolve-fixed` with exit 3) and warn if a changed `tc/pr-<N>` PR is still open.

After the fix lands in `/cubrid-pr-merge` Path A, `/cubrid-pr-merge` automatically runs `pr-final-merge-handoff cleanup --pr <N> --jira-resolve-fixed --apply` (omitting `--jira-resolve-fixed` if other open PRs, open EPIC sub-tasks, or a `tc-pin stopped` notice remain) per the `cubrid-jira` skill's "Resolve an issue after its fix merges" workflow. Elsewhere, recommend or run those transitions with user approval.

## TC-only changes (non-`tc/pr-*` PR and optional CI-carrier)

Because `develop` rulesets block manual merges of `tc/pr-<N>` via `tc-sync-bot: merge-guard` (`failure`) and `tc-branch-finalize.yml` deletes `tc/pr-<N>` when a draft engine PR closes without merging, **never** try to manually merge a `tc/pr-<N>` PR from a CI-carrier draft engine PR.

- **Standard TC-only PR (`develop`, no `gha-ci` needed, or `cubrid-testcases-private` / `release/*`)**: Open a non-`tc/pr-*` PR (such as from a fork or a normal topic branch) directly in the testcase repository. Pass `cubrid-tc-rules-check`, pass the [PR approval gate](../SKILL.md#pr-approval-gate), and—for `CUBRID/cubrid-testcases` / `CUBRID/cubrid-testcases-private-ex` onto `develop`—wait for `tc-pin.yml` (runs every 5 minutes) to mark `tc-sync-bot: merge-guard` = `"OK to merge."` before squash-merging with a message from [Squash commit message convention](squash-message.md).
- **When `gha-ci` verification is needed before merging a TC-only PR**:
  1. Temporarily test the TC changes via a CI-carrier draft engine PR (`CUBRID/cubrid` with one empty commit) + `tc/pr-<N>` and `cubrid-ci-trigger`.
  2. Before merging the TC changes, close the draft carrier engine PR without merging (so `tc-branch-finalize.yml` closes `tc/pr-<N>` and deletes the `tc/pr-<N>` branch), and open a non-`tc/pr-*` PR (e.g., from a fork) with the verified TC commit.
  3. Confirm that the non-`tc/pr-*` PR does **not** share its exact head commit SHA with any open `tc/pr-*` PR (if it ever did, amend/recommit so its head SHA is distinct; GitHub stores one commit status per SHA, so sharing a SHA with an open `tc/pr-*` PR forces `merge-guard` to `failure`), wait for `tc-sync-bot: merge-guard` = `"OK to merge."`, pass the approval gate, and squash-merge the TC PR.
  4. Resolve the JIRA issue per the `cubrid-jira` skill once the TC PR merges.

## Urgent flaky/broken TC quarantine (`shell/_25_unstable`)

- **Shell suite (`CUBRID/cubrid-testcases-private-ex`)**: When CI must be stabilized immediately, move the offending shell TC to `shell/_25_unstable` via a non-`tc/pr-*` PR on `develop` (waiting for `tc-sync-bot: merge-guard` = `"OK to merge."`) and request review from `twkang` and `swi0110` (or verify with a CI-carrier first if needed, then close the carrier and merge the non-`tc/pr-*` PR).
- **Keep the original issue open and restore on fix**: Never close the tracking `CBRD`/`CUBRIDQA` issue when moving a TC to `shell/_25_unstable`. Whoever fixes the TC or engine also restores the TC to its original path as part of the fix.
- **TCR note**: Record `cubrid-tcr note <path> --suite shell --reason unstable --body "..." --ref <PR_URL>` and run `cubrid-tc-health refresh --wait`.
- **SQL and Medium suites (`CUBRID/cubrid-testcases`)**: Do not move failing TCs to an unstable directory; file or track a `CUBRIDQA` (TC defect) or `CBRD` (engine-suspected/borderline) issue directly.
