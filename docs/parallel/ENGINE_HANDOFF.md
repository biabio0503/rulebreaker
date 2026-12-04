# RuleBreak 3단계 엔진 인계

`codex/detection`의 제품 커밋은 `0d3a4b0586dacb2c8c81390b5a49c1b2d04527d9`다. 공통 조상은 `parallel-base-v1`의 `906ac3b97b320e499f336e8fa016298b10bc91dc`다. 최종 인계 커밋의 로컬 태그는 `rulebreak-stage3-detection-v1`이며 `git rev-parse 'rulebreak-stage3-detection-v1^{commit}'`으로 이 문서와 측정 자료를 포함한 전체 SHA를 확인할 수 있다.

## 구현과 사용

- 유한 상태 BFS와 주체별 조건 모니터를 연결했다. 물리 상태가 같은 행동도 횟수·미이행 의무·순서 진행도가 다르면 다른 검증 상태다. 규칙 단독, 독립 설계 의도, 정상 기준 비교를 지원한다. 20종의 입력·논리식·판정 범위 및 한계를 표로 제공한다. [검증 의미](detection/SEMANTICS.md)
- 일반 불변식은 선택적으로 위반 전까지 깨끗한 경로를 재탐색하여 서로 다른 직접 쓰기 위치의 최단 반례를 보관한다. 전체 상태 그래프에서 더 짧은 우회 경로가 있어도 실제로 제시할 깨끗한 경로에 깊이 제한을 적용한다.
- 작성 폼에서 사용하는 구조화 모델은 render-model을 거쳐 분석하고, YAML은 편집 상태에서 직접 분석한다. 신규 result API는 실제 후보·기준 초기 상태, 행동 전후 프레임, 주체·명시된 대상, 실행 규칙과 조건 결과, 변경 변수, 위치, 확실성, 탐색 종료와 증명 자료를 같은 증거 ID로 묶는다. [인터페이스 및 호출 방법](ENGINE_CHANGES.md) · [실행 fixture](fixtures/interaction.json)
- 교착은 가능한 선택의 전수 거부, 순환은 실제 출구 없는 비종료 강연결요소, 필수 상태 부재는 완결한 도달 그래프로 판정한다. 영수증 재생은 그래프를 다시 탐색한다. 일반 분석의 대표 반례와 개별 확실성은 탐색이 partial이어도 유지한다.

## 고정 커밋 검사

macOS arm64, Python 3.11.18, Node 24.22.0, npm 11.19.1, 저장소 잠금 의존성을 사용했다.

| 검사 | 실제 결과 |
|---|---|
| 전체 Python 회귀와 분기 검사 | pytest 685 통과, 실패·건너뜀 0. 핵심 분기 2,253/2,566 (87.80%). Starlette TestClient 의존성 경고 1건. |
| 20유형 수용 행렬 | 각 유형의 정상·결함·정상 대안, 복합 결함, 증거 깊이 경계, 깊이 0, inferred와 규칙 단독 미확정, 별도 엔진 재실행, witness·영수증 재생, 변조 거부. 20 × 3 매개변수 테스트 통과. 표본은 tests/detection에서 생성한다. |
| 독립 그래프 검산 | 3개 정점의 간선 배치 512개에서 교착·닫힌 순환·목표 부재 1,536개 판정이 집합 폐쇄 오라클과 일치했다. 생성된 그래프 증인을 재탐색했다. |
| 읽기 전용 별도 검토 | 독립 검토자가 두 주체의 길이 0~4 행동열 4,681개에서 순서·복합·기한 내 필수 행동의 마지막 관측을 문자열 오라클로 대조했다. 검사 과정에서 발견한 깨끗한 경로의 깊이 초과, 그래프 영수증의 bool/int 혼동, 기준 필드의 순서 문제를 수정했다. |
| 파일 및 전송 계약 | 고정된 이전 반례·영수증 재생, typed 인자와 JSON 객체 키 순서, 롤백, 미선언 행동, 양쪽 실제 실행, 해석 불가한 초기 승패를 검사했다. 새 생산자의 구형 입력 5개를 공통 기준 커밋의 원본 Ajv·OpenAPI 스키마로 검증했다. |
| 프런트·작성 회귀 | Vitest 18 통과. 최신 봉투 스키마로 실제 API의 20종 결과를 검사했다. 4개 예제 8개 폼 왕복, OpenAPI 대조, TypeScript, ESLint, Prettier, 프로덕션 빌드 통과. Vite에서 기존 번들 크기 안내가 출력됐다. |
| 브라우저 | Chromium 1280×800과 1440×900 전체 78/78 통과, 3.6분. 생성물을 고정한 재실행이다. |
| 정적 검사 | Ruff 검사와 전체 포맷, mypy, 소스 트리 감사 통과. |

처음 전체 Chromium 검사 중 API 생성 파일을 갱신한 시점에 Vite가 검사 화면을 다시 열어 1건이 시간 초과했다. 당시 결과는 77 통과·1 실패였다. 추적 기록에서 화면 교체와 같은 시각의 hot update를 확인했다. 제품 커밋을 고정하고 생성물 쓰기를 끝낸 후 전체 검사를 다시 실행했다.

