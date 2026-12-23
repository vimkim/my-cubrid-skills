# Artifact and publication workflow

Read this reference before choosing the report path. Use its validation, integration, and publication steps after the saved report passes the review criteria in `SKILL.md`. Review-only and local-draft requests stop at the requested result.

## Artifact and output requirements

- **Repository and checkout:** Locate `/home/vimkim/gh/my-cubrid-jira`. If absent, stop and ask the user to clone or create it. Follow [Document Git workflow](../../cubrid-common/references/document-git-workflow.md) to select `ARTIFACT_WORKTREE`. Require `origin` fetch and push URLs to resolve to `github.com/vimkim/my-cubrid-jira`.
- **Save location:** Reuse any matching issue file under `issues/` in `ARTIFACT_WORKTREE`. For a keyed file, use `issues/CBRD-<number>-short-slug.md` (retaining the complete leading key). With no key, save a ticket-free draft as `issues/descriptive-slug.md` without asking for a key merely to draft.
- **Characters:** Use BMP text without emoji for JIRA compatibility. Korean/CJK, box-drawing characters, arrows, circled digits, and ordinary punctuation are allowed.

## Review and publication contract

A writing request prepares a reviewed local commit in `ARTIFACT_WORKTREE`, then integrates and pushes per the Document Git workflow (Tier 1 authorizes `my-cubrid-jira` integration via `git-tier1-land`). Live JIRA creation or description update requires explicit authorization in the conversation **unless** a loaded personal profile (such as `cubrid-vimkim.md`) grants standing JIRA publication authorization (still enforcing `validate-issue-draft.py`, `cubrid-jira-dup`, `check-shared-links.py`, `my-cubrid-jira` push, required fields, AI authorship disclosure, and `Planned Version(s)` untouched); skill invocation alone does not authorize JIRA writes.

Resolve all required JIRA fields (`Affects Version/s`, `Affects Later Versions`, `QA Scenario`, `Planned Version(s)` restriction, and active OOS subtask routing) from [Required and restricted JIRA fields](issue-classification.md#required-and-restricted-jira-fields-cbrd) and [Active OOS subtask routing](issue-classification.md#active-oos-subtask-routing-115-guava-vs-next-release).

### 1. Existing issue (update description)

- Extract the complete leading key (`^([A-Z][A-Z0-9]*-[0-9]+)(?=[_.-]|$)`) and require exact equality with the target JIRA key.
- Push the Markdown commit to `my-cubrid-jira` `main` before the live JIRA update. If the push fails, stop before uploading.
- Run the `cubrid-jira` skill's publish-description workflow (`cubrid-jira update KEY --description-file <integrated-path> --from markdown --output json` dry-run, `--yes` live update, and live read-back verification).
- Changing the live JIRA summary is not part of description upload; show the proposed local title alongside the live summary and require separate explicit authorization for summary updates.
- If the live update fails after push, preserve the pushed commit, report the exact JIRA error and partial-completion state, and do not claim success.

### 2. New issue (create)

After committing and integrating the ticket-free draft, present a ready-to-review `cubrid-jira create` dry-run command block populated from [Issue classification](issue-classification.md):

```bash
cubrid-jira create \
  --project CBRD \
  --type "<JIRA type>" \
  [--parent CBRD-XXXXX] \
  [--affects-version guava [--affects-later-versions]] \
  --field 'QA Scenario={"value":"<Required|Not Required>"}' \
  --summary "<proposed summary>" \
  --description-file "<integrated-path>" \
  --from markdown \
  --output json
```

- Omit `--parent` unless `type` is `Sub-task`.
- Include `--affects-version` (and `--affects-later-versions`) only when applicable under [Required and restricted JIRA fields](issue-classification.md#required-and-restricted-jira-fields-cbrd); omit `--field 'QA Scenario=...'` for non-`CBRD` projects.
- Never pass `Planned Version(s)` (`customfield_210441`).
- Run `--yes` live creation with explicit user authorization or when a loaded personal profile grants standing JIRA creation authorization (still passing `validate-issue-draft.py`, `cubrid-jira-dup`, `check-shared-links.py`, and `my-cubrid-jira` integration first). Once a key is assigned, rename/move the draft to `issues/CBRD-<number>-<slug>.md` in a follow-up commit when retained for updates.

## Artifact identity

Inspect existing files under `issues/` and repository indexes before choosing a path. Reuse a matching file while preserving user edits and historical references. Record a source revision (exact analyzed commit, PR head, or build identity) only when evidence depends on it; never substitute an unrelated local `HEAD` or the notes repository commit.

## Review, integrate, and publish steps

1. Resolve `<validator>` to `scripts/validate-issue-draft.py` inside this skill directory and run:
   ```bash
   python3 "<validator>" "$issue_file" [--key TICKET_ID] [--supporting ...]
   ```
   Fix any errors before review and the local commit. Commit only intended task files (plus required repository indexes) in `ARTIFACT_WORKTREE`.
2. In the drafting handoff, present:
   - Report path and relevant source identity (when applicable)
   - Recommended project, JIRA type (plus underlying nature when `Sub-task`), parent key, `Affects Version/s` / `Affects Later Versions`, `QA Scenario` (for `CBRD`), and categories
   - Duplicate-check result from `SKILL.md` step 5
   - One-line summary, `Issue Triage` block, proposed title (and live summary for existing issues)
   - Task checkout/branch, local commit, validation output, and proposed integration / `cubrid-jira` operations (or the populated `cubrid-jira create` dry-run command for a new issue)
   For a draft-only request, stop here.
3. For authorized integration/publication, rerun `python3 "<validator>" "$issue_file"` without rewriting approved text, then integrate and push via [Document Git workflow](../../cubrid-common/references/document-git-workflow.md) (`git-tier1-land`). Resolve `issue_file` from the destination checkout and verify the pushed destination branch contains it.
4. Execute the authorized `cubrid-jira` workflow (description update or issue creation) using the surviving `issue_file` path from the destination checkout, then verify via live read-back and report the surviving path, commit/branch, and live JIRA URL.
