---
name: cubrid-build
description: Prepare, configure, build, install, and run configured ctest tests in a CUBRID worktree through its live preset-aware just interface. Use for new worktree setup, compilation after engine changes, ctest verification, or an explicitly requested build preset. Not for SQL, medium, shell, or isolation regression runs.
---

# CUBRID Build & Test

Use the shared justfile workflow for every CUBRID build. New agent-created worktrees (typically `~/gh/cb/CBRD-NNNNN` or `~/gh/cb/CBRD-NNNNN-<summary>`, prepared from any `pwd` with `cubrid-worktree`) are not ready until the stowed environment files, a valid CMake preset, configuration, and an initial build are present.

## 1. Locate the worktree

Run commands from the Git root returned by:

```bash
git rev-parse --show-toplevel
```

Confirm it is a CUBRID source tree by checking for `CMakeLists.txt` and `src/`.

## 2. Choose the preset

Use the preset requested by the user. Otherwise use:

- `vimkim_debug_gcc` for normal development, debugging, and fixes. It builds no unit tests, so `just ctest` finds none.
- `vimkim_debug_gcc_unit` for building or running the unit tests: `vimkim_debug_gcc` with `UNIT_TEST_OOS`, `UNIT_TEST_SPAGE`, and `UNIT_TEST_PAGE_BUFFER` enabled. It enables instrumentation.
- `vimkim_release_gcc` for an explicitly requested performance measurement or benchmark. It disables unit-test options and instrumentation.
- `vimkim_release_gcc_unit` for RelWithDebInfo with only `UNIT_TEST_OOS`, `UNIT_TEST_SPAGE`, and `UNIT_TEST_PAGE_BUFFER` enabled. It enables instrumentation. `UNIT_TESTS` and the other known test options stay off.
- Another preset only when the user or task explicitly requires it.

The preset must appear in `cmake --list-presets=configure`. Never invent a preset name.

Presets with plain names, such as `debug_gcc`, `release_gcc`, and `release_clang`, match what `build.sh` passes to CMake on `develop` and have no personal settings. Use them only to reproduce a `build.sh` build. `vimkim_release_clang` is the Clang benchmark preset; it also disables unit-test options.
After a preset definition changes, run `just configure` before building. Preset selection or `just build` alone does not apply the new cache values.
For a fresh cache or preset details, read `~/my-cubrid/docs/cmake-presets.md`.

## 3. Prepare a worktree

Before building, check that all preparation files exist at the worktree root:

- `justfile`
- `.envrc`
- `CMakeUserPresets.json`
- `.env`

If any are missing, or if this is a newly-created worktree, use the global preparation recipe from the worktree root:

```bash
just -f "$HOME/my-cubrid/cubrid-justfiles/justfile" -d . prepare-build
```

This stows the live personal just modules, prepares the environment, and selects `vimkim_debug_gcc`. If another preset was explicitly requested, select it after preparation:

```bash
just preset vimkim_release_gcc
```

Replace `vimkim_release_gcc` with the requested preset. Then finish the initial configuration and build:

```bash
direnv exec . just configure-build
```

Inspect `just --list` and `just --show <recipe>` after preparation. The worktree's live just interface is authoritative; do not copy recipe implementations into this skill.

## 4. Verify the loaded environment

For an already-prepared worktree, inspect `.env` before building:

```bash
sed -n 's/^[[:space:]]*PRESET_MODE[[:space:]]*=[[:space:]]*//p' .env
direnv exec . sh -c 'printf "PRESET_MODE=%s\nCUBRID_BUILD_DIR=%s\nCUBRID=%s\n" "$PRESET_MODE" "$CUBRID_BUILD_DIR" "$CUBRID"'
```

These two reads are the preset check. `just preset <mode>` writes `.env`, so run it only to change the preset. It exits 75 while a build or runtime lock of this worktree is held; wait for that command to finish, then retry.

If the preset is missing, invalid, or differs from the required mode, select the required preset with `just preset <mode>`, then run `direnv exec . just configure-build`. Use `direnv exec .` when the current non-interactive shell has not reloaded `.env`.

## 5. Build after every code change

Always compile and install after modifying CUBRID code:

```bash
direnv exec . just build-and-install
```

This is the required verification step even for a small edit. The build is normally fast because the preset uses ccache. Do not invoke `cmake --build` directly.

If CMake files changed or a selected preset has not yet been configured, run one command, not `configure && build-and-install`. One run reads the preset once and keeps it to the end:

```bash
direnv exec . just configure-build-and-install
```

## 6. Run tests appropriate to the change

Run the configured ctest tests (this recipe does not run CTP SQL/medium regression suites). Only a `_unit` preset configures any; under `vimkim_debug_gcc`, ctest reports `Total Tests: 0`:

```bash
direnv exec . just test
```

Build and then test:

```bash
direnv exec . just build-test
```

Run ctest only:

```bash
direnv exec . just ctest
```

For CTP replay, initialize JDBC and configure/build before running the selected test:

```bash
git submodule update --init cubrid-jdbc
direnv exec . just configure-build
```

Shared worktree preparation initializes CCI and does not replace JDBC initialization. Use `cubrid-test-shell-run`, `cubrid-test-sql-run`, and `cubrid-test-medium-run` for focused regression execution. This collection has no isolation runner. These personal just recipes are local tooling; use standard build/test terminology in organization-facing documentation.

## 7. Handle failures

Read the first relevant configure, compiler, linker, or test error before changing code. Do not hide errors, bypass the justfile, or switch away from the requested preset merely to obtain a passing build.

Keep the full output of every command that changes state (`just preset`, configure, build, install) visible, also for background runs: never redirect it to `/dev/null` or filter it with `grep`, `tail`, or `head`.
