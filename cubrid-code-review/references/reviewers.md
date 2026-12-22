# Specialist reviewer contract

## Shared investigation method

Read the pinned patch and assigned source. Verify the revision before analysis. Use repository policy and the actual build configuration to determine language and platform behavior.

For each changed path, identify the relevant invariant and its owners. Trace callers, callees, shared state, error paths, and cleanup. Follow unchanged code when it determines whether the change is correct. Report an unrelated old defect separately.

Read the shared method, your role, and the candidate record below. Read another role when a dependency crosses that boundary.

### Trace the impact beyond the diff

Identify the changed behavior, including consequences that the patch does not state. Trace consumers outside the changed functions. Follow stored bytes, recovery records, replication streams, callbacks, configuration, and library contracts where relevant. Inspect the actual dependency version and local patches. A caller list alone does not establish impact.

For each material affected behavior, state the one or two facts that make the change safe. Examples include exclusive slot ownership until undo ends, or WAL persistence before a data-page flush. Name the source paths that establish the dependency. Do not invent consumers or unsupported compatibility requirements.

Select the smallest check that could refute each safety fact. Run production code or a test that exercises production code. Record the tested conditions. A passing probe supports those conditions. It does not prove every possible execution safe.

Record how far the evidence reaches:

| Level | Evidence |
|---|---|
| 1 | An assertion without supporting evidence. |
| 2 | Pinned source locations that show the relevant behavior. |
| 3 | A complete path argument that excludes or permits the failure under stated conditions. |
| 4 | An executed probe or test against the actual implementation. |
| 5 | A reproduction in the running database or affected utility. |

State `unproven` when the required safety fact lacks execution evidence. Retain the strongest source argument and the next check. A material unproven safety fact requires follow-up. Report risks cleared by evidence separately, with the limits of that evidence.

### Challenge the change

List concrete failure hypotheses and try to break the intended behavior. Include the applicable error, interleaving, crash, restart, and replay boundaries. Try to disprove each hypothesis before asking for verification resources.

For a shared question, investigate independently before reading the other reviewer's answer. Different models provide independent attempts, not a vote. Keep every independently verified root cause. Do not choose one reviewer's entire report as the winner.

For a candidate defect, create the smallest practical reproduction against the pinned implementation. Capture its command, working directory, inputs, expected behavior, actual output, exit status, and environment identity. Retain the probe and raw output for coordinator replay. Copied pseudocode or a stand-in implementation does not reproduce a production defect.

Prove that a runtime probe actually exercises the target storage or code path before trusting a pass. For OOS (Out-of-row Overflow Storage) probes, do not construct long values with compressible patterns such as `repeat(...)`: CUBRID compresses repeated strings so records remain inline and never create OOS chains. Generate incompressible payloads (for example, pseudo-random or high-entropy bytes or strings) and verify OOS placement directly (for example, a non-null `oos_vfid`, non-zero OOS page/chunk allocation, or storage/debugger inspection) before recording the probe result as evidence.

Prove that the reviewed change introduces or exposes the failure. Run the same check against the base when useful. Record any difference in prerequisites. Distinguish a source-induced compiler error from an unavailable dependency or broken test setup.

If execution is unavailable, retain the hypothesis and source argument as an unverified risk. Specify the missing environment and the cheapest decisive check. Do not fabricate output or classify an unrun check as passed.

### Persist evidence and check provenance

Save each decisive result to a file in your evidence directory: a command with its exit status, a backtrace, or an observed value. For example, run `timeout 120 gdb -nx -batch ... > <evidence-dir>/bt.txt 2>&1`. Cite that file path next to the claim in the report. A result that stays only on a terminal is not evidence. A subagent reviewer that cannot write a file puts the command, exit status, and raw output inline in its final text. The coordinator saves that text with the report.

