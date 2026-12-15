# Automated draft-only handoff (`draft-result.json`)

Read this reference only when invoked in draft-only automation mode (such as `cubrid-pr-flow`'s `draft_jira_issue` executor) with a result JSON output path.

In this mode:
- Complete steps 1 through 6 of `SKILL.md` (local commit in `my-cubrid-jira`, `cubrid-jira-dup` check, and `scripts/validate-issue-draft.py`), then **stop without creating or updating JIRA**.
- Resolve field values (`issue_type`, `parent`, `affects_versions`, `affects_later_versions`, `qa_scenario`, and OOS routing) from [Issue classification](issue-classification.md).
- Never emit `planned_versions` or `customfield_210441` (`Planned Version(s)` is triage-only for `cubrid todo` / `hornetmj`).

## `draft-result.json` schema (`schema_version: 1`)

| Field | Type / Requirement | Notes |
|---|---|---|
| `schema_version` | `1` | Fixed schema version |
| `project` | string | Target JIRA project (e.g. `"CBRD"`, `"CUBRIDQA"`) |
| `issue_type` | string | Baseline JIRA type or `"Sub-task"` |
| `parent` | optional string | JIRA key (e.g. `"CBRD-26978"`, `"CBRD-28508"`); **required** when `issue_type` is `"Sub-task"`, omit or empty otherwise |
| `affects_versions` | list of strings | Follow [Required and restricted JIRA fields](issue-classification.md#required-and-restricted-jira-fields-cbrd) (`["guava"]` for `11.5`/`develop`; empty list allowed when exempt or optional) |
| `affects_later_versions` | optional boolean | Default `false`; set `true` only for multi-version `CBRD` defects per [Issue classification](issue-classification.md#required-and-restricted-jira-fields-cbrd) |
| `qa_scenario` | optional string | `"Required"` or `"Not Required"` for `CBRD` (required for `CBRD` issue creation; omit for non-`CBRD`) |
| `summary` | string | Proposed JIRA summary |
| `draft_file` | string | Absolute path to the committed Markdown draft |
| `draft_sha256` | string | 64-char hex SHA-256 of `draft_file` |
| `docserve_url` | string or null | Personal docserve URL when available |
| `dup_candidates` | list | Duplicate candidates returned by `cubrid-jira-dup` |
| `priority` | string or null | Recommended priority when supported |
| `components` | list of strings | Evidence-backed components |
| `labels` | list of strings | Recommended labels |
| `testcases` | list of objects | `[{"path": "...", "suite": "shell|sql|medium"}]` |
