# Issue classification

Read this reference when classifying an issue, resolving required JIRA fields, or routing OOS sub-tasks. Recommend classification from the problem; a tentative type does not block a useful draft.

## Separate the classification axes

- **Project:** Responsible repository or product (`CBRD`, `APIS`, `CUBRIDMAN`, `TOOLS`, `CUBRIDQA`). Artifact publication currently targets `CBRD-XXXXX`; a suggested category does not expand upload scope to other projects.
- **JIRA issue type:** Work tracking type below (legacy baseline; verify live project metadata before authorized field mutations).
- **Problem category:** Cross-cutting concern (e.g., correctness, regression, performance, reliability, test quality, build/CI) used for writing and routing; an issue may have more than one.
- **Component:** Affected module or subsystem supported by evidence; add others as analysis discovers them.

## Required and restricted JIRA fields (CBRD)

Verify current project metadata before any authorized field mutation. Writing or publishing a description alone does not authorize creating types, labels, or components, changing priority, assigning owners, or transitioning status.

- **`Affects Version/s` (`versions`):** Required for `Correct Error` in `CBRD` at issue creation and `Open -> Confirmed` triage (`APIS` and `TOOLS` are exempt). Use `guava` for `11.5`/`develop` defects (`11.5` auto-converts to `guava`), and never guess untested release versions. Optional for other types unless required by OOS routing below.
- **`Affects Later Versions` (`customfield_214134`, `CBRD` only):** Set (`--affects-later-versions`) ONLY for `CBRD` defects starting at `10.2`, `11.0`, `11.2`, `11.3`, or `11.4` (pre-`10.2` issues start at `10.2`) that affect all later maintained versions through `guava` (auto-adds `10.2, 11.0, 11.2, 11.3, 11.4, guava`, excluding `10.1`/`11.1`). Leave unchecked for `guava`-only defects and patch/backport regressions.
- **`QA Scenario` (`customfield_210565`, `CBRD` and `APIS` creation required, single-select):** Creation fails with HTTP 400 if omitted on either `CBRD` or `APIS` (`CUBRIDQA` and `RND` omit it; verify live createmeta for other projects). Recommend one value in the drafting handoff:
  - `Required`: the fix changes externally observable behavior (crash, wrong result, data loss, HA state change, SQL/CLI behavior), including **engine-suspected** flaky or seems-broken `CBRD` `Correct Error` issues.
  - `Not Required`: no externally observable behavior changes (diagnostic-only change, TC/CI housekeeping, or **borderline** flaky/seems-broken `CBRD` `Task` until ANALYSIS confirms an engine defect).
  - CLI flag: `--field 'QA Scenario={"value":"Required"}'` (triage or ANALYSIS may revise it).
  - Clear TC-side defects go to `CUBRIDQA` `Task` (which has no `QA Scenario` field) and receive `--label flaky-tc` when confirmed flaky.
- **`Planned Version(s)` (`customfield_210441`):** Reserved exclusively for triage (`cubrid todo` or `hornetmj`). Never set, mutate, propose mutating, or emit it. Also do not post `Planned Version` request comments on unassigned issues by default; when explicitly asked by the user, use the triage-only or self-assigned AI-marked template enforced by `cubrid-jira comment` (see `cubrid-vimkim.md`).

## Baseline JIRA types

| Type | Use when | Boundary |
|---|---|---|
| Correct Error | Observed behavior violates a known requirement or expected behavior. | Regression is a category here. Attribute the expectation when disputed. |
| Improve Function/Performance | Existing behavior works but falls short of a justified capability, usability, or performance need. | A performance regression violating an established requirement can be `Correct Error`. |
| Development Subject | A needed capability is absent. | Explain the blocked use case before proposing an architecture. |
| Refactoring | Structure, dependencies, or maintainability need improvement while intended external behavior is preserved. | Cite concrete maintenance cost or risk rather than general preference. |
| Internal Management | Administrative or housekeeping work, such as version management. | Developer-facing defects/tooling can belong to other types; internal users alone do not force this type. |
| Task | A bounded deliverable or investigation does not fit the other types well. | Prefer a more precise fit when available; use `Task` when accurate. |
| Sub-task | Part of an existing parent issue needs its own assignment and completion boundary. | State the parent relationship; this is decomposition, not the technical category. |

## Active OOS subtask routing (11.5 guava vs next release)

Apply this rule only to **new OOS-related `CBRD` issues** without another explicit parent (do not override `CUBRIDQA`, `APIS`, `TOOLS`, or an explicit parent such as `CBRD-26357`).

| Target timing | Parent issue | JIRA type & `Affects Version/s` | Criteria |
|---|---|---|---|
| Pre-release (`11.5` / `guava`) | `CBRD-26978` (`[OOS] [EPIC] TODO 1 - 안정화 및 결함 수정`) | `Sub-task`, `Affects Version/s: guava` | Correctness, data integrity, crash, hang, recovery/HA/backup/`checkdb` defects; **performance regressions** and **high-impact performance issues** required before `11.5`/`guava`; pre-release operational/migration requirements and release-blocking test/CI stabilization |
| Post-release / next release (`huckleberry`) | `CBRD-28508` (`[OOS] [EPIC] TODO 2 - 성능 최적화 및 기능 고도화`) | `Sub-task`, `Affects Version/s` omitted by default | Non-regression performance optimizations and tuning; feature enhancements and extensions; technical debt cleanup, refactoring, benchmarks, and research safe to defer |

- **Conservative default when ambiguous:** Recommend `CBRD-26978` with `Affects Version/s: guava`, explain the rationale, and note `CBRD-28508` as the alternative in the handoff (`cubrid-jira reparent` can move it later).
- **Preserve underlying category in handoff:** Always state the underlying problem nature (e.g. `Correct Error` defect, `성능 회귀`, or `Improve Function/Performance`) alongside `Sub-task`, parent key, and `Affects Version/s`.

## Suggested problem categories

Choose categories that clarify impact and routing (not a mandatory checklist or assertion of live JIRA labels):

- **Correctness / data integrity** · **Regression** · **Performance / resource efficiency** · **Reliability / recovery** (`Correct Error` or `Improve Function/Performance`)
- **Security / access control** · **Compatibility / migration** · **Operability / observability** · **Usability / accessibility** (`Correct Error`, `Improve Function/Performance`, or `Development Subject`)
- **Test quality / coverage** · **Build / CI / developer tooling** · **Documentation / specification consistency** (`Correct Error`, `Improve Function/Performance`, or `Task`)
- **Maintainability / technical debt** (`Refactoring` or `Task`)
- **Investigation / feasibility** (`Task` or `Sub-task` finishing with evidence and a decision)
- **Release / dependency lifecycle** (`Internal Management`, `Task`, or `Correct Error`)
