# Publish a PR review

Use this workflow for an explicit PR-review request after saving and adjudicating the pinned review. The authorization and local-only exception are defined in `SKILL.md`. Publish partial or budget-limited results with their actual verdict and remaining work.

## Publish the documents first

1. Inspect `/home/vimkim/gh/my-cubrid-docs`: branch, worktrees, status, remotes, and applicable `AGENTS.md` and documentation procedures. Use a separate documentation worktree based on `main`; preserve unrelated changes. Search existing ticket and topic directories before choosing the report path.
2. Promote the durable report into that worktree. Include coverage, handoff, and supporting evidence only as needed to read or substantiate the report. Keep raw logs and scratch material in the review run directory. Follow the documentation repository's placement, README index, link, and commit checks. Preserve separately cited historical snapshots. Published explanations must contain the essential evidence; local-only paths do not provide evidence to PR readers.
3. Prepare the Korean comment from the saved report using the format below. Retain its body and publication progress in the run directory. Record the PR identity, full reviewed SHAs, documentation paths, and later the pushed documentation commit and comment URL so an interrupted run can resume.
4. Review the documentation diff, run the repository's required checks, and commit only the intended review documents. Never edit or commit in the shared `my-cubrid-docs` `main` checkout. Parallel reviews in other Herdr Spaces publish through it at the same time.
5. From the documentation task worktree, run `git-tier1-land`. It waits for other agents' landings to finish. Then it verifies that the destination checkout is clean and on `main`, fetches and fast-forwards `main` to the remote tip, rebases the task branch, and stops if the incoming paths changed. Then it pushes the rebased commit to the remote `main` without force, fast-forwards the destination checkout, and retries when the remote advances. This push is Tier 1 and needs no approval. On exit status 1, preserve the work and report the blocker: a rebase conflict, a dirty destination, diverged history, or unrelated outgoing commits. Do not merge or push by hand to get past it.
6. Verify the remote `main` contains the documentation commit and the report file at its published path. Build the report URL from the verified GitHub repository and URL-encoded path: `https://github.com/<owner>/my-cubrid-docs/blob/main/<report-path>`. Check that the intended PR readers can access it. If publication or link access fails, retain the prepared comment and report the pending step before posting it.

The PR comment follows a verified documentation push. Its report link must use `blob/main/`; a task-branch URL, local path, or personal viewing URL does not satisfy this workflow. The report itself keeps full source revision SHAs and commit-specific source links.

## Post the Korean summary

Write a concise PR-page comment in Korean. Keep code symbols, paths, finding IDs, and command names as written in the source. The report's language follows the report contract; a Korean summary alone does not change it.

Use the report's verdict with these Korean labels:

| Report verdict | Korean label |
|---|---|
| `changes-required` | 수정 필요 |
| `no-confirmed-findings` | 확인된 결함 없음 |
| `incomplete` | 검토 미완료 |

Use this format, replacing all placeholders and omitting inapplicable finding rows:

```markdown
### 코드 리뷰 요약

- **판정:** {한글 판정}. 확인된 결함 {N}건 ({심각도별 건수}).
- **검토 대상:** base `{base-short}` / head `{head-short}` (공통 조상 `{merge-base-short}`).

**주요 발견**

1. **[{P등급}] {발견 ID}: {문제}** — {발생 조건과 영향}. {필요한 조치}. [근거]({보고서의 해당 항목 또는 검토 커밋의 소스 링크})

- **검증:** {실제로 수행한 주요 검사와 결과}.
- **한계·미확인 위험:** {미검증 범위와 확인되지 않은 우려, 또는 없음}.
- **후속 검토:** {필요/불필요 및 이유. 필요하면 다음 확인 항목}.
- **전체 보고서:** [리뷰 보고서]({검증된 my-cubrid-docs/blob/main/ 경로})

<!-- cubrid-code-review: {owner}/{repo}#{pr-number} base={full-base-sha} head={full-head-sha} -->
```

List at most three confirmed findings in impact order. Count all confirmed findings by severity and point to the report for the remainder. Each finding states a concrete trigger, consequence, and needed action. Keep unverified concerns in the separate risk line. Coverage gaps and required follow-up remain visible even when the verdict is `changes-required`.

When there are zero confirmed findings, omit the severity breakdown and replace the findings block with: `검토한 범위에서 확인된 결함은 없습니다. 이 결과가 PR의 병합 안전성을 보장하지는 않습니다.` Keep the actual verdict, limitations, and follow-up; zero findings can still mean `검토 미완료` or `예산 설정 필요`. When `blocking_count == 0` (`P0`/`P1`/`P2` 없음)이지만 `P3` 등 사소한 개선점이 있으면, `주요 발견` 아래에 짧은 `사소한 개선점 (비차단)` 목록으로 분리해 적습니다.

