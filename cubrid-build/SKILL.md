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

- `debug_gcc` for normal development, debugging, and fixes. It matches `build.sh -m debug` and builds no unit tests, so `just ctest` finds none.
- `debug_gcc_unit` for building or running the unit tests: `debug_gcc` with `UNIT_TEST_OOS`, `UNIT_TEST_SPAGE`, and `UNIT_TEST_PAGE_BUFFER` enabled. It enables instrumentation.
- `release_gcc` for an explicitly requested performance measurement or benchmark. It disables unit-test options and instrumentation.
- `release_gcc_unit` for RelWithDebInfo with the same unit tests as `debug_gcc_unit`. It enables instrumentation.
- Another preset only when the user or task explicitly requires it.

The preset must appear in `cmake --list-presets=configure`. Never invent a preset name.

All presets compile through ccache with an absolute compiler path. A `_noccache` preset, such as `debug_gcc_noccache`, compiles without ccache for compile-time measurements. The Clang presets name the compiler version: `debug_clang23` and `release_clang23` use Homebrew Clang 23, `debug_clang19` and `release_clang19` use system Clang 19.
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

This stows the live personal just modules, prepares the environment, and selects `debug_gcc`. If another preset was explicitly requested, select it after preparation:

```bash
just preset release_gcc
```

Replace `release_gcc` with the requested preset. Then finish the initial configuration and build:

```bash
direnv exec . just configure-build
```

Inspect `just --list` and `just --show <recipe>` after preparation. The worktree's live just interface is authoritative; do not copy recipe implementations into this skill.

## 4. Verify the loaded environment

For an already-prepared worktree, inspect `.env` before building:

```bash
sed -n 's/^[[:space:]]*PRESET_MODE[[:space:]]*=[[:space:]]*//p' .env
direnv exec . sh -c 'printf "PRESET_MODE=%s\nCUBRID_BUILD_DIR=%s\nCUBRID=%s\nJAVA_HOME=%s\n" "$PRESET_MODE" "$CUBRID_BUILD_DIR" "$CUBRID" "${JAVA_HOME:-}"'
```

These two reads are the preset and JDK check. `just preset <mode>` writes `.env`, so run it only to change the preset. It exits 75 while a build or runtime lock of this worktree is held; wait for that command to finish, then retry.

`pl_engine`'s Gradle 8.1.1 wrapper (`pl_build.util` / `gradlew`) fails when `JAVA_HOME` is unset or points to an unsupported newer JDK (such as Homebrew OpenJDK 27 on `PATH`, failing with `What went wrong: 27.0.1.1`). Confirm `JAVA_HOME` points to a supported JDK (Java 8 such as `/usr/lib/jvm/java-1.8.0-openjdk`, or Java 17 such as `/usr/lib/jvm/java-17-openjdk`; Java 8 is also required to run the PL server and focused testkit). When `JAVA_HOME` is unset or unsupported, pass a supported `JAVA_HOME` (e.g., `JAVA_HOME=/usr/lib/jvm/java-17-openjdk` or `/usr/lib/jvm/java-1.8.0-openjdk`) to the configure/build command rather than falling through to a newer `PATH` `java`.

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

Run the configured ctest tests (this recipe does not run CTP SQL/medium regression suites). Only a `_unit` preset configures any; under `debug_gcc`, ctest reports `Total Tests: 0`:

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

DB-backed ctest fixtures (for example OOS unit tests in `unit_tests/oos/CMakeLists.txt`) capture `$ENV{CUBRID_DATABASES}` at CMake configure time inside `CTestTestfile.cmake` (`cmake -E env CUBRID_DATABASES=...`). If configure ran before `cub-workenv init` (while runtime was `build-only` and `CUBRID_DATABASES` was empty), `oos_setup_db` fails with `CUBRID_DATABASES must be set` even when exported at runtime, and running the test binary directly skips the fixture and asserts in `ServerEnv::StartServer`. After `cub-workenv init` initializes the worktree runtime (`CUBRID_RUNTIME_READY=1` and non-empty `CUBRID_DATABASES` under `direnv exec .`), reconfigure before running DB-backed ctests:

```bash
direnv exec . just configure
```

`just ctest` (`core::ctest`) runs all configured ctests and accepts no test filter. To run a single ctest with its fixture, run:

```bash
direnv exec . sh -c 'ctest --test-dir "$CUBRID_BUILD_DIR" -R "^<test_name>$" --output-on-failure'
```

Run worktree `db::*` recipes through `direnv exec .` (outside a loaded env, `PRESET_MODE` is unset), and stop CUBRID services with `cubrid service stop` (not `cubrid master stop`).

For CTP replay, initialize JDBC and configure/build before running the selected test:

```bash
git submodule update --init cubrid-jdbc
direnv exec . just configure-build
```

Shared worktree preparation initializes CCI and does not replace JDBC initialization. Use `cubrid-test-shell-run`, `cubrid-test-sql-run`, and `cubrid-test-medium-run` for focused regression execution. This collection has no isolation runner. These personal just recipes are local tooling; use standard build/test terminology in organization-facing documentation.

## 7. Handle failures

Read the first relevant configure, compiler, linker, or test error before changing code. Do not hide errors, bypass the justfile, or switch away from the requested preset merely to obtain a passing build. If `pl_engine/CMakeFiles/pl_build.util` fails inside `gradlew` with a bare JDK version error (for example `27.0.1.1`), set a supported `JAVA_HOME` (`/usr/lib/jvm/java-17-openjdk` or `/usr/lib/jvm/java-1.8.0-openjdk`) and rerun `direnv exec . just build-and-install`.

Keep the full output of every command that changes state (`just preset`, configure, build, install) visible, also for background runs: never redirect it to `/dev/null` or filter it with `grep`, `tail`, or `head`.
