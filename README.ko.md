<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="my-cubrid-skills: CUBRID 엔진 개발용 Claude Code 및 Codex 스킬 18종 모음">
  </picture>
</p>

<p align="center"><a href="./README.md">English</a> · <strong>한국어</strong></p>

`my-cubrid-skills`는 CUBRID 데이터베이스 엔진 개발을 위한 Claude Code 및 Codex 스킬 18종 모음입니다. JIRA 트리아지 리포트, 프리셋 빌드, 네이티브 `cubrid-testkit` 검증, 2단계 초안 PR, CI 원인 분석, 사용자 호출 머지 흐름을 다루며, `skills@1.7.0` 격리 스테이징과 소유권 추적으로 로컬 설치를 지키는 `tools/sync_skills.py`를 포함합니다.

## 동작 방식

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="JIRA 트리아지부터 빌드 및 testkit, 2단계 초안 PR, 리뷰 및 CI, 수동 머지까지 이어지고 cubrid-common과 just sync가 뒷받침하는 my-cubrid-skills 흐름도">
  </picture>
</p>

스킬은 읽기 전용 진단과 외부 쓰기 작업을 분리합니다. `cubrid-jira-issue-write`, `cubrid-build`, 세 종류의 네이티브 `cubrid-test-*-run` 실행기는 검증 가능한 산출물 판정을 모으고, `cubrid-pr-create`는 GitHub에 PR을 열거나 고치기 전에 한국어 초안을 `my-cubrid-docs`에 저장합니다. `cubrid-code-review`, `cubrid-ci-trigger`, `cubrid-ci-analyze`는 정확한 커밋 기준으로 독립 실행되며, `cubrid-pr-merge`는 사용자가 직접 호출할 때만 동작합니다. `cubrid-common`이 공통 정책과 사전 점검 스크립트를 맡고, `just sync`는 `tools/sync_skills.py`로 `~/.agents/skills`와 `~/.claude/skills`에 스테이징, 검증, 승격, 복구 가능한 정리를 수행합니다.

## 빠른 시작

