---
name: cubrid-jira-issue-write
description: Write or revise Korean CUBRID JIRA issues and bundled Sub-tasks for triage, explaining the problem, its consequences, and the outcome needed. Use when drafting new CBRD/CUBRIDQA tickets, creating Sub-tasks, or revising existing issue descriptions for publication through cubrid-jira.
---

# CUBRID JIRA Issue Writer

Write an evidence-based issue that a colleague can understand without prior knowledge of the subsystem. Explain the problem, its consequences, and the outcome needed for triage. Leave implementation choices for ANALYSIS unless an existing decision applies.

## Authority and scope

- Before interpreting issue ownership or proposing an assignee, read [Workflow policy](../cubrid-common/SKILL.md#workflow-policy).
- Apply the user's current instructions over this skill's defaults and the [company OPEN guideline](https://dev.cubrid.org/dev-process/jira/open) (a legacy baseline, not a requirement to finish design before triage).
- Default format: concise Korean 한다체, a one-line summary below the title, the four `Issue Triage` fields, a horizontal rule (`---`) before `## Description`, English `##` headings, and Korean `###` headings when needed. Follow an explicit user request to change the format.
- Read [artifact and publication rules](references/publication.md) before choosing an output path. When invoked in draft-only automation mode (`draft-result.json`), read [automation handoff](references/automation-handoff.md).

## Drafting workflow

1. **Establish the problem and evidence.** Read the conversation, supplied findings, source/logs, and the live ticket via `cubrid-jira` when a key is known. Attribute user reports and distinguish them from independently verified observations.
2. **Classify and resolve required JIRA fields.** Read [Issue classification](references/issue-classification.md) for JIRA types, `Affects Version/s`, `Affects Later Versions`, `QA Scenario`, the `Planned Version(s)` restriction, and active OOS subtask routing. Recommend classification from evidence; ask only when ambiguity changes the problem, scope, or publication target.
3. **Develop the triage argument.** Explain the problem, impact, and needed outcome before considering solutions. Expose unresolved discrepancies rather than guessing; record non-blocking unknowns as ANALYSIS questions.
4. **Compose and save.** Resolve `ARTIFACT_WORKTREE` and the target file path via [artifact and publication rules](references/publication.md), then save one report and revise it in place.
5. **Check for existing issues.** Run `cubrid-jira-dup candidate-find` (via `cubrid-jira-dup`) on the saved report file so the check uses the new text. Add confirmed related issues where helpful, and recommend commenting instead of creating a duplicate. For non-`CBRD` projects (such as `CUBRIDQA`), also run 2–3 `cubrid-jira jql` queries with distinctive terms (`project = CUBRIDQA AND text ~ "<terms>" ORDER BY created DESC --fields summary,status,resolution,issuetype,created --max 50 --output json`) and report them as a manual search.
6. **Validate and review.** Run `scripts/validate-issue-draft.py` on the saved file and apply the Review criteria below. In draft-only automation mode, stop here and follow [automation handoff](references/automation-handoff.md).
7. **Commit, hand off, and publish.** Follow [artifact and publication rules](references/publication.md) for local commit, drafting handoff (`cubrid-jira create` or `update` dry-run), Tier 1 integration, and authorized live publication.
8. **Link CI testcases.** After publishing an issue that reports CI testcase failures, run `cubrid-tcr link "$TC_PATH" --suite "$SUITE" --issue CBRD-n --relation tracks` (skip if no CI testcase is involved or `cubrid-tcr` is unavailable).

## The triage argument

Use these three questions to verify the draft, not as required headings:

- **Problem:** What task, condition, current behavior or unmet need, and expected outcome define the gap? Ground it in an observation, requirement, or attributed report; a proved root cause is not required before triage.
- **Impact:** Who experiences what concrete cost or risk? Separate verified product or official company CI/QA facts from consequences seen only in personal tooling (`cubrid-ci`, `cubrid-tcc`, `cubrid-tcr`, `work-tracker`): report the underlying product or official CI defect rather than a personal tool error.
- **Needed outcome:** What does resolving this issue enable? Include workarounds, urgency, or deferral cost only when evidenced. Propose an analysis owner only when requested or supported, attributed to its source.

## Output structure

```markdown
# [TAG] 문제 또는 필요한 결과를 나타내는 한국어 제목

**한 줄 요약**: <이슈가 생긴 계기와 이번에 다룰 문제 또는 필요한 결과를 한 문장으로 설명한다.>

## Issue Triage

**이슈 수행 목적**: <문제가 해결되었을 때 얻어야 할 결과>

**이슈 수행 이유**: <문제와 발생 조건, 지금 검토할 근거>

**영향**: <누가 어떤 결과를 겪는지, 확인된 범위와 중요한 불확실성>

**이슈 수행 방안**: TBD - ANALYSIS 단계에서 해결 방안과 구현 범위를 결정한다.

---

## Description

<어떤 작업에서 무슨 문제가 생기는지, 어떤 결과가 필요한지 설명한다. 확인한 근거와 중요한 미확인 사항을 덧붙인다.>
```

- **Title & `[TAG]` convention:** Use lightweight tags such as `[OOS]`, `[CI]`, `[TC]`, or `[Bug][모듈]` when they speed up triage scanning; omit tags when a plain Korean title is clearer. Show the local title separately from any live JIRA summary in the handoff.
- **One-line summary:** Let a team lead immediately answer "What is this issue about?" Include concrete problem/outcome and origin when known (e.g., for PR follow-ups: `PR #<번호>에서 <구체적인 문제>를 지적한 리뷰 댓글에 대응하여, <필요한 결과>를 다루는 후속 이슈다.` with link).
- **Self-contained `Description`:** Keep the four `Issue Triage` fields as the executive scan block and let `## Description` stand on its own with code paths, logs, tables, and concrete unknowns. Restating core problem/context from the top summary so `Description` reads completely is fine; keep prose concrete and free of process boilerplate. Add `## Triage Request` only when it clarifies a specific request.
- **`이슈 수행 방안`:** Default to `TBD - ANALYSIS 단계에서 해결 방안과 구현 범위를 결정한다.` Summarize an explicit, already agreed direction with its source, or frame a code-verified fix direction explicitly as an ANALYSIS candidate.
- **Bundled Sub-tasks:** When grouping 2+ closely related small defects into one Sub-task, place a summary table (`#`, `모듈`, `대상 함수`, `소스 위치`, `근거/검출 도구`) at the top of `## Description`, followed by numbered `### 1. ...` subsections and shared `## Test Build` / `## Repro`.
- **Optional alternative comparison:** Include `## Options for Analysis` only when early tradeoff comparison helps or the user requests it; follow [options comparison](references/options-comparison.md).

### Evidence and sections by issue type

Omit empty or inapplicable sections; a missing reproduction or root cause does not block a draft. Resolve all JIRA field values (`Affects Version/s`, `Affects Later Versions`, `QA Scenario`, `Planned Version(s)` ban, OOS parent routing) from [Issue classification](references/issue-classification.md).

| JIRA type | Additional sections and triage-stage content |
|---|---|
| Correct Error | Use `Test Build`, `Repro`, `Expected Result`, `Actual Result`, or `Additional Information` where useful. Include the smallest observed example, build/revision, and copyable setup/commands; mark unexecuted steps as proposed and distinguish tested from untested versions. |
| Improve Function/Performance, Development Subject, Refactoring | Name the requested capability in the title and purpose. Use `Specification Changes`, `Acceptance Criteria`, or `Definition of done` for observable outcomes and constraints; include `Implementation` only for an agreed direction or analysis question. |
| Internal Management, Task | Keep the shared explanation; add deliverables, dependencies, or completion evidence when useful. An investigation can finish with evidence and a decision. |
| Sub-task | Link the parent context, state the child assignment boundary, and summarize bundled items in a table when grouping multiple defects. |

## Korean prose style

- **Verb-centered clauses:** Prefer direct verb clauses over chained nominalizations (`~의 수행을 통한 ~의 개선` → `~를 수행해 ~를 개선한다`).
- **Lead with condition, subject, and evidence:** Start sentences with the trigger condition or affected module rather than empty meta-openers (`본 이슈는 ~를 개선하기 위한 것이다`), unless stating a Sub-task's parent relationship.
- **Examples:**
  - Weak: `본 이슈는 정적 분석 결과의 검토를 통한 NULL 역참조 결함의 수정을 목적으로 한다.`
  - Better: `LOG_REPLICATION_STATEMENT 경로에서 class_name이 NULL로 남아 flush 마킹 시 strcmp(NULL, ...) 크래시가 발생한다.`

## Portable evidence and validation

Run the unified draft validator before review, local commit, and live publication (replace `<skill-dir>` with this skill's directory):

```bash
python3 "<skill-dir>/scripts/validate-issue-draft.py" "$issue_file" [--key CBRD-NNNNN] [--supporting ...]
```

- It enforces UTF-8, key match (when `--key` is passed), shared link safety (`check-shared-links.py`), BMP/no-emoji characters, zero personal `just` commands, required opening structure, and absence of `## AI-Generated Context`.
- It emits non-blocking **warnings** for personal-tool mentions (reframe as official product/CI impact or label as a non-official example verifier) and inline code spans directly followed by Hangul (preserve natural Korean prose; `cubrid-jira` handles Wiki spacing).
- Use project commands (CMake, `ctest`, native testkit) rather than personal `just` recipes; match the runner to the evidence rather than substituting CTP for a focused native testkit run.

## Review criteria

The report is ready when:
1. **One-line summary:** Explains the concrete problem/outcome and origin (PR link/comment when a follow-up) without requiring prior subsystem context.
2. **Problem & Evidence:** Current state, expected behavior, and gap are explicit; observations, user reports, inferences, and unknowns are distinguishable.
3. **Impact:** Connects technical symptoms to concrete user/QA/operator cost or risk without inventing urgency or presenting personal-tool errors as official CI impact.
4. **Stage:** Leaves unselected design decisions for ANALYSIS; any options table critically compares candidates without silently picking one.
5. **Consistency:** Title, one-line summary, `Issue Triage`, `Description`, and acceptance/expected results describe the same scope; classification suggestions stay separate from live JIRA fields.
6. **Validation:** `scripts/validate-issue-draft.py` exits 0 and `cubrid-jira-dup` duplicate check is reported.