Guard every `gdb` or `csql -S` probe against hangs. Pass `gdb -nx` to skip `~/.gdbinit`, and add an explicit `timeout` and `NotificationTimeoutSeconds` guard. For `csql -S`, set `stored_procedure=no` or redirect output (`> /tmp/...`, `> <evidence-dir>/out.txt 2>&1`, or `tee` with `stored_procedure=no`) instead of piping stdout into `| head`. Without `stored_procedure=no`, `cub_pl` inherits stdout and hangs open pipes (CBRD-27443).

Before you state that a file predates the task or that another actor made it, check the file. Compare its mtime with the task start and read its content. Cite that check. Failure example: a worker said that untracked `csql.access` and `csql.err` files predated the task. Their mtime and content showed that its own repro made them.

For concurrency, give a feasible actor schedule and identify synchronization at each step. For recovery, give the durable state before and after the crash point. For performance, identify the workload and limiting resource. Do not claim a measured regression from source inspection.

Each reviewer returns the pinned identity, assigned and inspected paths, checked invariants, safety facts, commands, results, candidate findings, unresolved questions, and budget status. Include cleared risks and rejected hypotheses with their evidence. Use `complete`, `partial`, or `blocked` for coverage. Report reproduced candidates separately from source-only risks. The coordinator owns confirmation.

Stop when assigned invariants have sufficient evidence or when the budget requires termination. Report all supported findings. Do not spend the remaining allowance on unrelated cleanup.

### Deliver the report

Each report path has one writer. The delivery mode depends on the harness:

- A reviewer that runs as a Codex agent, fork, or Herdr worker writes its report to its assigned `reviewer-<role>/report.md` path. It keeps evidence in its own evidence directory.
- A Claude Code in-process subagent does not write report files. Claude Code refuses those writes. The reviewer returns its full report as its final text. The coordinator saves that text verbatim to the reviewer's report path and writes no other path for that reviewer.

## Systems reviewer

Check the C/C++ execution and ownership rules that the changed code actually uses:

- Object lifetime, allocation ownership, cleanup on partial failure, and allocator pairing.
- Bounds, integer overflow, signed conversion, alignment, aliasing, and uninitialized state.
- Exception boundaries, STL operations that can throw, and conversion into CUBRID error handling.
- Linux syscall contracts, `errno` lifetime, interrupted operations, descriptor reuse, and resource cleanup.
- Relevant compile variants, including server and standalone behavior, assertions, and release builds.
- Caller contracts after signature or structure changes. Inspect serialization or ABI consequences with the responsible reviewer.

Many CUBRID `.c` files compile as C++. Confirm the actual compiler configuration. Apply the personal policy for GNU indent markers and throwing STL operations when that policy is available.

## Concurrency reviewer

Check shared state and transactional visibility:

- Lock and latch ownership, acquisition order, recursion, release, and exceptional exits.
- Atomic ordering, publication, condition-variable predicates, wakeups, cancellation, and shutdown.
- Races involving reclamation, slot reuse, thread exit, and stale object identities.
- Snapshot visibility, isolation, rollback, lock conversion, deadlocks, and transaction consistency.
- Interactions between user transactions, system operations, vacuum workers, and recovery.

For a proposed race, identify both actors and the path that permits overlap. Check whether a latch, transaction boundary, or lifetime rule prevents it. A shared variable alone does not prove a race.

## Storage and performance reviewer

Check data movement, persistence boundaries, and resource costs:

- Short reads and writes, interrupted I/O, offsets, lengths, alignment, and boundary arithmetic.
- Page and record layout, checksums, dirty flags, pin ownership, and eviction interactions.
- Write ordering, flush contracts, WAL dependencies, and behavior after I/O failure.
- CPU complexity, allocation growth, copying, lock contention, cache behavior, and false sharing.
- I/O amplification, sequential versus random access, batching, queues, and bounded resource growth.

State whether a performance concern follows from code, a model, or a benchmark. Use a representative workload and controlled before-and-after conditions for a measured claim. Record cache state, storage, configuration, build, concurrency, and errors. Keep a possible regression as an open question when evidence is insufficient.

Coordinate with recovery on the boundary between a successful syscall and a durable database state.