[`skills`](https://github.com/vercel-labs/skills) CLI로 GitHub에서 바로 설치하거나, 저장소를 클론해 `just`로 Claude Code와 Codex 설치를 함께 관리합니다.

```sh
npx skills add vimkim/my-cubrid-skills -y -g

git clone https://github.com/vimkim/my-cubrid-skills.git ~/gh/my-cubrid-skills
cd ~/gh/my-cubrid-skills && just sync   # or run `just --choose`
```

설치 파일을 바꾸지 않고 추가, 충돌, 삭제 대상을 미리 보려면 `just sync-dry-run`을 실행합니다.

## 스킬 목록

18개 스킬은 모두 최상위 `<name>/SKILL.md` 디렉터리에 있습니다.

### 1. JIRA 및 이슈 작성

| 스킬 | 역할 |
| --- | --- |
| [`cubrid-jira-issue-write`](cubrid-jira-issue-write/SKILL.md) | 트리아지용 한국어 JIRA 이슈 리포트 작성 및 수정 |

### 2. 빌드, 테스트, 최적화

| 스킬 | 역할 |
| --- | --- |
| [`cubrid-build`](cubrid-build/SKILL.md) | 프리셋 기반 `just` 타깃으로 빌드, 설치, `ctest` 스위트 실행 |
| [`cubrid-test-sql-run`](cubrid-test-sql-run/SKILL.md) | 네이티브 `cubrid-testkit`으로 특정 SQL 케이스 또는 좁은 하위 트리 실행 및 산출물 판정 확인 |
| [`cubrid-test-medium-run`](cubrid-test-medium-run/SKILL.md) | 네이티브 `cubrid-testkit`으로 medium 테스트 디렉터리 직렬 실행 및 순서 기반 산출물 판정 확인 |
| [`cubrid-test-shell-run`](cubrid-test-shell-run/SKILL.md) | 격리된 네이티브 `cubrid-testkit`으로 특정 shell 케이스 실행 및 산출물 판정 확인 |
| [`create-testcases`](create-testcases/SKILL.md) | 신규 기능 및 버그 수정용 CUBRID 테스트 케이스(unit, SQL, shell) 작성 |
| [`cubrid-performance`](cubrid-performance/SKILL.md) | Linux 환경에서 CUBRID 워크로드, 엔진 코드, 유틸리티 성능 진단 및 최적화 |

### 3. PR, 리뷰, CI, 머지

| 스킬 | 역할 |
| --- | --- |
| [`cubrid-pr-create`](cubrid-pr-create/SKILL.md) | `my-cubrid-docs`에 한국어 PR 초안을 저장하고 확인 후 초안 PR 생성 또는 본문 갱신 |
| [`cubrid-code-review`](cubrid-code-review/SKILL.md) | 고정된 PR/diff를 C/C++, 동시성, 스토리지 I/O, 복구, HA 전문 에이전트로 예산 내 검토 |
| [`cubrid-ci-trigger`](cubrid-ci-trigger/SKILL.md) | 중복 취소 방지 가드를 지키며 GitHub Actions `gha-ci` 실행, 재실행, 대기 |
| [`cubrid-ci-analyze`](cubrid-ci-analyze/SKILL.md) | `cubrid-ci`로 정확한 커밋 기준 Actions 근거와 테스트 이력을 모아 실패 원인 리포트 작성 |
| [`cubrid-pr-merge`](cubrid-pr-merge/SKILL.md) | 사용자 전용 호출: 준비 상태 확인, squash 커밋 메시지 검사, TC/엔진 PR 머지(또는 `ready: true` 시 `@mhoh3963` 강제 머지 요청) 및 후처리 |
| [`cubrid-pr-merges`](cubrid-pr-merges/SKILL.md) | 다수 PR 머지 및 준비 상태 일괄 점검 |

### 4. 레퍼런스 및 운영

| 스킬 | 역할 |
| --- | --- |
| [`cubrid-manual-search`](cubrid-manual-search/SKILL.md) | 로컬 영/한 RST 매뉴얼에서 파일·라인 근거와 함께 CUBRID 질문 답변 |
| [`cubrid-disk-cleanup`](cubrid-disk-cleanup/SKILL.md) | Linux CUBRID 홈 디스크 사용량 점검, 실행 프로세스 및 워크트리 안전 확인 후 단계별 정리 |
| [`daily-schedule`](daily-schedule/SKILL.md) | `my-cubrid-schedule`, 외부 `track-work` 원장, 실시간 GitHub/CI 상태로 일간·주간 계획 관리 |
| [`my-cubrid-skills-create`](my-cubrid-skills-create/SKILL.md) | `my-cubrid-skills`에 새 스킬 스캐폴딩 및 등록 |

### 5. 내부 공통 기반

| 스킬 | 역할 |
| --- | --- |
| [`cubrid-common`](cubrid-common/SKILL.md) | 공통 워크플로 정책, 사용자 컨텍스트, 네이티브 testkit 사전 점검 및 판정 로직, CI 근거 식별, 보조 스크립트 |

### CI 및 테스트 스킬 구성

스냅샷 분석과 워크플로 트리거를 분리했고, SQL, medium, shell 실행기는 각자 선택·판정 계약을 유지하면서 사전 점검 로직을 [`cubrid-common`](cubrid-common/SKILL.md)에서 공유합니다.

| 책임 | 스킬 |
| --- | --- |
| 읽기 전용 런타임 스냅샷 및 원인 리포트 | [`cubrid-ci-analyze`](cubrid-ci-analyze/SKILL.md) |
| 승인된 단발 CI 트리거 및 중복 방지 | [`cubrid-ci-trigger`](cubrid-ci-trigger/SKILL.md) |
| 로컬 shell 케이스 집중 실행 | [`cubrid-test-shell-run`](cubrid-test-shell-run/SKILL.md) |
| 로컬 SQL 케이스 집중 실행 | [`cubrid-test-sql-run`](cubrid-test-sql-run/SKILL.md) |
| 로컬 medium 케이스 집중 실행 | [`cubrid-test-medium-run`](cubrid-test-medium-run/SKILL.md) |
| 빌드, 설치, 설정된 `ctest` 스위트 | [`cubrid-build`](cubrid-build/SKILL.md) |
| 신규 동작 테스트 케이스 작성 | [`create-testcases`](create-testcases/SKILL.md) |
| 공통 사전 점검, CI 식별, 보조 헬퍼 | [`cubrid-common`](cubrid-common/SKILL.md) |

### 이전된 CLI 번들 및 범용 스킬

독립 CLI 및 스펙 스킬은 각 소유 저장소와 함께 설치합니다.

| 스킬 | 소유 저장소 | 로컬 체크아웃 / 설치 |
| --- | --- | --- |
| `cubrid-jira`, `cubrid-jira-kanban-sync` | [`vimkim/cubrid-jira`](https://github.com/vimkim/cubrid-jira) | `~/gh/cubrid-jira` (`just install`) |
| `cubrid-jira-dup` | [`vimkim/cubrid-jira-duplicate`](https://github.com/vimkim/cubrid-jira-duplicate) | `~/gh/cubrid-jira-duplicate` (`just install`) |
| `cubrid-xref` | [`vimkim/cubrid-xref`](https://github.com/vimkim/cubrid-xref) | `~/gh/cubrid-xref` (`just install`) |
| `cubrid-worktree` | [`vimkim/cubrid-worktree`](https://github.com/vimkim/cubrid-worktree) | `~/gh/cubrid-worktree` (`just install`) |
| `cubrid-qa-fetch` | [`vimkim/cubrid-qahome-fetcher`](https://github.com/vimkim/cubrid-qahome-fetcher) | `~/gh/cubrid-qahome-fetcher` (`just install`) |
| `cubrid-oos-context` | [`vimkim/cubrid-oos-context`](https://github.com/vimkim/cubrid-oos-context) | `~/gh/cubrid-oos-context` (`just install`) |
| `workflow-hygiene`, `cubrid-issue-intake`, `cubrid-review-intake` | [`vimkim/my-cubrid-workflow`](https://github.com/vimkim/my-cubrid-workflow) | `~/gh/my-cubrid-workflow` (`just sync`) |

`cubrid-ci`는 [`vimkim/cubrid-ci`](https://github.com/vimkim/cubrid-ci)(`just install`)에 있습니다.

범용 스킬 `gh-pr-comments-all`, `resolve-greptile-comments`, `markdown-write`, `track-work`는 [`vimkim/my-skills`](https://github.com/vimkim/my-skills)로 옮겼습니다(`question-socratically`도 함께 이동 후 비활성화). `daily-schedule`과 `my-cubrid-skills-create`는 이 저장소에 남습니다. 자세한 내용은 [docs/general-skills-migration.md](docs/general-skills-migration.md)를 보세요.

## 사용법과 설정

설치한 스킬은 Claude Code에서 슬래시 명령으로 호출하며, 문맥에 맞춰 자동으로 선택되기도 합니다.

```text
/cubrid-pr-create CBRD-26583
/cubrid-ci-analyze https://github.com/CUBRID/cubrid/pull/6864
/cubrid-manual-search What is the default value of max_clients?
/cubrid-performance Make this workload faster; no historical baseline is available
/create-testcases CBRD-26609
```

`cubrid-pr-create`는 먼저 한국어 PR 본문과 재개 메타데이터를 `my-cubrid-docs`에 저장합니다. 사용자가 발행 단계를 확인하면 저장된 본문으로 초안 PR을 열거나 기존 PR 설명을 갱신합니다.

### 설치 관리 및 동기화

```sh
just sync                # verify current skills, then recoverably prune obsolete owned skills
just sync-dry-run        # preview additions, conflicts, and removals without mutation
just list                # list installed skills for claude-code and codex
just remove cubrid-build # remove a specific skill directly (no recovery backup)
```

`just sync`는 Git pull을 실행하지 않습니다. **Python 3.12+**, **Git**, **just**, **Node 22.20+**, **npm/npx**가 필요합니다. Python 표준 라이브러리 엔진이 격리된 스테이징 홈에서 `skills@1.7.0`을 호출하고, 두 에이전트 저장소를 검증한 뒤 승격과 정리를 진행합니다.

- **소유권 상태**: `~/.local/state/skill-collections/state.json`과 인스톨러 메타데이터에 기록합니다. 수정되었거나 수동 관리·타사 소유 스킬은 보존하며 충돌 시 종료 코드 `2`를 반환하고 정리를 중단합니다. 인스톨러·스캔·검증 오류는 `1`, 피어 근거 누락은 정리를 건너뛰고 `2`를 반환합니다.
- **컬렉션 간 이전**: [`collection-sync.json`](collection-sync.json)에 형제 체크아웃(`../my-skills`)과 승인된 이전 목록을 적습니다. 워크트리나 다른 경로를 쓸 때는 `just sync --config /absolute/path/config.json`을 넘깁니다.
- **복구 가능한 정리**: 삭제되는 미수정 소유 스킬은 `$XDG_STATE_HOME/skill-collections/recovery/removed-*`(기본 `~/.local/state`)에 백업합니다. 기존 스킬을 덮어쓰지 않고 복원합니다.

```sh
just sync-dry-run --restore /absolute/path/to/recovery/removed-XXXX
just sync --restore /absolute/path/to/recovery/removed-XXXX
```

다음 일반 동기화 전에 원본 디렉터리도 함께 복원하세요.

### 사전 요구 도구

| 도구 | 필요 스킬 | 설치 |
| --- | --- | --- |
| `cubrid-worktree` | `cubrid-disk-cleanup` | `~/gh/cubrid-worktree`에서 `just install` |
| `cubrid-jira` | `cubrid-jira-issue-write`, `cubrid-pr-merge` | `~/gh/cubrid-jira`에서 `just install` |
| `cubrid-jira-dup` | `cubrid-jira-issue-write` | `~/gh/cubrid-jira-duplicate`에서 `just install` |
| `gh` | `cubrid-ci-trigger`, `cubrid-ci-analyze`, `cubrid-pr-create` | [cli.github.com](https://cli.github.com/) |
| `cubrid-ci` | `cubrid-ci-analyze` | `~/gh/cubrid-ci`에서 `just install` |
| `testkit` | `cubrid-test-sql-run`, `cubrid-test-medium-run`, `cubrid-test-shell-run` | 대상 `cubrid-testkit` 리비전을 `go install` |
| JDK 8 + CTP 자산 | `cubrid-test-sql-run`, `cubrid-test-medium-run` | 선택한 워크트리 환경의 설정 사용 |
| `work-tracker` | `daily-schedule` (외부 `track-work` 사용) | `~/gh/work-tracker`에서 `just install` |

## 개발과 라이선스

[`tools/sync_skills.py`](tools/sync_skills.py)는 `vimkim/my-skills/scripts/sync_skills.py`의 독립 벤더링 사본이므로 두 파일을 함께 맞춥니다. 이 체크아웃에서 바이트 일치 여부, 래퍼 스크립트, 복원 동작을 격리 검증합니다.

```sh
python3 ../my-skills/tests/check_vendored_sync.py .
```

README 다이어그램 원본은 `assets/readme/source/how-it-works.json`에 있습니다. 원본이나 핵심 단계를 바꾼 뒤에는 Archify `finalize workflow`(`--repo-root . --quality showcase`)와 `export-svg.mjs`로 `assets/readme/how-it-works-{light,dark}.svg`를 다시 생성합니다.

이 저장소에는 현재 최상위 `LICENSE` 파일이 없습니다(타사 `pstack` 라이선스는 [`cubrid-code-review/references/pstack-license.txt`](cubrid-code-review/references/pstack-license.txt)에 보관합니다).
