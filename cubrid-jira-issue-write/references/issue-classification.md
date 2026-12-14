# Issue classification

Read this reference when classifying an issue or suggesting broader categories or issue types. Recommend classification from the problem; a tentative type does not have to block a useful draft.

## Separate the classification axes

- **Project:** The repository or product responsible for the issue. The legacy guideline lists CBRD, APIS, CUBRIDMAN, TOOLS, and CUBRIDQA. This writer's artifact and publication workflow currently targets `CBRD-XXXXX`; a suggested category does not expand it to other projects.
- **JIRA issue type:** The kind of work tracked by the project. The legacy types below are a baseline, not proof of current field availability.
- **Problem category:** A concern such as reliability, compatibility, or test coverage. An issue may have more than one. These are writing and routing suggestions; use an existing label only when appropriate.
- **Component:** The affected module or subsystem. Select modules supported by evidence; add others as analysis discovers them. A concern such as reliability is not automatically a module name.

Suggest the type, relevant categories, and known components in the drafting handoff. For `Correct Error` issues in `CBRD`, also specify `Affects Version/s` (`APIS` and `TOOLS` are exempt; mandatory at creation and `Open -> Confirmed` triage; use `guava` for `11.5` development defects, and do not guess untested release versions). For `CBRD` defects affecting a maintained major version (`10.2`, `11.0`, `11.2`, `11.3`, `11.4`; pre-`10.2` starts at `10.2`) and all later maintained versions through `guava`, recommend checking `Affects Later Versions` (`customfield_214134`, which auto-adds `10.2, 11.0, 11.2, 11.3, 11.4, guava`, excluding `10.1`/`11.1`); leave it unchecked for `guava`-only or patch/backport regressions. Developers set only `Affects Version/s` (`versions`) and `Affects Later Versions`, and never touch `Planned Version(s)` (`customfield_210441`), which is reserved exclusively for triage (`cubrid todo` / `hornetmj`). Every new `CBRD` issue also needs `QA Scenario` (`customfield_210565`, single-select); creation fails with HTTP 400 without it. Recommend one value in the drafting handoff: `Required` when the fix changes behavior a QA scenario can observe, such as a crash, wrong result, data loss, or HA state change; `Not Required` when no externally observable behavior changes, such as a diagnostic-only field, TC/CI housekeeping, or a flaky or seems-broken TC sub-task. Pass it as `--field 'QA Scenario={"value":"Required"}'`; triage may revise it. Keep them out of live field mutations unless that action is authorized. Verify current project metadata before any authorized field change. Writing or publishing a description does not authorize creating types, labels, or components, changing priority, assigning owners, or transitioning status.

## Baseline JIRA types

| Type | Use when | Boundary |
|---|---|---|
| Correct Error | Observed behavior violates a known requirement or expected behavior. | A regression is a useful category here. Attribute the expectation when its status is disputed. |
| Improve Function/Performance | Existing behavior works but falls short of a justified capability, usability, or performance need. | A performance regression can instead be Correct Error when it violates an established requirement; classify from evidence. |
| Development Subject | A needed capability is absent. | Explain the blocked use case before proposing an architecture. |
| Refactoring | Structure, dependencies, or maintainability need improvement while intended external behavior is preserved. | Explain concrete maintenance cost or risk, rather than asserting that cleanup is beneficial. |
| Internal Management | Internal administrative or housekeeping work, such as version management. | Developer-facing improvements can still belong to another type; internal users alone do not determine the type. |
| Task | A bounded deliverable or investigation does not fit the other types well. | The old guideline discourages it as a fallback. Prefer a more precise fit when available; use Task when it accurately represents the work. |
| Sub-task | Part of an existing parent issue needs its own assignment and completion boundary. | State the parent relationship; this is decomposition, not the problem's technical category. |

## Active OOS subtask routing (11.5 guava vs next release)

Apply this routing rule only to **new OOS-related `CBRD` issues** when the user has not specified another parent issue (do not override `CUBRIDQA`, `APIS`, `TOOLS`, or an explicit parent such as `CBRD-26357`).

Create the issue with JIRA type `Sub-task` and select the parent Epic and `Affects Version/s` by release timing (developers specify only `Affects Version/s` and never set or mutate `Planned Version(s)` / `customfield_210441`, which is reserved for triage `cubrid todo` / `hornetmj`):

| Target timing | Parent issue | JIRA type & `Affects Version/s` | Criteria |
|---|---|---|---|
| Pre-release (`11.5` / `guava`) | `CBRD-26978` (`[OOS] [EPIC] TODO 1 - 안정화 및 결함 수정`) | `Sub-task`, `Affects Version/s: guava` | Correctness, data integrity, crash, hang, recovery/HA/backup/`checkdb` defects; **performance regressions** (reported or observed) and **high-impact performance issues** that must be addressed before `11.5`/`guava`; pre-release operational/migration requirements and release-blocking test/CI stabilization |
| Post-release / next release (`huckleberry`) | `CBRD-28508` (`[OOS] [EPIC] TODO 2 - 성능 최적화 및 기능 고도화`) | `Sub-task`, `Affects Version/s` omitted by default | Non-regression performance optimizations and tuning; feature enhancements and extensions; technical debt cleanup, refactoring, benchmarks, and research safe to defer |

