# Review report contract

Save the report with the pinned snapshot. Use full revision SHAs in metadata. Use commit-specific source links when available. Otherwise use paths, line numbers, symbols, and the recorded SHA. Keep logs in the evidence directory.

## Report contents

Start with the user's review goal and the most consequential result. Then include the following information.

### Verdict and follow-up

Use one verdict:

| Verdict | Meaning |
|---|---|
| `changes-required` | At least one defect requires a change, with a retained reproduction and coordinator replay that demonstrates the failure. |
| `no-confirmed-findings` | No confirmed defect remains, all applicable planned coverage is complete, and no material unverified risk remains. |
| `incomplete` | Required analysis or evidence remains. |

Confirmed defects take precedence over `incomplete`. Keep coverage status separate, so `changes-required` can also have incomplete coverage. State `Follow-up review required` as `yes` or `no`. Explain the reason. Identify whether unresolved work must precede merge or is optional evidence.

### Confirmed findings

Order findings by impact. Use the following priorities:

- `P0` requires immediate action for a demonstrated critical failure with broad reach.
- `P1` covers high-impact defects such as reachable data loss, corruption, isolation failures, crashes, or severe availability loss.
- `P2` covers other demonstrated correctness or material performance defects.
- `P3` covers low-impact defects that still have a concrete consequence.

For each finding, include the reviewer contract's candidate fields after adjudication. Give the shortest source location that shows the defect. Include the retained probe, exact command, expected behavior, actual output, and coordinator replay result. Source-only arguments belong in unverified risks. Describe a missing test as missing evidence, not as proof of a defect.

### Safety facts and effects outside the diff

State what behavior changed and which unchanged consumers depend on it. For each material effect, record the fact that makes it safe. Include the owner, pinned source locations, evidence level, probe result, tested conditions, and remaining uncertainty.

Separate risks cleared by evidence from unproven safety facts. Avoid assigning a numeric probability without supporting data. State reachability, required conditions, and consequences instead. Include the cheapest check required before merge for each material unresolved risk.

### Coverage and verification

Link `coverage.md`. Include every changed path or a clearly enumerated path group. Each row records its reviewer, invariant, evidence, result, and remaining action. Include shared challenge questions, both reviewers' models, and their independent results. Record missing second checks and not-applicable domains with their reasons.

List checks actually run, with their exact commands, revisions, configuration, exit status, and artifact paths. Distinguish passed, failed, inconclusive, and not-run checks. A build failure from missing dependencies does not establish a defect in the PR.

State unavailable source, missing specifications, untested configurations, reviewer dropouts, and unexamined interleavings. Record PR movement separately from the snapshot findings. Avoid a numeric completeness percentage unless its denominator is defined.

### Unverified risks and dropped candidates

Keep unproven risks separate from confirmed findings. Include source-only concerns and reproduced candidates awaiting coordinator replay. Give each risk an owner and a decisive next check. A material unresolved risk makes coverage incomplete and requires a handoff.

Record dropped counts by reviewer and a reason for each significant rejection. Distinguish a disproven hypothesis from an unverified one. Retain inconclusive replay attempts. Summarize duplicate candidates under their accepted root cause.

Separate pre-existing defects from findings attributed to the reviewed change. Link them only when the evidence supports their relevance.

### Budget accounting

Record the budget mode, per-assignment targets, any explicit limits, actual agent count, and allocation by assignment. State that no hard cap was enforced, or name the mechanism that enforced an explicit limit. Separate measured usage, estimates, and unknown usage. Include coordinator usage and continuation work. State whether each explicit limit or optional target was met, exceeded, or unverifiable.

Do not claim compliance merely because all reviewers returned short reports. Do not omit incomplete coverage to make a budget-limited review appear complete.

## Handoff contents

Create `handoff.md` when follow-up review is required. Write a self-contained brief for a fresh coordinator. Include these items:

1. The user's goal and the exact reason this review stopped.
2. Repository, PR URL when present, comparison mode, full base and head SHAs, merge-base SHA when used, and patch hash when applicable.
3. Report, manifest, coverage, evidence, specification, and policy locations.
4. Confirmed findings and unresolved questions with stable IDs. Include unproven safety facts, evidence levels, disagreements, and failed reproduction attempts.
5. Inspected scope and the precise remaining paths, invariants, configurations, or delta revisions.
6. Next commands and required environment. Include build and testcase identities, containment requirements, and existing runtime resource ownership.
7. The remaining budget and its measurement status. State which new work requires a new allocation. Reuse of an assignment does not reset its budget.
8. A proposed focused assignment for each unresolved question and its completion condition. Include retained probes, missing coordinator replays, and missing independent challenges.
9. Conditions for finishing the review, including revalidation of changed source and affected callers after a fix.

For a changed PR, keep the old snapshot intact. Pin the new base and head before reviewing the delta. Revisit affected invariants beyond the new hunks. Preserve stable finding IDs when their root causes remain the same.

End the handoff with a resumable request that names this skill, the manifest path, the pinned scope, and the unresolved IDs. A handoff authorizes no new spending or publication by itself.

## Machine-readable verdict

When `verdict.json` is requested (for example by `cubrid-pr-flow`), write one JSON object with `schema_version: 1`:

```json
{
  "schema_version": 1,
  "pr_number": 8504,
  "base_sha": "<40-char>",
  "head_sha": "<40-char>",
  "merge_base_sha": "<40-char>",
  "verdict": "no-confirmed-findings | changes-required | incomplete",
  "follow_up_required": false,
  "findings_count": {"P0": 0, "P1": 0, "P2": 0, "P3": 0},
  "blocking_count": 0,
  "minor_findings": ["optional concise P3 or non-blocking item"],
  "findings_summary": "한두 문장 요약",
  "report_url": "https://github.com/vimkim/my-cubrid-docs/blob/main/...",
  "comment_url": "https://github.com/CUBRID/cubrid/pull/8504#issuecomment-...",
  "review_event": "APPROVE | REQUEST_CHANGES | ",
  "review_url": "https://github.com/CUBRID/cubrid/pull/8504#pullrequestreview-...",
  "approval_url": "https://github.com/CUBRID/cubrid/pull/8504#pullrequestreview-..."
}
```

Record `report_url` and `comment_url` from the verified publication step (empty string only when local-only or publication failed). Record `review_event` (`"APPROVE"`, `"REQUEST_CHANGES"`, or `""`) and `review_url` from the verified [formal review submission](pr-publication.md#submit-the-formal-review-approve-or-request_changes), and set `approval_url` to the verified `APPROVE` URL (or an empty string when no `APPROVE` was submitted). `blocking_count` counts confirmed `P0`/`P1`/`P2` defects (and `>= 1` when `follow_up_required` is `true` for a material unresolved risk), while `minor_findings` lists concise `P3` or non-blocking improvements. `review_event`, `review_url`, `approval_url`, `blocking_count`, and `minor_findings` are optional for backward compatibility, so `schema_version` stays 1.