[Python·분기·왕복·Chromium 실행 로그](detection/checks.log.gz)

주요 재현 명령은 독립 worktree 루트에서 실행한다.

```sh
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:/tmp/rb-stage3-coverage.json
.venv/bin/python scripts/check_core_coverage.py /tmp/rb-stage3-coverage.json
.venv/bin/python scripts/check_form_roundtrip.py
npm --prefix frontend run api:check
npm --prefix frontend test -- --run
npm --prefix frontend run e2e
```

## 현재 벤치마크

공개 V2 개발 분할만 고정 제품에서 탐지로 한 번 실행했다. 모드별 결함 4개·정상 3개, 총 21건이다. 정밀도와 재현율은 기존 V2 채점기의 사례 단위 분모이며 재생률은 채점한 주장 단위다. 정상 오탐 분모에 미확정인 정상 입력도 포함된다.

| 모드 | 전체 결함 재현 | 정밀도 | 정상 오탐 | 주장 재생 |
|---|---:|---:|---:|---:|
| 규칙 단독 | 1/4 (25%) | 1/1 | 0/3 | 1/1 |
| 설계 의도 | 4/4 | 4/4 | 0/3 | 7/7 |
| 정상 기준 | 4/4 | 4/4 | 0/3 | 7/7 |

규칙 단독의 사전 판별 가능 분모에서는 1/1이었다. 설계 의도에서는 7건 중 1건이 INCONCLUSIVE였다. 새로운 게임에 대한 일반화와 독립 최종 평가는 후속 단계다. 기존 Benchmark V1·V2 결과는 원위치에 보존했다. 새 분할·정답 수정·점수에 따른 탐지 조정 없이 측정한 입력과 제품 지문, 원시 예측, 채점 결과를 별도 디렉터리에 보관했다. [실행 지문](detection/benchmark-dev/freeze.json) · [측정 결과](detection/benchmark-dev/summary.json)

공개 합성 탐색 벤치마크는 방법별 독립 프로세스 3회의 중앙 시간을 기록했다. 정확 상태 병합은 7상태·28시도에서 PROVEN, 0.489 ms였다. 닫힌 SCC는 2상태·8시도에서 1개를 확인했고 0.413 ms였다. 확장 모델은 12,000상태·78,572시도에서 state_limit으로 INCONCLUSIVE, 1,085.997 ms, 프로세스 최대 46.25 MiB였다. 이 시간은 코어 탐색 구간이다. [합성 탐색 실측](detection/search-performance.json)

재측정 시 기존 출력은 보존하고 새 빈 경로를 선택한다. 공개 개발 채점의 원시 예측은 격리한 프로세스에서 제품 커밋을 읽어 고정한다.

```sh
.venv/bin/python benchmarks/v2/run.py collect --panel new --split dev --revision 0d3a4b0 --out /tmp/rb-stage3-v2-dev
.venv/bin/python benchmarks/v2/run.py grade --out /tmp/rb-stage3-v2-dev
.venv/bin/python benchmarks/experiments/semantic-search-v2/measure.py
```

## 파일과 통합 확인

| 경로 | 변경 파일 |
|---|---|
| backend/rulebreak/dsl | schema.py, properties.py, compiler.py |
| backend/rulebreak/verify | semantic_types.py, semantic_checks.py, semantic_v2.py, semantic_causes.py, board_reference.py |
| backend/rulebreak/api | detection_result.py, semantic.py, wire.py, main.py |
| frontend/src/api | client.ts, contracts.d.ts, schemas.json |
| 테스트 | tests/test_parallel_contract.py, tests/test_semantic_independent_causes.py, tests/detection/{scenarios,produce_packets,test_acceptance,test_graph_oracle,test_mechanics}.py, frontend/tests/unit/parallel-contract.test.ts |
| docs/parallel | CONTRACT.md, analysis-result.v1.schema.json, fixtures/interaction.json, ENGINE_CHANGES.md, ENGINE_HANDOFF.md, detection/의 판정표·검사·측정 자료 |

4단계 소비자는 result 경로와 증거 해시로 연결하고, 차례·보상·승패처럼 중요한 관측 차이도 비교 정책에 따른 certainty를 그대로 표시해야 한다. 구형 자료에서는 수별 확장 필드가 생략될 수 있다. 순환과 도달 불가의 판정 위치는 그래프다. 독립 의도의 원본 행·열, 표현식 내부의 단락 평가 이력, 과거 수정 이력은 현재 데이터에 없다. [CR-E01~E03 판정](detection/SEMANTICS.md#4단계-변경-요청-판정)

통합 담당자는 선택적 DSL 필드의 폼 작성·편집 보존, 기존 결과와의 재생, 화면에서의 미제공 처리 및 두 브랜치 결합 후 전체 회귀를 확인한다. 결정적 유한 모델에서 명시된 계약을 검증하며, 확률·비공개 정보 전략·동적으로 생성되는 객체·모델에 주어지지 않은 설계 의도는 검증 범위 밖이다. 기준 비교가 정렬할 수 없는 판본은 INCONCLUSIVE로 남긴다. 소스와 테스트의 병합은 통합 담당자가 수행한다.
