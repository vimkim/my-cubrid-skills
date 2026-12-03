---
name: cubrid-pr-patrol
description: Supervise open CUBRID PR CI and lint failures in a Herdr Commander foreground loop using my-cubrid-prs and hcmd, dispatching fixes to existing Space Leads or provisioning CBRD-XXXXX-pr-YYYY Spaces until CI passes. Use when running Herdr Commander to monitor authored ready and draft PRs for ci_failed, lint_failed, or ci_stalled and oversee autonomous Level 2 fixes through CI green. Triggers on phrases like 'patrol my PRs', 'cubrid-pr-patrol', 'supervise PR CI in herdr commander', '내 PR CI 감시하고 해결시켜줘', 'PR 실패 자동 감독'.
argument-hint: "[--once | --reset <PR|pr_key> | --max-new N | --max-active N]"
---

# CUBRID PR Patrol (`cubrid-pr-patrol`)

Run a Herdr Commander foreground supervision loop (`hcmd auto serve` ticks + `hcmd rotate` at 20% context) that watches `my-cubrid-prs action` for CI/lint failures across authored ready and draft PRs, routes each failure to its responsible Space Lead (or provisions a non-review authoring worktree and `CBRD-XXXXX-pr-YYYY` Space), and supervises Level 2 fixes until CI passes.

## Role and Boundaries

- **Commander-only execution (`HERDR_ENV=1`, `hcmd` only)**: Never run builds, tests, code edits, or `gh` write commands inside the Commander pane. Outside worktree checkout preparation in Step 5, inspect and dispatch exclusively via `hcmd` (`hcmd status`, `hcmd peek`, `hcmd ensure`, `hcmd send`, `hcmd auto serve`, `hcmd rotate`). Never call raw `herdr` reads or bypass Herdr with in-process subagents or swarms.
- **Coexists with `herdr-commander-auto.service`**: Keep the persistent background daemon running. The daemon handles in-flight Option-A Space Lead prompts and merge/close hard stops; `cubrid-pr-patrol` handles PR failure intake, Space provisioning, and CI-green supervision without duplicating daemon dispatches.
- **Isolated review Space exclusion**: `cubrid-pr-flow` uses `<TICKET>-pr-<N>-review` (or `PR-<N>-review`) for dedicated review Spaces; `patrol_state.py` excludes any Space whose label carries a `review` token (`(?i)(?:^|[-_])review(?:$|[-_])`) so patrol never dispatches implementation work to a review Space.
- **Strict failure scope**: Monitor **only** `ci_failed`, `lint_failed`, and `ci_stalled` across **both `draft: false` and `draft: true`** PRs. Ignore `unresolved_threads`, `changes_requested`, `merge_ready`, `draft_ready`, `missing_review_request`, `no_reviewers`, `rerequest_after_changes`, and `stale_approval`.
- **Level 2 Space Lead autonomy & hard stops**:
  - Space Leads may diagnose failures (`cubrid-tc-health`, `cubrid-ci-analyze`, `cubrid-tcr`), fix code/lint/TCs locally, verify locally (`cubrid-build`, `cubrid-test-*-run`), commit, push to the user's PR branch (`vk` or `--force-with-lease` if rebased; never bare `--force`, never `develop`), and trigger `/run all` + register `cubrid-ci-watch` (skipping `/run all` when only `unit_tests/` files changed and GitHub lint checks + local `ctest` pass).
  - Space Leads must **escalate instead of executing**: PR merges (`/cubrid-pr-merge`, `gh pr merge`), `@mhoh3963` force-merge request comments (`force-merge-request`), `/run rerun` on flaky or known CI failures (standing rerun cap is `0`; diagnose and escalate for force-merge instead of rerunning), switching Draft to Ready, re-requesting any reviewer whose latest non-`COMMENTED` review is `APPROVED`, spec/architecture trade-offs, or unresolved failures after 2 fix attempts.

## 1. Preflight and Loop Initialization

1. Verify `HERDR_ENV=1` and required CLIs:
   ```bash
   test "${HERDR_ENV:-}" = 1 && hcmd --version && my-cubrid-prs --version && cubrid-worktree --version
   ```
