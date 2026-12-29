<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="my-cubrid-skills: 18 Claude Code and Codex skills for CUBRID engine development">
  </picture>
</p>

<p align="center"><strong>English</strong> · <a href="./README.ko.md">한국어</a></p>

`my-cubrid-skills` packages 18 Claude Code and Codex skills for CUBRID database engine development, covering JIRA triage reports, preset builds, native `cubrid-testkit` verification, two-step draft PRs, CI root-cause analysis, and user-invoked merges. It also ships a vendored `tools/sync_skills.py` engine that stages installations through `skills@1.7.0` and protects edited or foreign-owned skills.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="my-cubrid-skills workflow from JIRA triage through build and testkit, 2-step draft PR, review and CI, and manual merge, backed by cubrid-common and just sync">
  </picture>
</p>

The skills split read-only diagnostics from external writes: `cubrid-jira-issue-write`, `cubrid-build`, and the three native `cubrid-test-*-run` runners gather verified artifact verdicts, while `cubrid-pr-create` saves Korean drafts in `my-cubrid-docs` for review before opening or updating GitHub PRs. `cubrid-code-review`, `cubrid-ci-trigger`, and `cubrid-ci-analyze` operate independently on exact commits, and `cubrid-pr-merge` runs only when the user invokes it. `cubrid-common` supplies shared policy and preflight scripts, and `just sync` runs `tools/sync_skills.py` to stage, verify, promote, and recoverably prune skills under `~/.agents/skills` and `~/.claude/skills`.

## Quickstart

