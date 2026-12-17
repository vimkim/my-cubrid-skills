---
name: cubrid-ci-analyze
description: Analyze exact-commit CUBRID GitHub Actions evidence collected by cubrid-ci, add testcase-history context with cubrid-tcc, and write an evidence-backed report in my-cubrid-docs. Use for failed-test analysis, failure attribution, root causes, or a CI analysis report for a CUBRID pull request. Use cubrid-ci status for a simple status query; repairs require a separate workflow.
---

# CUBRID CI Analyzer

Take one status snapshot and one exact-head collection, then attempt exact merge-base collection before attributing failures. Interpret each bundle with its own append-only collection observation. Collection success means the requested evidence is complete; a red CI verdict is evidence, not a collector failure.

Read [Workflow policy](../cubrid-common/SKILL.md#workflow-policy) before interpreting checks or recommending next actions. Report an isolation-related TC gate failure separately from regression failures and defer TC finalization to the final merge handoff.

## Boundaries

- Analyze the three default suites unless the user requests a subset: `test_medium`, `test_sql`, and `test_shell`. `test_sql_by_cci` is opt-in in `cubrid-ci`: add it with `--suite` only when the user asks for it or the pinned PR head reports a `gha-ci: test_sql_by_cci` status (section 1).
- Use the snapshot available now. Add `--wait` only when the user explicitly asks to wait.
- Keep exact-head and baseline collection mechanics in `cubrid-ci`: accept its run selection, provenance checks, failure inventory, durable paths, and retained-evidence verification. Use `cubrid-tcc` for testcase history under section 3b.
- Read testcase source at the recorded Git revision from the local testcase repositories. Preserve source and testcase worktrees and indexes unchanged.
- Separate observations, inferences, and unknowns. Every causal claim needs a PR relation, confidence, falsifier, and concrete next action.
- Write a full head analysis only when `report_mode.py` permits `full` for the verified head evidence (section 2). Missing baseline evidence limits comparison without downgrading a validated head inventory. For any incomplete, interrupted, or unvalidated collection, write a bounded warning report and make no regression or root-cause conclusion.
- Locate the report repository at `/home/vimkim/gh/my-cubrid-docs`. Before writing, follow [Document Git workflow](../cubrid-common/references/document-git-workflow.md) to select its task checkout, commit the reviewed report locally, and integrate it as that workflow authorizes.
- This workflow writes collector-owned evidence and Git cache data, Chronicle-owned history evidence and index data, plus documents in the report repository. Keep provider acquisition in the respective CLI; trigger, cancellation, comments, testcase/source edits, reproduction, repairs, and source/testcase merges require their own authorized workflow. For unsupported evidence sources, follow the separately labeled fallback boundary in [CI evidence](../cubrid-common/references/ci-evidence.md); integrity failures never authorize bypass.

## 1. Snapshot and collect once

Require `cubrid-ci`, `jq`, `gh`, and `cubrid-pr-status`. Run `cubrid-ci doctor --json`; stop with its diagnostics if setup is not healthy. Record `cubrid-ci --version` for the report. Probe once for retained-evidence verification; `VERIFY_AVAILABLE=0` means the installed collector predates it and section 2's fallback applies:

```bash
if cubrid-ci verify --help >/dev/null 2>&1; then VERIFY_AVAILABLE=1; else VERIFY_AVAILABLE=0; fi
```

Run exactly one delegated status command. Pass the supplied PR number or URL; when none was supplied, run it from the user's CUBRID worktree without a PR argument.

```bash
CI_ANALYSIS_TMP=$(mktemp -d -t cubrid-ci-analysis.XXXXXX)
STATUS_JSON="$CI_ANALYSIS_TMP/status.json"
RESULT_JSON="$CI_ANALYSIS_TMP/result.json"
ASSESSMENT_JSON="$CI_ANALYSIS_TMP/assessment.json"
COLLECTOR_VERSION=$(cubrid-ci --version)
PR_REF=${PR_REF:-}

if [[ -n "$PR_REF" ]]
then
  cubrid-ci status "$PR_REF" --json >"$STATUS_JSON"
else
  cubrid-ci status --json >"$STATUS_JSON"
fi
```

Set `PR_REF` to the supplied PR number or URL before running the block; leave it empty for current-directory discovery.

Require a CUBRID PR identity and a 40-character `.pr.head_sha`. Pin that SHA and run exactly one collection command, passing the resolved PR explicitly so collection is independent of the report process's directory:

```bash
PINNED_PR_URL=$(jq -er '.pr.url' "$STATUS_JSON")
PINNED_HEAD=$(jq -er '.pr.head_sha' "$STATUS_JSON")
SUITE_ARGS=()
# Any --suite replaces cubrid-ci's three-suite default, so the opt-in
# suite is added together with the defaults.
if jq -e --arg head "$PINNED_HEAD" 'any(.checks[]?;
    .name == "gha-ci: test_sql_by_cci" and .current.reported_for_sha == $head)' \
    "$STATUS_JSON" >/dev/null
then
  SUITE_ARGS=(--suite test_medium --suite test_sql --suite test_shell --suite test_sql_by_cci)
fi
# For a user-requested subset, replace the list with concrete pairs such as:
# SUITE_ARGS=(--suite test_sql)

COLLECT_STARTED=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)
if cubrid-ci collect "$PINNED_PR_URL" --commit "$PINNED_HEAD" \
    "${SUITE_ARGS[@]}" --json >"$RESULT_JSON"
then
  COLLECT_EXIT=0
else
  COLLECT_EXIT=$?
fi
```

Capture the collection exit and keep `RESULT_JSON` even when it is empty or a structured error. Exit `0` means all requested suites are complete, including terminal red suites. Exit `3` means evidence is unfinished or unavailable. Exits `2`, `4`, `5`, or `6` are input, trust, remote, or storage failures; keep their structured diagnostic for the report. Section 2 decides which report the evidence permits.

Run each head command exactly once. Section 2 verifies the bundle this invocation produced; never select an older bundle as the current result.

## 2. Verify the observation and bundle

`cubrid-ci verify` establishes offline whether `RESULT_JSON` came from one unique collection observation and whether its retained evidence is intact. It owns observation selection (including an interrupted or failed run that printed no result), schema, identity, manifest, path, digest, count, failure-file, binary-budget, and rerun-lineage checks. When `VERIFY_AVAILABLE` is `0`, use the fallback at the end of this section instead. Otherwise pass the pins, the same suite filters, and the collection start time:

```bash
VERIFY_JSON="$CI_ANALYSIS_TMP/verify.json"
if cubrid-ci verify "$RESULT_JSON" --pr "$PINNED_PR_URL" --pr-head "$PINNED_HEAD" \
    "${SUITE_ARGS[@]}" --since "$COLLECT_STARTED" --json >"$VERIFY_JSON"
then
  VERIFY_EXIT=0
else
  VERIFY_EXIT=$?
fi
jq -e '(.assessment // error("no verification assessment")) + {baseline: "not_assessed"}' \
    "$VERIFY_JSON" >"$ASSESSMENT_JSON"
```

Exit `0` means fully verified evidence. Exit `3` means unfinished, interrupted, failed, unselected, partial, or superseded evidence. Exit `4` means the retained evidence contradicts itself or the pins. Exit `6` means a local read failure, such as a permission error. Each of these writes an `.assessment`. Exit `2` is an invocation error without one, and `jq` then fails: correct the arguments and run `verify` again, since it only reads local files. If `verify` cannot produce an assessment at all, use the fallback.

`verify` establishes the facts; `report_mode.py` applies its decision table to them. From the skill source directory, run `python3 scripts/report_mode.py "$ASSESSMENT_JSON"`. Rerun it with the baseline state after section 3a. Its `mode` is the strongest permitted head output: `full` permits the complete report, `warning` permits only the bounded warning report, and `stop` permits no report. Never upgrade its decision. `comparison_scope: validated_cases_only` permits bounded comparative claims only for the cases validated under the shared comparison contract; it never proves a regression by itself.

Use the verification report as the evidence index:

- Read testcase verdicts only from suites whose `summary` is `validated`, at `<output_dir>/<path>`.
- For a suite with `rerun_sources`, follow [Rerun evidence](../cubrid-common/references/ci-reruns.md) to keep newly executed counts, carried-forward verdicts, and source failures distinct.
- Read the acquisition ledger and binary budget from `<observation_dir>/result.json`. Cite each `.issues[]` entry as a diagnostic.

An `interrupted` observation records a stopped local collector process. It does not establish a provider, workflow, suite, or testcase failure. Write a warning report from its request and retained files, without assigning CI causality.

**Collector without `verify`.** When `VERIFY_AVAILABLE` is `0`, record the missing capability and collector version as a limitation, and treat the bundle as unvalidated raw evidence. Write `ASSESSMENT_JSON` with `observation: unvalidated`, `manifest: missing`, `requested_summaries: none`, both booleans `false`, and `baseline: unavailable`. Set `identity` to `established` only when `RESULT_JSON` is a command result whose `.pr.number` and `.commit` equal `STATUS_JSON`'s `.pr.number` and `.pr.head_sha`, and to `unknown` otherwise. `report_mode.py` then permits at most a warning report. Name installing a collector that provides `verify` as the next action.

`running`, `not_observed`, `job_level_failure`, and `collection_failed` are distinct states. Do not infer a test verdict for a suite without a validated complete summary.

For incomplete terminal observations, report each requested shard as `retained`, `failed`, or `not_attempted` from the verified observation's acquisition ledger. A retained shard means its raw response set was durably acquired; it is not a suite verdict and does not support regression attribution without a validated suite summary. Report suite-level and shard-level acquisition failures with their precise stage, sanitized endpoint, consumed response bytes, and diagnostic. Report `not_attempted` as unknown, not failed. Treat binary bytes consumed by excluded or interrupted transfers as spent budget, and describe absent later binaries as budget-limited rather than provider-absent when the observation says the total budget was exhausted.

## 3. Inspect exact evidence and source

First read [Known CI issues](../cubrid-common/references/known-ci-issues.md) and apply its rules to each failure.

For a complete bundle, read the manifest, each validated summary, failure metadata, `message.txt`, optional `diff.txt`, and only the targeted raw text named in `raw/index.json` that bears on a failure. An absent diff with `diff_extraction: not_available` is an observed limitation, not missing-message evidence and not proof that outputs matched.

For each failure, select the testcase SHA from the matching summary shard and choose the local repository:

| Suite | Local Git repository |
|---|---|
| `test_medium`, `test_sql`, `test_sql_by_cci` | `/home/vimkim/gh/cubrid-testcases/develop` |
| `test_shell` | `/home/vimkim/gh/cubrid-testcases-private-ex/develop` |

`test_sql_by_cci` runs the `sql` cases through CCI on the release build. Its expected output is the `.answer_cci` file when one exists, otherwise the `.answer` file; the message's `** Expected :` line names the one used. Compare against that file, not the CSQL `.answer`.

Require the recorded commit and full testcase path to exist, then read it with `git -C <repo> show <sha>:<path>`. Use the same form for related answer or fixture paths. Never checkout, reset, fetch, or modify the testcase repository. If the local object or path is absent, record the exact source as unknown and keep the conclusion bounded. A PR run builds a tested merge of the PR head and its base tip, and its testcase revision can be a merge too: read [Map each TC to its repository](../cubrid-common/references/ci-evidence.md#map-each-tc-to-its-repository) for the fields and for sources that exist only in the merge.

Inspect CUBRID code only from a local checkout proven to contain the manifest commit (and `tested.engine.merge.base`, when present), using `git show <commit>:<path>` where practical. A different local `HEAD` is context, not exact evidence. Consult relevant material in `my-cubrid-docs` and `my-cubrid-jira` when it directly informs attribution.

## 3a. Acquire and compare the exact merge-base baseline

Develop commits currently carry no `test_sql_by_cci` status. When `SUITE_ARGS` includes it, expect the baseline to report that suite as `not_observed` and exit `3`. Record that suite as having no baseline, and compare the other suites from their own per-suite results.

For PR failure attribution, read [Merge-base comparison](../cubrid-common/references/ci-baseline.md). Run one baseline collection with the same suite filters, then verify it against the head pins:

```bash
BASE_RESULT_JSON="$CI_ANALYSIS_TMP/base-result.json"
BASE_VERIFY_JSON="$CI_ANALYSIS_TMP/base-verify.json"
if cubrid-ci collect-base "$PINNED_PR_URL" "${SUITE_ARGS[@]}" --json >"$BASE_RESULT_JSON"
then
  BASE_EXIT=0
else
  BASE_EXIT=$?
fi
cubrid-ci verify "$BASE_RESULT_JSON" --pr "$PINNED_PR_URL" --pr-head "$PINNED_HEAD" \
    "${SUITE_ARGS[@]}" --json >"$BASE_VERIFY_JSON"
BASELINE=$(jq -r '.baseline // "unavailable"' "$BASE_VERIFY_JSON" 2>/dev/null)
BASELINE=${BASELINE:-unavailable}
jq --arg baseline "$BASELINE" '.baseline = $baseline' "$ASSESSMENT_JSON" >"$ASSESSMENT_JSON.next"
mv "$ASSESSMENT_JSON.next" "$ASSESSMENT_JSON"
```

`BASELINE` is `validated_exact`, `partial_exact`, `unavailable`, or `invalid`. It is `unavailable` when the installed CLI lacks `collect-base` or `verify`; source changes in another checkout do not establish installed support. The pins make `verify` reject a baseline resolved from another PR or head. The saved result's `.selection.baseline` target tip, exact merge base, and observation time establish the comparison identity. A malformed, partial, or missing baseline constrains comparison; preserve the independently verified head report.

Compare each exact testcase path and observed signature with the validated baseline evidence, preserving test revisions and configuration differences. Classify head failures as `also_observed_on_base`, `additional_on_head`, or `uncomparable`, and record `base_only` separately. Partial comparison permits conclusions only for suites whose baseline `summary` is `validated`, and for matching cases within them. Neither a valid baseline nor the gate's permission establishes causality.

When the head summary has `tested.engine.merge`, complete [Account for the tested base](../cubrid-common/references/ci-baseline.md#account-for-the-tested-base) before attributing a failure to the PR.

## 3b. Check testcase failure history

For a complete validated head bundle with testcase failures or errors, read [Testcase history with Chronicle](../cubrid-common/references/ci-evidence.md#testcase-history-with-chronicle). Follow it for each distinct failed testcase, using `cubrid-tcc` when installed. It defines suite selection, the one-run index refresh, occurrence matching, and the evidence needed for recurrence, matching symptoms, or suspected flakiness.

Keep historical context separate from the exact merge-base classification. Record unavailable history and unresolved identities as unknown. History cannot upgrade the report-mode gate, supply a missing validated baseline, or change the current failure inventory.

When `cubrid-tc-health` is installed, you may query `cubrid-tc-health pr <PR_NUMBER> --no-fallback --json` (or `diagnose <CASE> --suite <SUITE> --no-fallback --json`) as supplementary cached pre-triage context (for 14-day flaky stats, `fix_available_rebase` hints, and `what.tracking_issues` keys); treat exit `75` (`DAEMON_UNAVAILABLE`) as non-fatal, label any cited fields clearly as a cached snapshot separate from verified exact-commit merge-base attribution, and never use it to upgrade `report_mode.py`.

## 3c. Check duplicate JIRA issues for new-bug candidates

For any failure whose `PR relation` is `unlikely` (or `also_observed_on_base`) and that is not already linked to an active issue in `cubrid-tcr` or [Known CI issues](../cubrid-common/references/known-ci-issues.md), check existing JIRA issues with `cubrid-jira-dup candidate-find --json` when installed before classifying it as a `new_bug_candidate`. Record matching issue keys and note unavailable `cubrid-jira-dup` state as unknown rather than assuming the failure is new. If `cubrid-tc-health` returned `what.tracking_issues` keys, verify those candidate keys as well without skipping `cubrid-jira-dup candidate-find --json` when `cubrid-tc-health` is unavailable or returns no match.

## 4. Write the report

If `$asd-ste100` is available, use its STE-flavored mode for English report prose.
Use Strict mode for procedures. Preserve evidence labels, identifiers, uncertainty,
and the strength of causal claims. Keep the report's requested language.

Select `ARTIFACT_WORKTREE` using the Document Git workflow before creating report files or directories. Derive the directory identity from a `CBRD-<number>` in the validated PR title, otherwise use `PR-<number>`. Apply the shared naming and reuse rules, reusing existing directory spelling as required by the report repository. A new report can use:

```text
<existing-or-new-identity-directory>/ci-analysis.md
```

Before updating a report, compare its PR, full commit, requested suites, runs/attempts, observation time, and completeness. Extend a matching ongoing report without losing earlier observations. Keep a separately cited snapshot or distinct scope in its own file, using a meaningful discriminator only when needed. Record exact identities inside the report and relevant scope in the index.

Lead with the result, analyzed scope, limitations, and next action. Put detailed evidence in later sections or tables. Use sections only when they carry relevant content. For a complete manifest, cover:

1. Summary and limits of the conclusion.
2. CI snapshot with each suite's state, run/attempt link, verdict, and reconciled counts.
3. Evidence scope: exact commit, tested merge and its base when present, collection time, collector version, evidence directory, testcase revisions, and limitations.
4. Failure inventory: suite, full testcase path, result, observed signature, baseline classification, category, PR relation, and confidence. Reconcile head, shared, additional, uncomparable, and baseline-only counts separately.
5. Root-cause analysis grouped by cause. For every group, label observed evidence, inference, unknowns, falsifier, and next action.
6. Baseline comparison: pinned head/target/merge-base identities, discovery coverage, selected runs/attempts, exact input revisions, affected-file equality evidence, configuration differences, and comparison limitations. Include an explicit unavailable-baseline statement when applicable.
7. Testcase history: selected occurrence, earlier failures and their Engine/testcase revisions, symptom comparison, flakiness assessment, query scope, freshness and coverage limitations, and retained evidence references. State when history or correspondence with the selected failure is unavailable. If there are no testcase failures or errors, omit the history section.
8. Prioritized actions and an evidence-file inventory. Keep pre-existing signatures visible as separate follow-up work; they do not waive CI requirements.

Classify PR relation as `direct`, `plausible`, `unlikely`, or `unknown`; classify confidence explicitly. A terminal red job with no testcase records is a job-level failure, not an empty passing suite. If complete evidence contains no failures or errors, say so and do not manufacture analysis.

For an incomplete, interrupted, or unvalidated-but-identified bundle, write only: identity, observation outcome, suite-state table, acquisition ledger, completed evidence that was actually validated, binary-budget limitations, structured diagnostics, unknowns, and actions needed to obtain validated terminal evidence. Put a prominent statement that no regression or root-cause conclusion is supported by this snapshot.

Never include credentials, headers, signed URLs, or environment values.

## 5. Reconcile and hand off

Re-read the saved report against the selected manifest and evidence. Require every requested suite to appear exactly once, every validated failure/error to appear exactly once, all totals to reconcile, every comparison to reconcile against the independently validated baseline and input scope, every attribution to cite concrete evidence, and every inference to have a falsifier. Check historical claims against retained occurrences, symptom evidence, and identity/coverage limitations. Correct discrepancies before sharing.

Before the handoff, do the [Record what the analysis learned](../cubrid-common/references/known-ci-issues.md#record-what-the-analysis-learned) procedure for every analyzed testcase failure. Skip it only when `cubrid-tcr` is not installed or exits with code 2; record that limitation in the report.

- Add a signature with `cubrid-tcr signature add` for a recurring failure shape that matched no signature. Then rerun the batch check with `--record`.
- Add a `cubrid-tcr link --relation suspected` for an unconfirmed related issue.
- Add a `cubrid-tcr note` for a fact that a later reader needs.
- If a failure that this PR did not cause recurs across PRs or on `develop`, and no rule covers it, propose a `cubrid-tcr rule add` to the user. Do not approve the rule yourself.
- When any `cubrid-tcr` write was performed and `cubrid-tc-health` is installed, run `cubrid-tc-health refresh --wait` (best-effort; non-fatal if the daemon is unavailable) so the dev2 TC health dashboard reflects the new TCR records immediately.

List each `cubrid-tcr` write and each proposed rule in the report and in the handoff.

Complete the Document Git workflow's local review and task commit, including any required report index. Return the report path, exact analyzed commit, suite states and counts, incomplete-evidence warnings, task checkout/branch and report commit, checks, and the highest-priority next action. Integrate the report into `main` under the same workflow before the handoff, without asking, when the user's Git workflow pre-authorizes it (Tier 1). Ask only when it does not.

### Machine-readable summary (`analysis-summary.json`)

When invoked with a summary output path (for example by `cubrid-pr-flow`), write `analysis-summary.json` with `schema_version: 1` containing:

- `pr_number`, `head_sha` (40-char), and `classification` (`pr_defect`, `known_ci_issue`, `new_bug_candidate`, `incomplete_evidence`, or `no_failures`)
- `probable_causes`: list of concise Korean root-cause strings (ordered by confidence/impact)
- `rerun_recommendation`: optional object (`eligible` bool, `auto_rerun` bool, `mode` `"comment"` for `/run rerun <source_run_id>` or `"gh_rerun_failed"`, `source_run_id` positive int, `suites` list from `shell`, `sql`, `medium`, `sql_by_cci`, `reason` string) or `null`. Set `auto_rerun` to `true` only when every red suite's failures are explained by a `cubrid-tcr` `known` rule, verified flaky history, or a wholly dead shard (`found=no`), with no `pr_defect`, no `new_bug_candidates`, and no `/run rerun` disqualifier (`held`, `rerun_short > 0`); otherwise set `auto_rerun` to `false`.
- `new_bug_candidates`: list of candidate objects (`testcase`, `suite`, `symptom`, `dup_candidates`)
- `report_path` and `report_url` (docserve or published report URL)
