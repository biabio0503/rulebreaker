# 분기 기준과 통합 검증

`parallel-base-v1`은 이 계약, fixture, 사용자 테스트를 함께 담은 로컬 Git 태그다. 기준 커밋의 전체 SHA는 `git rev-parse parallel-base-v1^{commit}`으로 확인한다. 태그를 옮기지 않는다. 2단계 제품 커밋은 `c22e5a2`, 사용자 테스트를 원본 그대로 추가한 커밋은 `4552b14`다.

| 브랜치 | worktree (같은 상위 폴더 기준) | 세션에서 여는 폴더 |
|---|---|---|
| `codex/dev` | `rulebreaker/` | 기존 통합 저장소 |
| `codex/detection` | `rulebreaker-detection/` | 3단계 생산자 |
| `codex/explanation` | `rulebreaker-explanation/` | 4단계 소비자 |

각 Codex 세션을 해당 폴더에서 열고 다음 명령으로 checkout과 공통 조상을 확인한다. 처음 준비된 상태에서는 세 브랜치의 HEAD가 모두 태그와 같다. 분기 후에는 각자 다른 커밋을 쌓는다.

```sh
git worktree list
git status --short --branch
git rev-parse HEAD
git rev-parse 'parallel-base-v1^{commit}'
git merge-base --is-ancestor parallel-base-v1 HEAD
```

## 시작할 때 확인할 결과

- 전체 pytest에는 `tests/test_semantic_independent_causes.py`의 실패 1건이 있다. 2단계 보존 커밋 전부터 요구한 `independent_invariant_causes` 옵션이 없다. 테스트 원문 SHA-256은 `bfbbb955a35b05e82b5e7f862f9962257f6eb0106cd0c8a3fc3165692879f577`이다. 전체 Ruff 포맷 검사도 이 파일 1개를 지목한다. 현재 수치와 새 실패를 구분한다. 3단계에서 해당 요구사항을 구현하고 포맷을 정리한 뒤 두 검사를 모두 재실행한다.
- 준비본의 전체 결과는 Python **610 통과·1 실패**, Vitest **17 통과**, Chromium **78 통과**다. 7개 Python 계약 테스트와 6개 소비자 스키마 테스트가 포함돼 있다. 공통 계약과 4단계 fixture는 별도로 전부 통과한다. [검증 기록](../../EVALUATION.md#parallel-preparation) · [로컬 증거](../evidence/parallel-preparation/checks.log.gz)
- 각 트리의 `.venv`와 frontend의 두 `node_modules`를 해당 checkout에 설치한다. 루트에서 `uv sync --locked --extra dev`, `npm ci --prefix frontend`, `npm ci --prefix frontend/scripts/contracts`를 사용한다. 상대 경로에서 실행해야 Python의 editable 설치와 OpenAPI 생성기가 현재 트리의 코드를 읽는다. 기본 E2E는 8011·4173 포트를 사용하므로 같은 기기에서는 전체 Chromium 검사를 한 번에 한 트리에서 실행한다.

## 병렬 검증

3단계는 기존 실행기·검증기·탐색을 재사용하고 실제 출력과 최소 fixture를 대조한다. 4단계는 준비된 JSON을 읽어 원인이 없는 경우, 대상·조건 정보가 생략된 경우와 0수 반례도 처리한다. 3단계를 기다리지 않고 각자의 트리에서 다음 두 검사를 실행할 수 있다.

```sh
.venv/bin/pytest -q tests/test_parallel_contract.py
npm --prefix frontend test -- --run tests/unit/parallel-contract.test.ts
```

fixture에는 생성 당시의 전체 응답이 고정돼 있다. 재실행에서 입력·판본·판정과 각 조건의 근거를 확인하고, 보관된 증인과 영수증을 재생한다. 탐색 순서·조사량·추가 증인은 개선될 수 있다. 이 경우 원인을 설명하고 기존 fixture를 보존한 채 새 생산자 사례를 추가한다. 이전 실패를 숨기기 위한 fixture 덮어쓰기, 테스트 제외, skip 또는 xfail은 허용하지 않는다.

## 병합 순서

1. 각 브랜치에서 `git diff --check parallel-base-v1...HEAD`와 `git diff --name-only parallel-base-v1...HEAD`로 수정 파일을 확인한다. 계약 수정 요청에는 최소 fixture·누락 필드·기존 소비자 영향을 적는다. 3단계가 결정하고 4단계가 요청 상태를 갱신한다. [파일 소유권](OWNERSHIP.md) · [요청 문서](CHANGE_REQUESTS.md)
2. 통합 담당자가 `rulebreaker/`의 `codex/dev`에서 3단계의 검사 결과와 구형 영수증을 확인한 뒤 `git merge --no-ff codex/detection`을 실행한다. 변경한 API는 3단계에서 `npm --prefix frontend run api:generate`로 생성하고 커밋한다. 통합에서는 `api:check`로 대조한다.
3. 4단계에서 병합된 계약이 필요하면 자기 트리에서 `git merge codex/dev`로 받아 소비자 테스트를 실행한다. 완료 후 통합 담당자가 `codex/dev`에서 `git merge --no-ff codex/explanation`을 실행한다. 공통 스키마나 실행 의미의 충돌은 3단계가 판정한다.
4. 통합 트리에서 아래 전체 검사를 수행하고 변경한 사용자 흐름을 실제 브라우저에서 확인한다. 별도 판본·기준 규칙의 초기 상태와 프레임, 확실성과 종료 사유, 구형 v1 다운로드, 영수증 재생과 그래프 근거를 대조한다. 실패 명령·테스트 ID·커밋·담당자를 기록하고 수정 후 다시 실행한다.

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy backend/rulebreak
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:/tmp/rulebreak-integration-coverage.json
.venv/bin/python scripts/check_core_coverage.py /tmp/rulebreak-integration-coverage.json
.venv/bin/python scripts/check_form_roundtrip.py
npm --prefix frontend run api:check
npm --prefix frontend run format:check
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend test -- --run
npm --prefix frontend run build
npm --prefix frontend run e2e
.venv/bin/python scripts/audit_tree.py --ref HEAD
git status --short --branch
```

최종 수용 조건은 독립 원인 테스트를 포함한 전체 테스트·포맷 통과, 핵심 분기 85% 이상, 기존 API·다운로드·재생 호환, 신규 결함·교착·순환·도달 불가능 증거의 일치다. 작업 단위의 검증 결과는 각 브랜치 기록에 남기고, 통합 담당자는 최종 결과를 PROGRESS와 EVALUATION에 기록한다.

## 5단계 통합 결과

`codex/dev`에 탐지와 설명 브랜치를 순서대로 병합하고, 제품 커밋 `f3e88cf`의 실제 result·영수증·폼 작성과 전체 오프라인 사용자 흐름을 검증했다. 상단의 시작 기준선은 분기 당시 기록이다. [최종 검사 결과와 성능 기준선](../evidence/stage5-integration/README.md)