2. Resolve the helper script relative to this skill directory (falling back to the canonical collection checkout):
   ```bash
   PATROL_PY="$(cd "$(dirname "${BASH_SOURCE[0]:-.}")" 2>/dev/null && pwd)/scripts/patrol_state.py"
   test -f "$PATROL_PY" || PATROL_PY="/home/vimkim/gh/my-cubrid-skills/cubrid-pr-patrol/scripts/patrol_state.py"
   ```
   When your harness does not set `BASH_SOURCE[0]`, check the installed skill path (`~/.agents/skills/cubrid-pr-patrol/scripts/patrol_state.py`) first, then `/home/vimkim/gh/my-cubrid-skills/cubrid-pr-patrol/scripts/patrol_state.py`.
3. Handle `--reset` if present in `$ARGUMENTS`:
   - Run `python3 "$PATROL_PY" reset --pr <N>` (or `--pr-key <key>`). If the user asked only to reset, report the result and stop.
4. Check immediate foreground/daemon state:
   ```bash
   hcmd auto serve --immediate --json
   ```
   - If `data.daemon_running == false` or `data.auto_decide == false`, note in the Korean brief that `/hcmd-auto-on` is recommended so Space Lead mid-task confirmations run autonomously.
5. Run the first patrol pass immediately (Steps 2–5), then proceed to Step 6.

## 2. Deterministic Scan

Run the deterministic triage and Space-matching scan:

```bash
python3 "$PATROL_PY" scan --json
```

Pass `--max-new <N>`, `--max-active <N>`, `--cooldown-sec <S>`, or `--max-attempts <K>` if requested in `$ARGUMENTS` (defaults: `--max-new 2`, `--max-active 4`, `--cooldown-sec 2700`, `--max-attempts 3`).

- If `scan` exits with code `75` (`DAEMON_UNAVAILABLE`), report that the `my-cubrid-prs` daemon (`http://192.168.4.2:8771/`) is unreachable, skip PR dispatches for this tick (do not run slow live collection), and jump to Step 6.
- Surface any `data.meta.daemon_warnings` in the tick brief.

## 3. Handle Resolved PRs and Escalations

Process these buckets from `scan` output before dispatching work:

1. **`data.resolved`**:
   - For each entry, mark it resolved in state:
     ```bash
     python3 "$PATROL_PY" mark-resolved --pr-key "<pr_key>" --reason "ci_cleared"
     ```
   - Report in the Korean brief that CI cleared for that PR and note its Space (`workspace_label`, `workspace_id`) as idle/cleanup-ready. Never close a Herdr workspace autonomously (requires `/close-gate` + explicit user approval).
2. **`data.escalate_blocked`**:
   - Inspect the blocked dialog with `hcmd peek <workspace_id> [--tab <tab_id>] --lines 60 --json` (never pass `--force`).
   - Add the Space and exact question to the Korean decision list, and send a best-effort alert via `hermes-notify enqueue --flush --json` if not already alerted.
3. **`data.escalate_circuit_breaker`**:
   - Do **not** re-dispatch automatically.
   - Surface the PR URL, failure signature, Space location, and `--reset <pr_key>` recovery hint in the Korean decision list, and alert best-effort via `hermes-notify enqueue --flush --json`.
4. **Force-merge buckets (`force_merge_ready`, `force_merge_held`, `force_merge_requested`)**:
   - Do **not** dispatch CI repair Spaces or `/run rerun`; `patrol_state.py` keeps them out of CI dispatch.
   - Surface `force_merge_ready` and `force_merge_held` PRs in the Korean summary so the user can run `/cubrid-pr-merge <PR>` or answer/resolve held items; `force_merge_requested` stays in `waiting`.

## 4. Dispatch Existing Idle/Done Space Leads (`data.dispatch_existing`)

For each item in `data.dispatch_existing`:

1. Fetch exact PR and failure details:
   ```bash
   my-cubrid-prs show <pr> --no-fallback --json
   ```
