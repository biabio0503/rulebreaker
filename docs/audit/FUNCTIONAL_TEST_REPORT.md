# 기능 및 통합 테스트

감사 시작 시 `codex/dev`는 `c11a04d`, 원격 추적 브랜치보다 113커밋 앞이었고 미커밋 변경은 없었다. 탐지 브랜치의 인계 커밋 `777a42e`와 설명 브랜치의 `445709a`는 각각 `2b96f4c`·`200b20c`로 병합됐다. `f3e88cf`에서 Studio가 실제 result API를 사용하도록 연결된 이력을 확인했다. 공개 V1/V2 계약, 루트의 목표·진행·평가·명세·계획·루브릭·반복 기록, README, 소스·테스트와 두 인계 문서를 대조했다. 엔진은 `ce93dcc`, 브라우저는 `93f8205`, README의 예제 측정 명령은 `35d8005`에서 수정했다. [통합 계약](../parallel/INTEGRATION.md) · [기능별 판정](FEATURE_MATRIX.md)

## 실행 결과

저장소 루트에서 실행했다. 시간은 한 호스트의 관측값이다. 하위 테스트군은 전체 집계에 이미 포함된다.

| 실행 | 통과 | 실패 | 건너뜀 | 결과와 비교 |
|---|---:|---:|---:|---|
| 시작판 `.venv/bin/python -m pytest -q` | 685 | 0 | 0 | 직전 5단계와 동일. [원본](../evidence/functional-audit/baseline-pytest.log.gz) |
| 최종 `.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:/tmp/coverage.json --junitxml=/tmp/test-results.xml` | 808 | 0 | 0 | 신규 123개 포함. `scripts/check_core_coverage.py`에서 핵심 분기 2,271/2,586 (87.82%). Starlette TestClient 사용 중단 안내 1건. [로그](../evidence/functional-audit/pytest.log.gz) · [모듈별 집계](../evidence/functional-audit/python-suites.json) |
| `.venv/bin/pytest -q benchmarks/v2/test_scoring.py` | 3 | 0 | 0 | 공개 채점기 자체 회귀. 808개와 독립된 분모. |
| `.venv/bin/python scripts/check_form_roundtrip.py` | 8 | 0 | 0 | 브라우저 YAML 편집 함수 → 실제 Python 컴파일러 round trip. [타입·실행 지문](../evidence/functional-audit/form-roundtrip.json) |
| `.venv/bin/python benchmarks/v2/new_oracle.py` | 34 | 0 | 0 | 체스·체커 기준 판본 3개에서 정상 동작과 거부를 포함한 이동 시도 수. |
| 시작판 `npm --prefix frontend test -- --run` | 35 | 0 | 0 | 5단계 기록과 동일. |
| 시작판 `npm --prefix frontend run e2e` | 137 | 1 | 0 | 이전 기록 138/138. 실제 검증 응답과 경합할 때 소유권·횟수 폼의 비교값이 사라졌다. |
| 최종 `npm --prefix frontend test -- --run` | 36 | 0 | 0 | 폼 재검증 중 편집값 보존 회귀 포함. [로그](../evidence/functional-audit/quality.log.gz) |
| 외부 IP 차단 후 `npm --prefix frontend run e2e -- --reporter=line` | 142 | 0 | 0 | 71개 시나리오 × 1280×800·1440×900. 실제 FastAPI와 Chromium 사용, 3.7분. [로그](../evidence/functional-audit/chromium.log.gz) |
| `.venv/bin/python scripts/benchmark.py --output /tmp/benchmark.json` | 3 | 0 | 0 | 보상 예제마다 5회, 한도·취소 및 작업 슬롯 반환까지 확인. [실측](../evidence/functional-audit/example-benchmark.json) |
| 역사 후보용 `.venv/bin/pytest -q benchmarks/experiments/board-progress-alternatives/test_distinct_progress.py` | 1 | 2 | 0 | 기본 제품은 교착·순환마다 대표 증인을 반환한다. 폐기된 다중 경고 후보는 각각 최대 8개를 요구한다. 보관된 `9e254b8` 원본과 `alternatives.patch`를 임시 디렉터리에 복원한 후보에서 같은 3건 전부 통과. [원래 실험 판정](../../benchmarks/experiments/board-progress-alternatives/README.md) |

Python 전체에 포함된 세부 경로는 DSL 컴파일·스키마·식(`test_compiler_review` 28, `test_dsl` 13, `test_schema` 10, `test_expressions` 56), 엔진 전이와 oracle(22+4), 탐지 20종 기존 수용행렬(60), 공통 계약(12), 판본 관리(7), 저장 보고서(3), 신규 공식 국면·거부·판본 보존 검사(11)다. 과거 제품을 명시적으로 여는 호환 테스트도 전체 실행에 포함했다. 통합 API는 임시 SQLite 기반 FastAPI TestClient를, E2E는 실제 로컬 HTTP 서버를 사용했다. [전체 목록](../evidence/functional-audit/python-suites.json)

