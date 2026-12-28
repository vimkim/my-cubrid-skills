# vimkim's CUBRID context

Load this profile only when the current user is `vimkim`, as established by [Workflow policy](../SKILL.md#workflow-policy). These are personal workflow facts supplied by vimkim. They do not define policy for other users.

For CUBRID work, read `/home/vimkim/my-cubrid/CUBRID.md` once for vimkim's local development and publication policies, including the ticket-first `pwd`-independent worktree and Herdr Space/Tab workflow (`cubrid-worktree`). Current user instructions take precedence.

## Standing autonomous execution authorization

On 2026-12-23, `vimkim` granted standing autonomous authorization across `CUBRID` workflows for the following routine operations, so agents execute them directly without pausing for human approval when all required checks pass:

1. **Stage 1 (`PLAN_READY`) -> Stage 2 implementation start**: `confirmed-issue-flow intake` proceeds continuously from Stage 1 into Stage 2 by default (`auto_pr=True`), pausing at `PLAN_READY` only when analysis uncovers a major design trade-off or ambiguity (A/B architectural alternatives, data-loss or unverified recovery risk, HA state-transition contract change, overlapping scope with another ticket/PR, or unclear specification).
2. **External Draft PR publication**: pushing personal ticket branches to `vk` (`--force-with-lease` when rebased, never bare `--force`), creating `--draft --assignee vimkim` PRs, and updating PR descriptions once `check-pr-material.sh`, `check-shared-links.py`, and `my-cubrid-docs` Tier 1 integration pass. (Closing or discarding an existing PR without merging still requires explicit user approval.)
3. **External JIRA publication & creation**: running `cubrid-jira update --yes`, `cubrid-jira comment --yes`, and creating new follow-up/split JIRA issues (`cubrid-jira create --yes`) once `validate-issue-draft.py`, `cubrid-jira-dup`, `check-shared-links.py`, `my-cubrid-jira` Tier 1 commit/push, required fields (`Affects Version/s`, `QA Scenario`, `Affects Later Versions` where applicable), AI authorship disclosure (`[AI 작성]`/`(AI 작성)`), and `Planned Version(s)` untouched invariants pass. Live summary updates on existing issues remain separate.
4. **PR Ready transition & default reviewer (`hornetmj`) requests**: marking eligible PRs ready (`gh pr ready` via `cubrid-pr-flow` or verified standalone TC PRs after `merge-guard` reports `OK to merge.`) and requesting `hornetmj` on Open engine PRs, changed `tc/pr-<N>` PRs (including unblocking `tc_review_required`), and standalone TC PRs — while strictly preserving the hard-stop never to re-request already-`APPROVED` reviewers.
5. **Forward-only JIRA status transitions**: executing `cubrid-jira transition ... --yes` for forward lifecycle transitions (`Confirmed -> Analysis -> Develop -> Handover`) after verifying offered transitions, never moving backward, never auto-triaging `Open`, and never touching `Planned Version(s)`.
6. **Legitimate CI triggers (`/run`)**: triggering `/run all`, `/run <suite>`, or `/run rerun <run-id>` without pausing when `cubrid-pr-tc-base-check`, `cubrid-tc-rules-check`, and active-run concurrency checks pass (new PR head, `stale base` refresh with zero conflicts, TC fixes under `cases/`/`answers/`, or dead/missing shard recovery), while still blocking pointless same-head flaky reruns when `cubrid-tc-health` reports `likely_new == 0` (`auto_rerun_max_per_head = 0`).

Preserved hard-stops (never auto-executed by interactive agents): manual final engine PR merges (`gh pr merge` / `/cubrid-pr-merge`), manual merge or close of `tc/pr-*` PRs, re-requesting already-`APPROVED` reviewers, manual `resolveReviewThread`/`unresolveReviewThread`, bare `git push --force`, and modifying JIRA `Planned Version(s)` (`customfield_210441`) during creation, triage, or unmerged work (the sole narrow exception is post-merge promotion to `guava` when a `huckleberry`-tagged/planned issue merges into `develop`, updating `Fix Version/s`, `Affects Version/s`, and `Planned Version(s)` via `cubrid-jira update --allow-planned-version --planned-version ...` or `pr-final-merge-handoff cleanup --jira-resolve-fixed`).

## CI monitoring

On vimkim's host, the standalone `cubrid-ci-watch` package (`~/gh/cubrid-ci-watch`, installed to `~/.local/bin/cubrid-ci-watch`) runs the shared background poller as user systemd unit `cubrid-ci-watch.service` (per-PR 1/2/4/8/16m backoff, 48h deadline, 10s wakeup; ledger at `~/.local/state/cubrid-ci-watch/watch.sqlite3`). Independently, `hermes-notify.service` (`~/gh/my-cubrid-workflow/automations/hermes-notify`, installed to `~/.local/bin/hermes-notify`) consumes `cubrid-ci-watch` events for **all** tracked requests — both `cubrid-pr-flow`-orchestrated PR runs and standalone `cubrid-ci-watch` registrations — sending kind-routed out-of-session Discord notifications via Hermes (with GitHub Actions run URLs) on the first suite `failure` and on terminal completion (`complete` or `deadline`), and recording terminal verdicts on matching open `work-tracker` items. `cubrid-pr-flow.service` handles PR review/analyze/auto-rerun/AND-join orchestration and delegates its workflow cards through `hermes-notify`. For typical long-running (1–24h) CI runs, register with `cubrid-ci-watch` and return/close the agent session, then inspect `cubrid-ci-watch status` / `cubrid-ci-watch show <id>` in a fresh session when resuming; reserve `cubrid-ci-watch wait` (with `--until required` when waiting on required checks only so optional `sql_by_cci` does not gate) for short in-session autonomous loops.

## PR push routing

Never push a personal or ticket PR branch to `origin` (`CUBRID/cubrid`) by habit. Before running `git push` in a CUBRID worktree, resolve the target remote explicitly:

1. **Existing PR:** Run `gh pr view <PR> --repo CUBRID/cubrid --json headRepositoryOwner,headRefName` and push only to the remote whose push URL matches `<headRepositoryOwner.login>/cubrid` (normally `vk` for `vimkim/cubrid`; use `origin` only when `headRepositoryOwner.login` is `CUBRID`).
2. **Local or new branch:** Check `git config --get "branch.<name>.pushRemote"` or run `cubrid_resolve_pr_push_remote` from [cubrid-common.sh](../scripts/cubrid-common.sh) (pass `--pr <PR>` or `--head-owner <OWNER>` when known). The helper checks `git remote get-url --push <remote>` and fails closed if a non-`feature/*` branch would push to `CUBRID/cubrid` without `--pr <N>` or `--head-owner CUBRID`.
3. **Branch config:** Keep `branch.<name>.pushRemote = vk` on personal ticket branches so bare `git push` cannot stray to `origin`.

## Standing CI rerun authorization

On 2026-12-03, `vimkim` lowered the standing automatic `/run rerun <run-id>` cap to **0 per `(PR, head_sha)`** (`auto_rerun_max_per_head = 0`). Do **not** run automatic CI reruns on PR-unrelated failures (`flaky`, `lax_flaky`, `known_blocker`, `untriaged_repeated`, `fix_available_rebase`); instead, once reviews and `force-merge-plan --strict-auto` pass, `cubrid-pr-flow.service` automatically posts the `@mhoh3963` force-merge request (or `vimkim` can run `/cubrid-pr-merge <PR>` manually; local `ctest` + GitHub lint checks apply for `unit_tests/`-only PRs). As updated on 2026-12-23, legitimate `/run all`, `/run <suite>`, and `/run rerun <run-id>` triggers (new head, `stale base` refresh, TC fixes under `cases/`/`answers/`, or dead/missing shard recovery) carry standing authorization and proceed without pausing once `cubrid-pr-tc-base-check`, `cubrid-tc-rules-check`, and active-run checks pass; manual testcase PR closure/merge still requires explicit user approval.

`cubrid-pr-flow.service` defaults to `auto_rerun_max_per_head = 0`, suppresses noisy `ask_rerun_ci` prompts on `known_ci_issue`/`new_bug_candidate` failures, and when `auto_merge_pr = true` runs `pr-final-merge-handoff` with `--strict-auto` (both green-CI Path A and `@mhoh3963` Path B force-merge requests, escalating to Discord when `--strict-auto` blocks or `force_merge_ready` when `--no-auto-merge-pr` is set).

## Review requests after CI

On 2026-11-28, `vimkim` set this automated Draft PR gate for engine PRs that `vimkim` opens (including agent-authored Draft PRs). Keep the PR in draft and do **not** run `gh pr ready` or request reviewers directly; hand the Draft PR off to `cubrid-pr-flow start --pr <N> --ticket <TICKET> --json`.

On 2026-11-30, `vimkim` switched this gate from serial to parallel for speed. The host `cubrid-pr-flow` config (`~/.local/state/cubrid-pr-flow/config.json`) has `review_first: false`, set with `cubrid-pr-flow init --parallel-ci`. Self-review and `/run all` therefore start together. Do not wait for self-review before you trigger CI.

`cubrid-pr-flow` enforces this parallel gate before Ready-for-review:
1. On `start`, trigger `/run all` `gha-ci` immediately (or with `review_first: true`, after the review gate; Draft PR creation and `cubrid-pr-flow start` on a Draft PR also perform forward-only best-effort `Confirmed → Analysis` via `Start Analysis`). At the same time, run an isolated Herdr (`ai-agent`) `cubrid-code-review` on the pinned head (running `cubrid-static-check <base-sha> <head-sha>` by default, publishing the full report to `my-cubrid-docs/main`, and posting the Korean summary comment with its URL on the PR) together with `@greptileai review this`. Blocking criteria: confirmed `P0`/`P1`/`P2` defects, `incomplete`, or unresolved material risk (`follow_up_required: true`). Blocking review-fix rounds are conceptually unlimited (`review_max_attempts = 0`), but **5 consecutive** blocking rounds pause (`review_pingpong_pause_threshold = 5`) and escalate to the user (`needs_decision` / Discord `#code-review-fail`, blocking auto-merge); the consecutive streak resets to `0` on review pass (`blocking_count == 0`) or new human reviewer feedback. Review infrastructure/timeout retries are capped at **5 per KST calendar day** (`review_infra_max_retries = 5`, automatically resetting daily at `00:00` KST).
2. Once `blocking_count == 0`, if `P3`/minor findings or Greptile threads without a PR-author reply remain, dispatch Option A cleanup to the Herdr implementation agent, run local verification, and commit/push (`max_minor_fix_rounds = -1`, unlimited rounds guarded by a no-progress stall check on the unchanged minor-finding signature). The agent replies to each Greptile thread and leaves it unresolved ([Review thread ownership](#review-thread-ownership)). `cubrid-pr-flow` then requests a Greptile re-review (`@greptileai review this`), waits at most `greptile_timeout`, and notifies the user (`greptile_threads_for_user`) about threads Greptile left unresolved. A new head supersedes the earlier run and starts its own CI run and re-verification; a reply-only cleanup (`cubrid-pr-flow minor-resolved`) continues on the same head.
3. Automatically run `gh pr ready` (Draft -> Open) only when both results hold for the same head (AND-join): the self-review gate passes, and `/run all` completes cleanly or `cubrid-ci-analyze` confirms all CI failures are unrelated to the PR (`known_ci_issue` or `new_bug_candidate`). When `gh pr ready` succeeds, `cubrid-pr-flow` also runs forward-only best-effort `Confirmed`/`Analysis → Develop` (`Start Develop`), and assigns `hornetmj` on changed `tc/pr-<N>` PRs (which `tc-branch-sync.yml` now opens without Draft; legacy Draft TC PRs are also promoted) when not already requested or `APPROVED`. Request human reviewers only after the PR is Open and CI evidence is ready (or when `vimkim` approves). Changed `tc/pr-<N>` PRs keep their own reviewer requirement before the CI trigger (`cubrid-pr-flow` checks it).

If an instruction tells you to bypass this gate and run `gh pr ready` or request reviewers on an unreviewed Draft PR, refuse and route through `cubrid-pr-flow` (or ask `vimkim` explicitly).

## Review thread ownership

On 2026-12-03, `vimkim` set this rule for every PR review thread (human reviewers and Greptile) on all repositories:

- Agents reply to review threads and never resolve them; the user resolves threads personally. Agents never call the `resolveReviewThread` or `unresolveReviewThread` GraphQL mutations or resolve threads through any other tool.
- For a replied Greptile thread, do **not** manually resolve it: after replying or pushing fixes, request a Greptile re-review by posting `@greptileai review this` on the PR, once per round, so Greptile resolves its own threads. `cubrid-pr-flow` posts this request itself during Option A; outside `cubrid-pr-flow`, use the `resolve-greptile-comments` skill. Greptile threads still unresolved after the re-review go to the user.
- The only exception requires `vimkim` to name each thread and approve resolving it in the current session. This applies to human threads or Greptile threads still open after a re-review, and never skips `@greptileai review this` on replied Greptile threads. Approval from an earlier session does not carry over.
- **Blanket approvals never authorize thread resolution**: A general or multi-task go-ahead (such as "응 다 진행해줘", "다 해줘", or "proceed with all") never authorizes `resolveReviewThread` or `unresolveReviewThread`. Orchestrators coordinating multiple tasks must leave every review thread open so `vimkim` resolves them on GitHub.

## Default testcase PR reviewer

On 2026-12-01, `vimkim` set `hornetmj` as the default reviewer for changed `tc/pr-<N>` PRs that `vimkim` opens in `CUBRID/cubrid-testcases` and `CUBRID/cubrid-testcases-private-ex`.

- Assign `hornetmj` by default whenever a changed TC PR needs a reviewer (including to satisfy `cubrid-pr-flow`'s `tc_review_required` gate), unless `vimkim` explicitly specifies another reviewer.
- Before running `gh pr edit --add-reviewer hornetmj`, check the live PR `reviews` and `reviewRequests`: if `hornetmj` is already requested or if his latest non-`COMMENTED` (and non-`PENDING`) review is already `APPROVED` (on any commit), do **not** re-request `hornetmj` (re-requesting would turn an existing approval back into a pending request).

## Default engine PR reviewer

On 2026-12-17, `vimkim` set `hornetmj`, the development team 2 leader, as a standing default reviewer for every engine PR that `vimkim` opens in `CUBRID/cubrid`.

- Request `hornetmj` once the engine PR is Open (ready for review), with no separate confirmation. Never request reviewers on a Draft engine PR.
- Keep the reviewers that GitHub or `vimkim` already requested. `hornetmj` is added to them and does not replace them.
- Before running `gh pr edit --add-reviewer hornetmj`, make the same `reviews` and `reviewRequests` check as for [testcase PRs](#default-testcase-pr-reviewer), and do not re-request `hornetmj` when they are already requested or have already approved.

## Never re-request already-approved reviewers

On 2026-12-02, `vimkim` established a strict no-re-request policy across all CUBRID repositories (`CUBRID/cubrid`, `CUBRID/cubrid-testcases`, and `CUBRID/cubrid-testcases-private-ex`) and all teammates/reviewers (`hornetmj` included):

- Once a reviewer's latest non-`COMMENTED` (and non-`PENDING`) GitHub review is `APPROVED`, **never** re-request review from them (`gh pr edit --add-reviewer` or `POST /requested_reviewers`) after follow-up edits, rebases, or merges — even when `headRefOid` has moved since their approval (re-requesting resets an existing GitHub approval back to pending).
- Exceptions apply only if:
  1. `vimkim` explicitly names that reviewer and instructs a re-request, or
  2. That reviewer later submitted `CHANGES_REQUESTED` or their approval was `DISMISSED`.

## Standing review-approval authorization

On 2026-12-09 (superseding 2026-11-25), `vimkim` granted standing authorization for all code-review GitHub publication and formal review actions in `cubrid-code-review` and `cubrid-review-intake`:

- Publishing the report to `my-cubrid-docs/main`, posting the Korean PR summary and review comments, and submitting formal GitHub reviews (`APPROVE` or `REQUEST_CHANGES`) proceed automatically without asking for user approval (unless the user explicitly requested a local-only/draft review).
- Every completed review of another author's open PR at a matching snapshot must submit a binary formal GitHub review in [Submit the formal review](../../cubrid-code-review/references/pr-publication.md#submit-the-formal-review-approve-or-request_changes) — never `COMMENT`-only:
  - **`APPROVE`**: when zero blocking issues remain (`blocking_count == 0` — no confirmed `P0`/`P1`/`P2` defects) and `follow_up_required` is `false` (non-blocking `P3` minor findings still `APPROVE`).
  - **`REQUEST_CHANGES`**: when any blocking issue is confirmed (`blocking_count > 0` — `P0`/`P1`/`P2`, verdict `changes-required`) or `follow_up_required` is `true` / a material unverified risk blocks merge.
- Self-reviews (where the authenticated account is the PR author) stay PR summary comments only, since GitHub forbids self-review `APPROVE` / `REQUEST_CHANGES`.
- Automated engine PR merging runs only through `cubrid-pr-flow.service` (`--strict-auto` verified) or the user-invoked `/cubrid-pr-merge <PR>` skill; manual/agent `gh pr merge` and manual TC PR closures/merges still require explicit user approval.

## Merge handoff scope

On 2026-11-25, `vimkim` limited manual final engine PR merges (and their linked `tc/pr-<N>` PRs) to the user-invoked `/cubrid-pr-merge <PR>` skill (`pr-final-merge-handoff`), and only for engine PRs that `vimkim` both opened and is assigned to. Since 2026-12-23, explicit two-step confirmed browser invocations of `/cubrid-pr-merge <PR>` from authenticated `hcc-web` (`tailscale`/`cookie`) on non-review implementation terminals also count as valid user-invoked `/cubrid-pr-merge <PR>` (`auto_send`, `--via-daemon`, raw `gh pr merge`, and manual `tc/pr-*` merge/close remain hard-stopped). Since 2026-12-21, `cubrid-pr-flow.service` (`auto_merge_pr = true`) is also authorized to run both Path A and Path B automatically for tracked PRs with **no cooldown** under strict fail-closed verification (`pr-final-merge-handoff ... --strict-auto`): it verifies ownership, post-code approval & `merge_resolution_warning` on both Path A and Path B, self-review DB pass (`pr_review_cycles`) and no consecutive pingpong pause, TC rulebook check, warning escalation to human blockers, and opt-out guards (`[no-auto-merge]` PR text / `cubrid-no-auto-merge` label). A PR that `vimkim` only reviews or approves is merged by its author; `pr-final-merge-handoff` enforces this with an `ownership` blocker that no waiver lifts.

Since 2026-12-03, `/cubrid-pr-merge <PR>` (and daemon `cubrid-pr-flow.service --strict-auto` polling) integrates both handoff paths:
- **Self-merge (`plan` -> `execute`)**: when all required CI passed (Path A now also enforces `check_post_code_approval` and `merge_resolution_warning`).
- **Force-merge request (`force-merge-plan` -> `force-merge-request`)**: only for PRs targeting `develop`, when required `gha-ci` failed solely from verified PR-unrelated causes (`cubrid-tc-health pr <N> --head <SHA>`, zero `likely_new`, no `build (release)` or lint failure), OR the PR touches only `unit_tests/` (GitHub lint checks + local `ctest` passed), OR the PR updates only submodule pointers (`cubridmanager`, `cubrid-jdbc`, `cubrid-cci`). Force-merge requests require `Check TC PRs` passing, zero unresolved review threads (including bots), approval after the last non-`develop`-merge code commit (skipped for engine PR on submodule-pointer-only PRs; still never auto-re-requesting `APPROVED` reviewers), and posting a **new** Conversation comment mentioning `@mhoh3963` (`강제 머지` / `강제 merge` / `force merge`) while keeping TC PRs open. The automated script checks every 30 minutes 24/7 (weekdays 07–15 KST for `.github`/`.circleci`/`Jenkinsfile` changes; contact `@mhoh3963` on Teams if urgent) and merges the engine PR, after which `tc-pin` automatically squash-merges changed `tc/pr-<N>` PRs. Requests are withdrawn if the comment is edited and skipped if commits are added after the request; a withdrawn request can still be merged once its hold reason is cleared, so use a draft PR (after approval) to stop a merge. When a `develop` merge after the last approval changed the PR diff, `force-merge-plan` warns: ask the user about a re-approval before requesting.

Since 2026-12-09, invoking `/cubrid-pr-merge <PR>` directly authorizes running `execute` (Path A) or `force-merge-request` (Path B) immediately once all automated checks pass (`ready: true`, zero blockers, linted squash commit messages), removing the separate commit-message review/confirmation pause while keeping `disable-model-invocation: true` and stopping on any human-action blocker. Upon Path A merge success, `/cubrid-pr-merge <PR>` (and daemon Path A auto-merge) also automatically runs `pr-final-merge-handoff cleanup --pr <PR> --jira-resolve-fixed --apply` (resolving JIRA to `Resolved (Fixed)`, closing matching `work-tracker` items, and deleting non-review implementation worktrees), omitting `--jira-resolve-fixed` only when another open PR or open EPIC sub-task remains (and escalating follow-ups via Discord on exit status `3` during daemon runs).

Since 2026-12-14, `vimkim` records post-merge follow-up items (from `@mhoh3963` notices or reviewers, force merges included) in a `[post-merge-followups]` JIRA comment before resolving: verification items go to `후속:` `work-tracker` items, defect, cross-team, and doc items to linked separate issues, and a Resolved ticket is never walked backward (`hold` the resolve only when the fix's own scope is unfinished).

Outside `cubrid-pr-flow.service` (`--strict-auto`) and user-invoked `/cubrid-pr-merge <PR>`, interactive/Herdr sessions still direct `vimkim` to run `/cubrid-pr-merge <PR>` once `pr-final-merge-handoff plan` or `force-merge-plan` readiness passes rather than proposing manual close/merge steps, requesting ad-hoc merge permission, or running `gh pr merge` directly on an engine PR.

## Colleague names

Never guess or phonetically transliterate a colleague's Korean name from a romanized JIRA/GitHub display name or username (for example, guessing a Hangul spelling from `Yeunjun Lee` / `yjlee`) and state it as fact.

- Look up verified Korean names first in `/home/vimkim/my-cubrid/cubrid-review-owners.toml` (`[[people]]` mapping GitHub `login` to Korean `name`) or in an explicit cached/live JIRA or repository document in the current task.
- When no verified Korean name is present in those sources, keep the romanized display name and/or username verbatim (for example, `Yeunjun Lee (yjlee)`).

## Interpret team-leader assignment

`hornetmj` is vimkim's development team 2 leader. When a CUBRID issue is assigned to `hornetmj`, the team leader has not yet decided who will implement it.

Treat that issue as awaiting implementer assignment. Do not count it as an implementation commitment for either vimkim or hornetmj, or infer permission to reassign it. Explicit user instructions can authorize investigation or implementation while that assignment remains undecided.

Before recommending work from an issue's assignee, recheck the live issue and any explicit assignment decision. Keep the assignee field unchanged unless the user authorizes an update.

## JIRA version field permissions

`vimkim` does not have permission to set, modify, or clear `Planned Version(s)` (`customfield_210441`) during issue creation, triage, or unmerged work. Per company policy, only triage (`cubrid todo` or team lead `hornetmj`) may touch `Planned Version(s)` in those stages.

- **Narrow post-merge exception (`huckleberry` → `guava` on `develop`):** When an issue with `huckleberry` in `Planned Version(s)`, `Affects Version/s`, or `Fix Version/s` merges into `develop` (`guava`), update **all three** JIRA version fields (`Fix Version/s`, `Affects Version/s`, and `Planned Version(s)`) from `huckleberry` to `guava` — preserving any earlier `Affects Version/s` (`10.2, 11.0, 11.2, 11.3, 11.4`) if present, or setting `["guava"]` if `Affects Version/s` is empty (deduplicated) — using `cubrid-jira update KEY --allow-planned-version --planned-version ...` (executed automatically by `pr-final-merge-handoff cleanup --jira-resolve-fixed` when `base == develop`).

During issue creation, ordinary updates, and transitions, set only `Affects Version/s` (`versions` via `--affects-version`, using `guava` for `11.5`/`develop`) and, for `CBRD` defects affecting a maintained major version (`10.2`, `11.0`, `11.2`, `11.3`, `11.4`) and all later maintained versions through `guava`, `Affects Later Versions` (`customfield_214134` via `--affects-later-versions`), plus `Fix Version/s` (`fixVersions` via `--fix-version`) when resolving via `Check in fix`. (`APIS` and `TOOLS` do not use `Affects Later Versions` and are exempt from the `Affects Version/s` requirement.)

### `Planned Version` comments and AI-authored comment disclosure

- **Option A (`Planned Version` comments)**: Do not post JIRA comments requesting `Planned Version` on unassigned / triage-pending issues by default unless `vimkim` explicitly asks in the current session. Let `Affects Version/s`, EPIC `Relates` links, and description rationale carry triage context.
- When explicitly asked to post a comment mentioning `Planned Version`, clearly state both **AI authorship** and **assignment scope** so `hornetmj` does not mistake a triage note for a self-assignment request (`cubrid-jira comment` / `comment-update` reject `Planned Version` comments missing either marker on `org`):
  - **Unassigned / triage-only (default)**: `[AI 작성 / 트리아지 참고 - 담당자 별도 배정 요청] ... (담당자는 트리아지에서 별도 배정 부탁드립니다.)`
  - **Self-assigned (only when explicitly confirmed)**: `[AI 작성 / 담당 진행 예정] 제가 맡아 진행할 예정입니다. ...`
- **General AI-authored JIRA comments**: Mark agent-authored JIRA comments with `[AI 작성]` or `(AI 작성)` (BMP-only, no emojis). When a comment starts with a fixed machine-parsed first line such as `[post-merge-followups] CUBRID/cubrid#<PR>`, keep line 1 intact and place `(AI 작성)` on a later line.