Install directly from GitHub with the [`skills`](https://github.com/vercel-labs/skills) CLI, or clone locally to manage both Claude Code and Codex via `just`:

```sh
npx skills add vimkim/my-cubrid-skills -y -g

git clone https://github.com/vimkim/my-cubrid-skills.git ~/gh/my-cubrid-skills
cd ~/gh/my-cubrid-skills && just sync   # or run `just --choose`
```

Preview additions, conflicts, and removals without changing installed files using `just sync-dry-run`.

## Skills catalog

All 18 skills live at top-level `<name>/SKILL.md` directories.

### 1. JIRA and issue authoring

| Skill | Purpose |
| --- | --- |
| [`cubrid-jira-issue-write`](cubrid-jira-issue-write/SKILL.md) | Write or revise structured Korean JIRA issue reports for triage |

### 2. Build, test, and optimization

| Skill | Purpose |
| --- | --- |
| [`cubrid-build`](cubrid-build/SKILL.md) | Prepare, configure, build, install, and run configured `ctest` suites via preset-aware `just` targets |
| [`cubrid-test-sql-run`](cubrid-test-sql-run/SKILL.md) | Run focused SQL cases or narrow SQL subtrees with native `cubrid-testkit` and verify artifact verdicts |
| [`cubrid-test-medium-run`](cubrid-test-medium-run/SKILL.md) | Run complete medium testcase directories serially with native `cubrid-testkit` and verify ordered artifact verdicts |
| [`cubrid-test-shell-run`](cubrid-test-shell-run/SKILL.md) | Run focused shell cases with contained native `cubrid-testkit` and verify artifact verdicts |
| [`create-testcases`](create-testcases/SKILL.md) | Create CUBRID test cases (unit, SQL, or shell) for new features or bug fixes |
| [`cubrid-performance`](cubrid-performance/SKILL.md) | Diagnose and optimize CUBRID workloads, engine code, and utilities on Linux with optional baseline comparisons |

### 3. Pull requests, review, CI, and merge

| Skill | Purpose |
| --- | --- |
| [`cubrid-pr-create`](cubrid-pr-create/SKILL.md) | Save Korean PR drafts in `my-cubrid-docs` for review, then create draft PRs or update existing descriptions after confirmation |
| [`cubrid-code-review`](cubrid-code-review/SKILL.md) | Review pinned PRs or diffs with budgeted specialists across C/C++, concurrency, storage I/O, recovery, and HA |
| [`cubrid-ci-trigger`](cubrid-ci-trigger/SKILL.md) | Trigger, rerun, or wait on GitHub Actions `gha-ci` for supported CUBRID PRs with duplicate-cancellation guards |
| [`cubrid-ci-analyze`](cubrid-ci-analyze/SKILL.md) | Collect exact-commit GitHub Actions evidence with `cubrid-ci`, add testcase-history context, and write failure-analysis reports |
| [`cubrid-pr-merge`](cubrid-pr-merge/SKILL.md) | User-invoked: check readiness, lint squash commit messages, merge TC and engine PRs (or request `@mhoh3963` force merge when `ready: true`), and run post-merge cleanup |
| [`cubrid-pr-merges`](cubrid-pr-merges/SKILL.md) | Coordinate batch PR merges and readiness checks |

### 4. Reference and operations

| Skill | Purpose |
| --- | --- |
| [`cubrid-manual-search`](cubrid-manual-search/SKILL.md) | Answer CUBRID questions from the local English/Korean RST manual with file-and-line citations |
| [`cubrid-disk-cleanup`](cubrid-disk-cleanup/SKILL.md) | Audit Linux CUBRID home disk usage, check live processes and worktrees, and clean approved artifacts by tier |
| [`daily-schedule`](daily-schedule/SKILL.md) | Maintain daily and weekly work plans using `my-cubrid-schedule`, the external `track-work` ledger, and live GitHub/CI state |
| [`my-cubrid-skills-create`](my-cubrid-skills-create/SKILL.md) | Scaffold and register new skills in `my-cubrid-skills` |

### 5. Internal shared foundation

| Skill | Purpose |
| --- | --- |
| [`cubrid-common`](cubrid-common/SKILL.md) | Shared workflow policy, user context, native testkit preflight and verdict logic, CI evidence identity, and helper scripts |

### CI and test skill layout

Snapshot analysis and workflow triggering stay separate; SQL, medium, and shell runners keep distinct selection and verdict contracts while sharing preflight logic in [`cubrid-common`](cubrid-common/SKILL.md).

| Responsibility | Skill |
| --- | --- |
| Read-only runtime snapshot and root-cause report | [`cubrid-ci-analyze`](cubrid-ci-analyze/SKILL.md) |
| Authorized one-shot CI trigger and duplicate prevention | [`cubrid-ci-trigger`](cubrid-ci-trigger/SKILL.md) |
| Focused local shell execution | [`cubrid-test-shell-run`](cubrid-test-shell-run/SKILL.md) |
| Focused local SQL execution | [`cubrid-test-sql-run`](cubrid-test-sql-run/SKILL.md) |
| Focused local medium execution | [`cubrid-test-medium-run`](cubrid-test-medium-run/SKILL.md) |
| Build, install, and configured `ctest` suite | [`cubrid-build`](cubrid-build/SKILL.md) |
| New behavioral testcases | [`create-testcases`](create-testcases/SKILL.md) |
| Shared preflight, CI identity, and common helpers | [`cubrid-common`](cubrid-common/SKILL.md) |

### Migrated CLI-bundled and general-purpose skills

Standalone CLI and specification skills install alongside their owning repositories:

| Skill | Owning repository | Local checkout / Install |
| --- | --- | --- |
| `cubrid-jira`, `cubrid-jira-kanban-sync` | [`vimkim/cubrid-jira`](https://github.com/vimkim/cubrid-jira) | `~/gh/cubrid-jira` (`just install`) |
| `cubrid-jira-dup` | [`vimkim/cubrid-jira-duplicate`](https://github.com/vimkim/cubrid-jira-duplicate) | `~/gh/cubrid-jira-duplicate` (`just install`) |
| `cubrid-xref` | [`vimkim/cubrid-xref`](https://github.com/vimkim/cubrid-xref) | `~/gh/cubrid-xref` (`just install`) |
| `cubrid-worktree` | [`vimkim/cubrid-worktree`](https://github.com/vimkim/cubrid-worktree) | `~/gh/cubrid-worktree` (`just install`) |
| `cubrid-qa-fetch` | [`vimkim/cubrid-qahome-fetcher`](https://github.com/vimkim/cubrid-qahome-fetcher) | `~/gh/cubrid-qahome-fetcher` (`just install`) |
| `cubrid-oos-context` | [`vimkim/cubrid-oos-context`](https://github.com/vimkim/cubrid-oos-context) | `~/gh/cubrid-oos-context` (`just install`) |
| `workflow-hygiene`, `cubrid-issue-intake`, `cubrid-review-intake` | [`vimkim/my-cubrid-workflow`](https://github.com/vimkim/my-cubrid-workflow) | `~/gh/my-cubrid-workflow` (`just sync`) |

See also `cubrid-ci` in [`vimkim/cubrid-ci`](https://github.com/vimkim/cubrid-ci) (`just install`).

General-purpose skills `gh-pr-comments-all`, `resolve-greptile-comments`, `markdown-write`, and `track-work` moved to [`vimkim/my-skills`](https://github.com/vimkim/my-skills) (`question-socratically` moved there too and is now disabled). `daily-schedule` and `my-cubrid-skills-create` remain here. See [docs/general-skills-migration.md](docs/general-skills-migration.md).

## Usage and configuration

Invoke installed skills as slash commands in Claude Code (they also trigger automatically from context):

```text
/cubrid-pr-create CBRD-26583
/cubrid-ci-analyze https://github.com/CUBRID/cubrid/pull/6864
/cubrid-manual-search What is the default value of max_clients?
/cubrid-performance Make this workload faster; no historical baseline is available
/create-testcases CBRD-26609
```

`cubrid-pr-create` saves the Korean PR body and resume metadata in `my-cubrid-docs` first. After you confirm the listed publication steps, it opens a draft PR or updates the existing description from that saved body.

### Managing and syncing installations

```sh
just sync                # verify current skills, then recoverably prune obsolete owned skills
just sync-dry-run        # preview additions, conflicts, and removals without mutation
just list                # list installed skills for claude-code and codex
just remove cubrid-build # remove a specific skill directly (no recovery backup)
```

`just sync` never pulls Git. It requires **Python 3.12+**, **Git**, **just**, **Node 22.20+**, and **npm/npx**. The Python standard-library engine invokes `skills@1.7.0` in an isolated staging home, verifies both agent stores, and promotes changes before pruning.

- **Ownership state**: Stored in `~/.local/state/skill-collections/state.json` and installer metadata. Edited, manual, or third-party skills are preserved; conflicts return exit `2` and suppress pruning. Installer, scan, and verification errors return `1`. Missing peer evidence skips pruning and returns `2`.
- **Cross-collection migrations**: [`collection-sync.json`](collection-sync.json) lists sibling checkouts (`../my-skills`) and approved transfers. Pass `just sync --config /absolute/path/config.json` when using worktrees or custom paths.
- **Recoverable pruning**: Removed unchanged owned skills are backed up under `$XDG_STATE_HOME/skill-collections/recovery/removed-*` (default `~/.local/state`). Restore without overwriting existing skills:

```sh
just sync-dry-run --restore /absolute/path/to/recovery/removed-XXXX
just sync --restore /absolute/path/to/recovery/removed-XXXX
```

Restore the source directory before the next normal sync as well.

### Prerequisites

| Tool | Required by | Install |
| --- | --- | --- |
| `cubrid-worktree` | `cubrid-disk-cleanup` | `just install` in `~/gh/cubrid-worktree` |
| `cubrid-jira` | `cubrid-jira-issue-write`, `cubrid-pr-merge` | `just install` in `~/gh/cubrid-jira` |
| `cubrid-jira-dup` | `cubrid-jira-issue-write` | `just install` in `~/gh/cubrid-jira-duplicate` |
| `gh` | `cubrid-ci-trigger`, `cubrid-ci-analyze`, `cubrid-pr-create` | [cli.github.com](https://cli.github.com/) |
| `cubrid-ci` | `cubrid-ci-analyze` | `just install` in `~/gh/cubrid-ci` |
| `testkit` | `cubrid-test-sql-run`, `cubrid-test-medium-run`, `cubrid-test-shell-run` | `go install` the intended `cubrid-testkit` revision |
| JDK 8 + CTP assets | `cubrid-test-sql-run`, `cubrid-test-medium-run` | Use the selected worktree environment |
| `work-tracker` | `daily-schedule` (uses external `track-work`) | `just install` in `~/gh/work-tracker` |

## Development and license

[`tools/sync_skills.py`](tools/sync_skills.py) is a standalone vendored copy of `vimkim/my-skills/scripts/sync_skills.py`; keep both copies aligned. Check byte equality, the wrapper script, and restoration in isolation from this checkout:

```sh
python3 ../my-skills/tests/check_vendored_sync.py .
```

The README diagram source lives at `assets/readme/source/how-it-works.json`. Regenerate `assets/readme/how-it-works-{light,dark}.svg` with Archify `finalize workflow` (`--repo-root . --quality showcase`) and `export-svg.mjs` after changing the source or core stages.

No top-level `LICENSE` file is currently present in this repository (third-party `pstack` license text is kept in [`cubrid-code-review/references/pstack-license.txt`](cubrid-code-review/references/pstack-license.txt)).