`ruff check .`, `ruff format --check .`, `mypy backend/rulebreak`, 프런트엔드 `api:check`, `format:check`, `lint`, `typecheck`, `build`를 실행했다. 브라우저 계약의 TypeScript 테스트에서 필수 기본값이 빠진 초안을 발견해 생성 타입에 맞게 보완했다. Vite의 500 kB 초과 청크 안내가 남아 있다. [품질 검사](../evidence/functional-audit/quality.log.gz)

## 브라우저에서 완주한 사용자 흐름

실제 Chromium이 시작한 새 님 프로젝트에서 다음 작업을 이어서 수행했다. Playwright는 API 요청을 실제 서버로 전달하고 브라우저에 반환된 분석·재생·저장·다운로드 결과를 읽었다. 기능별 위젯이나 오류 표시를 따로 다루는 테스트는 이 흐름의 분모와 분리했다. [전체 시나리오](../../frontend/tests/e2e/audit-session.spec.ts)

| 단계 | 브라우저 작업과 확인한 결과 |
|---|---|
| 1–6 | 로컬 앱을 열고 빈 프로젝트 생성 → A·B 좌석 설정 → 공유 돌 1개 설정 → 가져가기 행동·종료 조건·전이 의무 작성 → 생성 YAML과 규칙서에서 의도적으로 잘못 넣은 `stones - 0` 확인. |
| 7–12 | 시뮬레이터에서 A의 수가 허용되나 양쪽에 돌 1개가 남음 → 실제 분석 실행 → 전이 위반과 순환 경고 선택 → 최초 위반 1수·조건 확인 → 원인 효과 위치 확인 → 두 반례 재생. 순환은 1상태·1간선. |
| 13–18 | 선택한 효과의 읽기·쓰기·실행 간선 확인 → YAML에서 해당 식이 선택됨 → 직접 `stones - 1`로 수정 → 재분석 PROVEN → 부모 판본을 가진 새 버전 저장 → 내려받은 보고서의 YAML·해시·판정·판본 ID 대조. 마지막 수 뒤에는 돌이 0개가 되고 다음 수가 거부됐다. |

그래프의 실제 화면은 [1280×800](../evidence/functional-audit/live-rule-graph-1280.png)과 [1440×900](../evidence/functional-audit/live-rule-graph-1440.png)에, 해당 실행에서 내려받은 보고서는 [1280](../evidence/functional-audit/last-counter-1280.json)과 [1440](../evidence/functional-audit/last-counter-1440.json)에 있다. 역방향으로는 가져온 YAML의 고급 필드와 주석을 보존한 채 폼에서 수정하고 다시 내보냈다. 독립 님 상태표와 새로 연 판본의 실행 의미를 비교했다. [역방향 검사](../../frontend/tests/e2e/authoring-input.spec.ts) · [님 상태표 검사](../../frontend/tests/e2e/structured-nim.spec.ts)

## 분석 모드

| 모드와 독립 입력 | 기대 | 실제 |
|---|---|---|
| A · 원본 UNO 불변식과 벌칙 장수가 잘못된 실행 규칙 | 기존 불변식에는 도전 벌칙 장수가 없어 해당 결함을 확정할 근거가 없다. | 명시된 의무에 대해 완결 탐색, 목표 경고 0. 커넥트 포에는 자기 차례 의무가 있어 금색 첫 수를 검출했다. |
| B · 같은 UNO에 `손패 증가=6`인 외부 전이 조건 | 정상에서는 통과, 변형의 두 번째 수에서 위반 | 정상 PROVEN, 변형 CONFIRMED. 실제 증가량 4와 도전 이전·이후 상태 모두 일치했다. 로스트 시티에서도 방금 버린 카드 회수를 두 번째 수에서 찾아냈다. |
| C · 정상 UNO와 변형, 동일 관측 요구 | 같은 도전 결과 손패 차이 검출 | `state.b_cards` 7 대 5, 최초 2수. 동일 게임에 허용된 표기 차이 하나를 둔 판본은 PROVEN. |

시간 한도와 1상태 한도를 각각 강제한 UNO에서 INCONCLUSIVE·partial과 정확한 중단 이유가 반환됐다. 의도가 적용된 적 없는 경우와 깊이가 짧은 경우도 별도 테스트했다. [게임 검사](BOARDGAME_TEST_REPORT.md) · [경계 검사](../../tests/test_semantic_v2_boundaries.py)

## 20종 결함과 반례의 독립 검증