2. Send a concise follow-up prompt (omit `--kickoff` on existing Spaces) to the matched Space Lead:
   ```bash
   hcmd send "<workspace_id>" --prompt - --json <<'EOF'
   [PR CI Patrol] Follow up on CI/lint failure for <repo>#<pr> (<cbrd>, draft=<draft>):
   - PR: <url>
   - Branch / Head SHA: <head_ref> @ <head_sha>
   - Failing targets (<target_codes>): <failed_checks> (run_id: <run_id>)
   - Linked TC PRs: <tcs_summary>

   Level 2 instructions:
   1. Check `cubrid-pr-flow status` first to avoid colliding with an active orchestration run.
   2. Fast-path pre-triage via `cubrid-tc-health pr <pr> --no-fallback --json` (best-effort; ignore exit `75` if daemon is unreachable):
      - All failures `fix_available_rebase`: rebase onto `develop` (or sync TC branch if `origin == "testcase"`), push, and trigger `/run all`.
      - All failures `flaky`, `lax_flaky`, or `known_blocker` (zero `likely_new`, zero `untriaged_repeated`): do **not** rerun (`standing rerun cap = 0`); escalate with the exact-commit CI evidence (`run_id`, URL, diagnosis) for a `@mhoh3963` force-merge request via `/cubrid-pr-merge`.
      - Otherwise (`likely_new`, `untriaged_repeated`, or daemon unavailable/stale): proceed to Step 3.
   3. Diagnose the exact commit with `cubrid-ci-analyze` + `cubrid-tcr`.
   4. If all failures are flaky/known issues (PR-unrelated), do **not** rerun; escalate with the diagnosed failure evidence for `/cubrid-pr-merge`.
   5. If code/lint/TC defect, fix locally, verify with `cubrid-build` / focused `cubrid-test-*-run`, commit cleanly, push to the PR branch (`vk` or `--force-with-lease` if rebased; never bare `--force`, never `develop`), and trigger `/run all` via `cubrid-ci-trigger` + register with `cubrid-ci-watch`.
   6. Hard stops (stop and escalate instead): PR merge, Draft->Ready conversion, re-requesting an `APPROVED` reviewer, spec/design trade-offs, or >2 failed fix attempts.
   EOF
   ```
3. Record the dispatch so cooldown and circuit-breaker counters update:
   ```bash
   python3 "$PATROL_PY" record-dispatch \
     --pr-key "<key>" --pr <pr> --repo "<repo>" --cbrd "<cbrd>" \
     --codes "<comma_codes>" --signature "<signature>" \
     --head-sha "<head_sha>" --run-id "<run_id>" \
     --workspace-id "<workspace_id>" --workspace-label "<label>" --cwd "<cwd>"
   ```

## 5. Provision Missing Worktrees and Spawn New Space Leads (`data.spawn_new`)

If `data.spawn_new` is empty, skip to Step 6.

1. Run quota preflight once before spawning:
   ```bash
   ai-agent --dry-run --json
   ```
   If it reports `NO_ELIGIBLE_BACKEND`, pause spawning new Spaces, surface the quota error in the Korean brief, and skip to Step 6 (never fall back to `codex`).