Recheck the PR's base and head before posting. If it moved, preserve the reviewed snapshot, record the required delta review in the report and handoff, and publish those updates before the comment. State prominently in the summary: `검토 이후 PR이 변경되어 현재 커밋에 대한 추가 검토가 필요합니다.` Do not restart the review automatically.

Use an available GitHub connector to create or update the PR-page comment. If it lacks that capability, use `gh pr comment --repo <owner/repo> <number> --body-file <saved-comment-file>`. Read back the posted body and verify the report link and snapshot marker. On a retry or uncertain write result, inspect existing comments first. Update only a comment authored by the authenticated account with the same PR, full base, and full head marker. A different snapshot receives a new comment so earlier review results remain attributable.

## Submit the formal review (APPROVE or REQUEST_CHANGES)

Apply this section when the user's context grants standing review-approval authorization (no additional user confirmation is required for PR review comments, `APPROVE`, or `REQUEST_CHANGES`). Otherwise the Korean PR summary comment is the last GitHub write unless the user explicitly approves a formal review. Start this step right after the Korean summary comment is verified.

Submit a binary formal GitHub review whenever every precondition holds:

- The PR is open.
- The authenticated account (`gh api user --jq .login`) is not the PR author (GitHub forbids self-review `APPROVE` / `REQUEST_CHANGES`; for self-reviews, stop after the Korean summary comment).
- The PR's base and head SHAs, rechecked immediately before submission, equal the reviewed snapshot.

CI state is outside this decision: pending or failed checks and the TC Merge Gate never block `APPROVE` or override `REQUEST_CHANGES`. Choose the formal review event strictly as follows (never submit `COMMENT`-only when the preconditions above hold):

- **`APPROVE` (`--approve`)**: when `blocking_count == 0` (zero confirmed `P0`/`P1`/`P2` defects, verdict `no-confirmed-findings`) and `Follow-up review required` is `no`. Non-blocking `P3` or minor notes still submit `APPROVE`.
- **`REQUEST_CHANGES` (`--request-changes`)**: when `blocking_count > 0` (any confirmed `P0`/`P1`/`P2` defect, verdict `changes-required`), OR `Follow-up review required` is `yes` / a material unverified risk blocks merge (including `incomplete` due to an unresolved material risk).

Save the formal review body in the run directory, replacing all placeholders:

For `APPROVE`:

```markdown
코드 리뷰 결과 검토한 범위에서 차단 결함이 없어 승인합니다. (base `{base-short}` / head `{head-short}`)

이 승인은 코드 리뷰만 다룹니다. 병합 전에 CI 결과와 TC Merge Gate를 별도로 확인해야 합니다.

- **전체 보고서:** [리뷰 보고서]({검증된 my-cubrid-docs/blob/main/ 경로})

<!-- cubrid-code-review-approval: {owner}/{repo}#{pr-number} base={full-base-sha} head={full-head-sha} -->
```

For `REQUEST_CHANGES`:

```markdown
코드 리뷰 결과 수정이 필요한 차단 결함(또는 미해결 중요 위험)이 확인되어 변경을 요청합니다. (base `{base-short}` / head `{head-short}`)

- **요약:** {주요 blocking 이슈 또는 미확인 위험 1~2문장 요약}
- **전체 보고서:** [리뷰 보고서]({검증된 my-cubrid-docs/blob/main/ 경로})

<!-- cubrid-code-review-changes-requested: {owner}/{repo}#{pr-number} base={full-base-sha} head={full-head-sha} -->
```

On a retry or uncertain write result, first list the PR's reviews and reuse a matching `APPROVED` or `CHANGES_REQUESTED` review by the authenticated account whose `commit_id` is the reviewed head and carries the snapshot marker. Otherwise submit:

```bash
gh pr review <N> --repo <owner/repo> --approve --body-file <saved-review-file>
# or
gh pr review <N> --repo <owner/repo> --request-changes --body-file <saved-review-file>
```

Read back the review with `gh api repos/<owner>/<repo>/pulls/<N>/reviews --paginate`. Verify that the authenticated account's latest review has state `APPROVED` or `CHANGES_REQUESTED` (matching the intended event), `commit_id` equal to the reviewed head, and the snapshot marker. Record `review_event`, `review_url`, and (when `APPROVED`) `approval_url` in the run directory's publication progress, the final summary, and `verdict.json`.

Then run the [PR approval checker](../../cubrid-common/SKILL.md#pr-approval-gate) for this PR and show its full output. This single-PR output neither establishes `/cubrid-pr-merge` readiness nor authorizes a merge, CI trigger, or TC PR action; follow the [PR approval gate](../../cubrid-common/SKILL.md#pr-approval-gate).

## Clean up

After the documentation merge, perform the documentation repository's required cleanup from outside the merged task worktree. Remove only this review's worktree and branch without force, preserving valuable local material. Report any cleanup obstacle separately from successful publication. Completion requires the verified report URL, comment URL, the formal review event/URL (or recorded skip reason), and explicit status of any unfinished step.