20종 모두에서 정상·의도적 변형·깊이 0·허용 예외·선행 해제 규칙을 추가한 복합 변형을 각각 실행했다. 총 100/100개 테스트가 통과했다. 검사할 명시적 의무 및 타입별 연산은 [결함별 판정표](../parallel/detection/SEMANTICS.md)에 있다. B는 일반 조건을 독립 입력으로 제공한다. 같은 모델에서 의무를 제거한 A, 추정 의무, 최소 깊이 경계, 상충의 두 개별 경고는 [기존 수용행렬](../../tests/detection/test_acceptance.py)에서 확인했다.

| 검증 단위 | 실제 일치 | 성공 기준 |
|---|---:|---|
| 행동열 | 42/42 | 독립 전이표가 같은 주체·인자·대상에 대해 같은 허용·거부를 냄 |
| 프레임 | 98/98 | 매 단계 모든 주체의 전후 상태·보상·기여·종료를 대조. 변화가 없는 합법 수 포함 |
| 목표 위반 | 42/42 | 유한 반례는 접두부를 전부 실행해 최초 목표 위반과 최종 상태를 확인. 그래프 반례는 전체 선택과 후속 상태의 폐쇄를 검산 |
| 확정 설명 | 42/42 | 기대·실제 값의 타입과 개별 관측 사실 100/100 일치. 대상 바인딩·YAML 좌표를 별도로 대조 |
| 직접 원인 | 목표 경고 30/40 | 주입한 변경 절과 솔루션이 제시한 직접 후보의 교집합. 상충의 부가 경고 포함 시 30/42 |

교착 2/2는 실제 비종료 상태의 모든 선택을 시도했다. 순환 2/2는 진입·복귀와 구성원마다 탈출 간선이 없음을, 목표 부재 2/2는 완결 도달 집합 전체에서 상태가 빠졌음을 독립 확인했다. 3노드 그래프 512개에 대한 기존 집합 폐쇄 회귀도 통과했다. 추가 5개 회귀는 동일 보드의 반복 트리거에서 가장 오래된 기한 1·2·4, 기한 전 종료·면제, 초기·중간·판정값·모드·인증서 변조 및 불충분한 범위의 거부를 확인했다. 이 기능 확인용 표본과 132개 실제 게임 사례의 성능 분모는 각각 보존했다. [유형×조건 100행](../evidence/functional-audit/oracle-matrix.json.gz) · [경고별 관측과 원인](../evidence/functional-audit/observations.json) · [실제 게임 baseline](../../benchmarks/reports/pre-optimization-baseline.md)

## 오류 재현과 재검증

1. 그래프·범위 검사 2개가 수정 전 실패했다. 저장 API에서 승패와 검증 조건의 간선이 빠졌고 기본 앱 로드만으로 자동 수정 모듈 8개가 올라왔다. 컴파일한 조건·누적 효과 의존성을 graph에 연결하고, 과거 전용 모듈의 import를 호출 시점으로 옮겼다.
2. 모델 변수 `prerequisites_met=true`가 실제 선행 행동의 부재를 가렸다. 진단키와 DSL 값을 분리한 후 선행 행동·거절 이유·좌석 회전·기한 4개 회귀가 통과했다. 충돌이 없는 기존 영수증을 같은 버전 계약으로 재생했다.
3. Chromium의 폼 편집 경쟁을 실제 `/validate` 응답만 지연해 결정적으로 재현했다. 정규화된 자료형과 표현식으로 편집기를 식별하도록 수정하고 입력·적용된 식을 확인했다. 신규 전체 흐름에서 접근성 선택자가 옵션 텍스트까지 포함해 시간 초과한 문제도 실제 콤보박스 역할로 교정했다.
4. 과거 그래프 단언이 가산 보상의 읽기 하나를 누락했다. 출석 보너스의 조건식은 출석 플래그를 읽으며 가산 효과는 기존 보상도 읽는다. 두 개의 **명명된 간선**과 총수를 검사하도록 보완했다. 기존 검사 실패 및 원래 연구 후보 기록은 보존했다. [실패 원본 모음](../evidence/functional-audit/intermediate.log.gz)
5. 그래프에서 한 변수를 읽은 뒤 같은 변수에 쓰는 두 SVG 곡선이 거의 같은 위치에 그려졌다. 곡선을 분리하고 서로 다른 간선 중점의 간격을 실제 Chromium에서 측정하는 회귀를 추가했다.
6. README의 예제 벤치마크 명령이 커넥트 포의 보드 계약을 보상 계약으로 읽다가 `model_sha256` 키 오류로 종료됐다. 명령 자체를 실행하는 테스트로 실패를 재현한 뒤 역사적 보상 예제 3개의 고정 목록을 복원했다. 수정 후 보상 시나리오 15회와 실행 중 작업 취소가 완료됐다. 라이브 Uvicorn smoke는 보드게임을 포함한 4개 카탈로그 항목에서 저장 판본과 컴파일 지문을 대조했다. [CLI 회귀](../../tests/regression/test_example_benchmark.py) · [라이브 smoke](../../tests/smoke_api.py)