2. For each item in `data.spawn_new`:
   - Fetch full PR metadata:
     ```bash
     my-cubrid-prs show <pr> --no-fallback --json
     gh pr view <pr> --repo "<repo>" --json headRefName,headRepositoryOwner,isCrossRepository
     ```
   - Determine `SPACE_LABEL` (`expected_space_label`: `CBRD-XXXXX-pr-YYYY` when `cbrd` exists, otherwise `PR-YYYY`; never `-review`, which is reserved for `cubrid-pr-flow` review Spaces).
   - **Never run `cubrid-worktree review`**: it sets `cubrid-role = review`, which forbids pushing and CI triggers.
   - **Resolve or create an authoring worktree (`WT_PATH`)**:
     - **Engine PR (`CUBRID/cubrid`)**:
       1. Inspect `cubrid-worktree list <cbrd> --json` (or `git -C /home/vimkim/gh/cb/develop worktree list --porcelain` when unticketed). If a non-review (`role != "review"`) worktree is already checked out on `headRefName`, reuse its `path` as `WT_PATH`.
       2. Otherwise pick `REMOTE`: `vk` if `headRepositoryOwner.login == "vimkim"` or `isCrossRepository == true`, else `origin`.
       3. Fetch the PR head branch:
          ```bash
          git -C /home/vimkim/gh/cb/develop fetch "$REMOTE" "$HEAD_REF"
          ```
       4. Check whether `refs/heads/$HEAD_REF` already exists locally (unchecked out):
          - If it exists: inspect `git -C /home/vimkim/gh/cb/develop rev-list --left-right --count "$HEAD_REF...$REMOTE/$HEAD_REF"`. If `0` ahead and `>0` behind, fast-forward with `git -C /home/vimkim/gh/cb/develop branch -f "$HEAD_REF" "$REMOTE/$HEAD_REF"`. Attach via:
            ```bash
            cubrid-worktree create "$SPACE_LABEL" --branch "$HEAD_REF" --existing-branch --no-herdr --json
            ```
            (Do **not** combine `--existing-branch` with `--base`. If local branch is ahead or diverged, keep local commits intact and mention them in the kickoff brief.)
          - If it does not exist: create the authoring worktree via:
            ```bash
            cubrid-worktree create "$SPACE_LABEL" --branch "$HEAD_REF" --base "$REMOTE/$HEAD_REF" --no-fetch --no-herdr --json
            ```
            If unticketed `PR-<N>` is rejected by `cubrid-worktree create`, fall back to:
            ```bash
            git -C /home/vimkim/gh/cb/develop worktree add "/home/vimkim/gh/cb/$SPACE_LABEL" -b "$HEAD_REF" "$REMOTE/$HEAD_REF"
            just -f ~/my-cubrid/cubrid-justfiles/justfile -d "/home/vimkim/gh/cb/$SPACE_LABEL" prepare-build
            ```
          - Ensure upstream tracking points to the PR remote branch:
            ```bash
            git -C "$WT_PATH" branch --set-upstream-to="$REMOTE/$HEAD_REF" "$HEAD_REF"
            ```
     - **Standalone testcase PR (`CUBRID/cubrid-testcases` or `CUBRID/cubrid-testcases-private-ex`)**:
       - Use `/home/vimkim/gh/cubrid-testcases/develop` or `/home/vimkim/gh/cubrid-testcases-private-ex/develop` as `CTRL_DIR`. Reuse an existing worktree checked out on `HEAD_REF`, or fetch `$REMOTE/$HEAD_REF` and create a sibling authoring worktree tracking it.
   - Launch the Herdr Space Lead (`ai-agent`):
     ```bash
     hcmd ensure --cwd "$WT_PATH" --label "$SPACE_LABEL" --on-existing fail --launcher ai-agent --json
     ```
     If `ensure` exits with `EXISTING_WORKSPACE_FOUND` or `OCCUPIED_BY_OTHER_AGENT`, inspect via `hcmd peek` / `hcmd find` and report instead of overwriting an active pane.
   - Send the Level 2 kickoff brief with `--kickoff`:
     ```bash
     hcmd send "$WS_ID" --kickoff --context "Level 2 PR CI supervision for $REPO#$PR ($SPACE_LABEL). Hard stops: no merge, no Draft->Ready, no re-requesting APPROVED reviewers." --prompt - --json <<'EOF'
     Objective: Resolve CI/lint failures for <repo>#<pr> (<cbrd>, draft=<draft>) until gha-ci passes.

     Context:
     - PR: <url>
     - Branch / Head SHA: <head_ref> @ <head_sha> (worktree: <WT_PATH>)
     - Failing targets (<target_codes>): <failed_checks> (run_id: <run_id>)
     - Linked TC PRs: <tcs_summary>

     Execution steps:
     1. Run `cubrid-pr-flow status` first to avoid colliding with an active orchestration run.
     2. Fast-path pre-triage via `cubrid-tc-health pr <pr> --no-fallback --json` (best-effort; ignore exit `75` if daemon is unreachable):
        - All failures `fix_available_rebase`: rebase onto `develop` (or sync TC branch if `origin == "testcase"`), push, and trigger `/run all`.
        - All failures `flaky`, `lax_flaky`, or `known_blocker` (zero `likely_new`, zero `untriaged_repeated`): do **not** rerun (`standing rerun cap = 0`); escalate with the exact-commit CI evidence (`run_id`, URL, diagnosis) for `/cubrid-pr-merge`.
        - Otherwise (`likely_new`, `untriaged_repeated`, or daemon unavailable/stale): proceed to Step 3.
     3. Collect and diagnose exact-commit failure evidence via `cubrid-ci-analyze` and `cubrid-tcr`.
     4. If all failures are flaky/known issues (PR-unrelated), do **not** rerun; escalate with the diagnosed evidence for `/cubrid-pr-merge`.
     5. If code/lint/TC defect, fix locally, verify with `cubrid-build` / focused `cubrid-test-*-run`, commit cleanly, push to the PR branch (`vk` or `--force-with-lease` if rebased; never bare `--force`, never `develop`), and trigger `/run all` via `cubrid-ci-trigger` + register with `cubrid-ci-watch`.

     Hard stops (stop and report instead of acting):
     - Merging PRs (`/cubrid-pr-merge`, `gh pr merge`) or posting `@mhoh3963` force-merge request comments (`force-merge-request`)
     - Triggering `/run rerun` on flaky or known CI failures (`standing rerun cap = 0`)
     - Converting Draft to Ready
     - Re-requesting any reviewer whose latest non-COMMENTED review is APPROVED
     - Spec/architecture trade-offs or repeated failures after 2 fix attempts
     EOF
     ```
   - Record the spawn in state via `python3 "$PATROL_PY" record-dispatch ...`.