- **Conservative default when ambiguous:** Recommend `CBRD-26978` with `Affects Version/s: guava`, explain the rationale, and note `CBRD-28508` as the alternative in the drafting handoff (a sub-task can later be moved with `cubrid-jira reparent`).
- **Preserve underlying category in handoff:** Because `Sub-task` replaces the baseline JIRA type field, always state the underlying problem nature/category (for example, `Correct Error` defect, `성능 회귀`, or `Improve Function/Performance`) alongside `Sub-task`, the recommended parent key, and `Affects Version/s` in the drafting handoff.

## Suggested problem categories

Choose categories that help explain impact and route work. This is a menu, not a checklist for every issue, and none of these names asserts that a matching JIRA value exists.

| Category | Typical problem and triage evidence | Likely baseline type |
|---|---|---|
| Correctness / data integrity | Wrong results, corruption, or broken invariants; expected versus actual evidence. | Correct Error |
| Regression | A supported scenario worsened after a change; compared builds and reproduction conditions. | Correct Error; Improve Function/Performance when the expectation remains unagreed |
| Performance / resource efficiency | Latency, throughput, CPU, memory, disk, or network cost; workload and baseline measurements or attributed reports. | Improve Function/Performance; Correct Error for an established violation |
| Reliability / recovery | Crashes, hangs, failed recovery, or availability gaps; failure conditions and operational consequences. | Correct Error or Improve Function/Performance |
| Security / access control | A violated trust boundary or missing protection; supported exposure and consequences. | Correct Error, Improve Function/Performance, or Development Subject |
| Compatibility / migration | Upgrade, driver, platform, data-format, or interoperability friction; affected combinations and migration cost. | Correct Error, Improve Function/Performance, or Development Subject |
| Operability / observability | Difficult diagnosis, missing metrics, unclear errors, or manual recovery burden; the affected operator workflow. | Improve Function/Performance or Development Subject |
| Usability / accessibility | Error-prone commands, confusing interfaces, or access barriers; the task users cannot complete reliably. | Improve Function/Performance or Correct Error |
| Test quality / coverage | Flaky tests, missing regressions, weak verdicts, or costly setup; what escapes detection or wastes QA time. | Correct Error, Improve Function/Performance, or Task |
| Build / CI / developer tooling | Non-reproducible builds, unreliable automation, stale agent guidance, or tooling friction; blocked or repeated development work. | Correct Error, Improve Function/Performance, or Task |
| Documentation / specification consistency | Missing or conflicting instructions and behavior; resulting usage or validation errors. | Correct Error, Improve Function/Performance, or Task |
| Maintainability / technical debt | Coupling, duplication, or unclear ownership creates demonstrated change cost or risk. | Refactoring or Task |
| Investigation / feasibility | A consequential uncertainty prevents a decision; define the question, evidence to collect, and decision output. | Task; Sub-task under an existing problem |
| Release / dependency lifecycle | Release preparation, dependency updates, support transitions, or compliance deliverables; concrete obligations and dependencies. | Internal Management or Task; Correct Error for a specific defect |

For a cross-cutting capability, propose a feature label or component only if it improves routing; describe the need rather than assuming the value has been created.

## Possible new JIRA types

These are optional taxonomy proposals for a maintainer discussion. Use the baseline mapping until a type is verified as supported. Prefer categories or labels when they give sufficient visibility; extra types are useful when they need different ownership, evidence, or completion rules.

| Proposed type | Benefit and distinct completion result | Cost or ambiguity | Existing fallback |
|---|---|---|---|
| Investigation / Spike | Makes analysis-only work visible; completes with evidence, options, and a decision or next question. | Needs a bounded question and effort boundary; can otherwise become indefinite research. | Task or Sub-task |
| Test Improvement | Gives QA work explicit ownership and completion through reliable coverage or verdicts. | Overlaps defect fixes and CI work; avoid splitting a fix from its necessary regression test without a reason. | Correct Error, Improve Function/Performance, or Task |
| Documentation / Specification | Makes contract clarification and documentation deliverables visible. | Can split one behavior change across redundant issues; a category often suffices. | Correct Error, Improve Function/Performance, or Task |
| Compatibility / Migration | Tracks coordinated upgrade or interoperability outcomes and affected consumers. | Crosses bug, enhancement, and release work; useful mainly when coordination has a distinct owner. | Improve Function/Performance, Development Subject, or Task |
| Reliability / Operability | Highlights operational outcomes such as recovery, diagnosis, and availability. | Can overlap Correct Error and performance; clear service or operator outcomes are needed. | Correct Error or Improve Function/Performance |

Security, regression, and performance usually work well as categories because each can apply across multiple work types. Promote a concern to a new type only when a distinct workflow justifies the extra classification cost.