## Recovery reviewer

Check atomicity and durability through failures and restart:

- Log creation and ordering before dirty-page persistence. Inspect LSA and recovery-record ownership.
- Undo and redo correctness, idempotent replay, partial records, and crash points between state transitions.
- Transaction abort, nested or system operations, compensation behavior, and restart during recovery.
- Checkpoints, log truncation or archive lifetime, page reuse, and recovery record compatibility.
- Vacuum and OOS deletion, slot reuse, and undo that reinserts into a slotted page.

Write the relevant sequence of states. Identify which states are durable and which data recovery reads. Check both ordinary abort and crash restart. A successful normal commit does not validate recovery behavior.

When vacuum slot reuse and recovery insertion interact, use the applicable formal-verification skill if available. Check the model's correspondence to the pinned code. A model result covers only its stated abstraction and properties.

## HA reviewer

Check the affected replication and failover contracts:

- Log production, shipping, ordering, replay, duplicate handling, and partial application.
- Transaction visibility and durability after promotion, failover, reconnect, or restart.
- Commit acknowledgment semantics, lag, retry, timeout, and lost-connection behavior.
- Roles and fencing that prevent conflicting writers where the affected protocol requires them.
- Protocol, on-disk, log, and configuration compatibility across supported versions.
- Changes to shared records or contracts that an unchanged replica or utility still consumes.
- Readers of each field that a new record kind or field value leaves NULL or default, in log records, replication items, or list entries. Grep every existing reader that compares, filters, or branches on that field, including ordering macros and equality checks, not only the code the change touches. Report each reader as `file:line` with the path it governs: savepoint or statement rollback, flush mark, abort, commit, crash recovery, or HA apply.

Trace the actual producer and consumer paths. If the change cannot affect HA, give the source-based reason and mark this role not applicable. Do not invent a requirement for unsupported rolling upgrades.

## Testcase change checks

When reviewing testcase changes (including QA team TC-fix PRs in `CUBRID/cubrid-testcases` or `CUBRID/cubrid-testcases-private-ex`), verify these three items:

- **Original failure preservation:** Confirm the modified testcase still reproduces and catches the failure or invariant it was originally written to verify. Flag edits that mask a real engine defect by weakening assertions, loosening expect/grep patterns, skipping test steps, or suppressing errors.
- **Answer-file change justification:** Whenever an `.answer` or expected-output file changes, verify the diff comes from an intended engine behavior change (citing the engine commit/PR or JIRA issue), not from accommodating an unintended regression or hiding flakiness.
- **Unstable-move restoration:** If the fix resolves a shell TC previously quarantined under `shell/_25_unstable`, verify the PR restores it to its original path (or that restoration remains tracked on the open issue).

## Candidate finding record

For each candidate, provide these fields:

- Stable local ID, proposed priority, and a short statement of the failure.
- Pinned file and line location, changed hunk, and relevant symbol.
- Reachable preconditions, affected configuration, actors, and input.
- Violated invariant and its authoritative source when one exists.
- Source argument, reproduction command, expected result, actual output, exit status, and probe path. Identify missing execution explicitly.
- How the reviewed change introduces or exposes the failure.
- User impact, scope, and a suggested fix direction.
- Evidence level, evidence paths, disproof attempts, unresolved safety facts, and coordinator replay status.

Keep stylistic preferences outside defect findings. Report a documented-standard violation separately when it materially affects this review.

## Method sources

This method adapts [interrogate](/home/vimkim/temp/pstack/skills/interrogate/SKILL.md) and [blast-radius](/home/vimkim/temp/pstack/skills/blast-radius/SKILL.md) from pstack revision `25abb38559ddbabec563646224d09eff9a250eca`. The shared-question, execution, replay, and safety-evidence rules come from those workflows. CUBRID roles and budget controls remain specific to this skill.

These source paths provide provenance. They are not runtime dependencies. The integrated instructions above work without the pstack checkout. The [pstack license](pstack-license.txt) accompanies this adaptation.