## 6. Korean Tick Briefing, Wait Loop, and 20% Context Rotation

1. Print a concise Korean summary after each patrol pass:
   - **데몬 / 순찰 모드**: `effective_mode`, `daemon_running`, `decider_launcher`, 마지막 tick 시각, 감시 범위 (`ci_failed`/`lint_failed`/`ci_stalled`, Draft 포함)
   - **신규 배정 / 재지시**: PR 번호·티켓·모드(Ready/Draft)·Herdr 위치(`<label>, tab <primary_tab_label> (<primary_tab_id>), pane <pane_id>`)
   - **대기 / 생략**: 작업 중(`skip_busy`), 쿨다운(`skip_cooldown`), 상한 이연(`deferred_cap`), 해결 완료(`resolved`)
   - **결정 필요 / 차단**: `escalate_blocked`, `escalate_circuit_breaker`, 그리고 `hcmd auto serve`의 `new_decisions` / `open_decisions`
   - **컨텍스트**: `self_context.ctx_percent%`
2. If `--once` was given in `$ARGUMENTS`, stop here and return control.
3. Check rotation (`data.self_context.should_rotate == true` at default `--rotate-ctx 20`, optional `--rotate-tokens 60k`, or `ROTATE_REQUIRED` at `35%`):
   - Generate the patrol handoff note and rotate:
     ```bash
     NOTE=$(python3 "$PATROL_PY" rotate-note)
     hcmd rotate --rotate-ctx 20 --rotate-tokens 60k --auto-mode foreground --note "$NOTE" --json
     ```
     Pass `--decision "<item>"` for any unresolved blocker or circuit-breaker escalation.
   - Verify `data.status == "pending_ack"` and `data.agent_status == "working"`, then yield without calling `--ack` from the retiring pane.
4. Otherwise wait for the next ~10-minute tick or decision wakeup, then repeat from Step 2:
   ```bash
   hcmd auto serve --json
   ```

## 7. Rotation Handoff Resume

When launched as a rotated successor Commander pane and the handoff file's `## Commander Note` contains `ACTIVE_SKILL: /cubrid-pr-patrol`:

1. Complete `/hcmd-init` handoff reconciliation (`hcmd digest --since-last --no-advance --compact --json`, handling any `has_pending_cursor`) and retire the old pane with `hcmd rotate --ack <old_pane_id> --json`.
2. Surface any `pending_decisions` first.
3. Resume `/cubrid-pr-patrol` (Steps 1–6) directly so foreground PR CI patrol continues across rotations without degrading to read-only `/hcmd-auto-serve`.
