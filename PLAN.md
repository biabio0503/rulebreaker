# RuleBreak 작업 계획

## 기능 감사 종료와 후속 성능 개선 계획 · 2026-12-04

핵심 기능 감사, 독립 게임·반례 검산, 실제 브라우저와 캐시 기반 새 설치 검증을 완료했다. 후속 작업은 기존 공개 패널의 입력·채점·한도를 고정한 상태에서 시작한다. [확정 기준선](benchmarks/reports/pre-optimization-baseline.md)

1. 규칙 단독에서 외부 의도가 필요한 사례와 사전 판별 가능성 미판정 사례를 독립 분류한다. 제공할 의도·비교 정책을 바꾸는 실험은 별도 패널로 사전 등록한다.
2. 사례별 실패 대장에서 표적 외 경고와 잘못 식별한 원인을 먼저 추적한다. 관측 차이 묶음과 원인 검증의 효과를 경고 단위 정밀도·원인 식별률로 측정한다.
3. 명시 조건의 표현과 탐색 깊이가 실제로 병목인 국면을 분리해 비교한다. 원래 증명 조건·중단 사유를 보존하며, 독립 게임 일반화는 별도 평가로 남긴다. [분모·목표 차이·의존 관계](docs/audit/OPTIMIZATION_BACKLOG.md)

## 현행 범위 전환 · 2026-12-04 소유자 결정

1. 프로젝트 시작 화면과 탐색 메뉴를 분석 중심으로 정리한다. 빈 프로젝트와 보드게임 예제를 실제 진입점으로 사용한다. 이전 기능의 진입점과 안내 문구를 조사한다.
2. 폼·YAML 양방향 편집, 규칙서, DSL 오류 위치, 시뮬레이션을 같은 프로젝트 판본에서 연결한다. 오류 입력 후 복구와 정상·거부 행동을 검사한다.
3. 규칙 단독·설계 의도·정상 기준을 각각 실행하고 원인 위치와 의존성 그래프, 단계별 반례 재생, 판본 저장·비교·복원과 보고서를 확인한다. 반례가 없을 때에는 탐색의 종료 사유를 검사한다.
4. 자연어 초안·LLM·Ollama·자동 수정·순위화·패치·수정 보존·Patch Lab을 사용자 제품 경로에서 제거한다. 역사적 자료와 재현 경로를 별도로 보존한다.
5. 실행 가능한 개별 변경은 관련 검사로 확인하고 통합 시 현재 제품의 전체 회귀, 실제 브라우저 흐름과 오프라인 실행을 확인한다. 설치·배포 검증 결과도 해당 소스 판본에 연결한다. 발견된 미달 항목은 상태와 함께 기록한다.

탐지율 최적화·독립 최종 게임 채점은 후속 단계다. 이전 수치와 분모, 증명, 로그의 보존 상태를 확인하며 이번 제품 정리가 측정 성능을 올렸다고 계산하지 않는다. [완료 조건](GOAL_V2.md)

---

## 구조화 작성 단계 · 2026-12-04

1. 기존 DSL 컴파일러로 자료형·참조 오류의 위치를 검증하고, 로컬 수식 트리를 조합기에서 읽는다.
2. 원문을 보존하는 폼·YAML 왕복과 편집 기록을 연결하고 플레이어 대상·소유권·횟수·예외를 생성하는 폼을 통합한다. 규칙서에 실제 조건·효과·설계 의도를 표시한다.
3. 빈 폼에서 님 한 더미의 마지막 두 돌 국면을 작성해 화면에서 플레이한다. 같은 판본과 파일 왕복 후 판본을 독립적인 님 규칙과 대조한다. 관련 백엔드, 두 화면 크기의 브라우저 회귀, 배포 번들을 검증한다. [실행 증거](EVALUATION.md#authoring-20261204)

## 기존 구현 로드맵 · 보존 이력

이하 T-01~T-17, 실험 및 V2 개발 계획은 과거 구현의 의존성과 판정 기록을 설명한다.

SPEC v0.1 is scope. P0 essential product, P1 release quality, P2 competitive enhancement, P3 further extension. P0/P1 all required; optional cannot replace mandatory. H/M/L = estimated difficulty, not duration. Planned commands/paths must be created and verified, not claimed working now.

## Phases / dependency gates
0. Bootstrap and synthetic contract (T-01); run install/smoke and fixture validation.
1. DSL and state core (T-02→03; T-04 parallel after T-02). Run parser/engine/integration tests, actual API smoke.
2. Search/replay/patch/verify (T-05→06→07→08). Compare independent exhaustive oracles and golden; run baseline demo with actual engine. No partial safety.
3. Interface (T-09 parallel after T-02/04; T-10 after T-09/03; T-11 after core; T-12 after verification). UI/API contract frozen per milestone; run real Playwright each screen group. T-11 and T-12 can parallel with separate files and shared contracts, T-13 after both.
4. Full integrated QA/performance/security/UI (T-14); clean regression, independent review if available.
5. Release preparation (T-15); clean clone install/run, package smoke, rubric evaluation. T-16/T-17 optional can run parallel after deps only without risking mandatory gates.
Do not begin dependent work before prerequisite VERIFIED unless documented interface stub isolated to its own tests and not scored as done.

<a id="t-01"></a>
### T-01 — 기반/사례 계약
- 요구사항: [FR-013](SPEC.md#fr-013--), [NFR-001](SPEC.md#nfr-001--)
- 목적/구현: 개발 시작점 확보; pyproject, npm lock, tooling, sample YAML/golden fixtures 작성; clean setup 및 샘플 schema 계약
- 선행 작업: —; 우선순위 P0, 예상 난이도 M
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 설치와 초기 테스트 실행; 3개 사례 oracle 정의; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: 설치와 초기 테스트 실행; 3개 사례 oracle 정의
- 실패 시: 설치 실패 원인·버전 기록, lock 수정; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-02"></a>
### T-02 — DSL parser/compiler
- 요구사항: [FR-002](SPEC.md#fr-002--), [ALG-001](SPEC.md#alg-001--), [SEC-001](SPEC.md#sec-001--)
- 목적/구현: DSL parser/compiler 계약 충족; Pydantic typed schema, SafeLoader, Lark 또는 제한 AST expression parser, source spans, canonical hash, validation
- 선행 작업: T-01; 우선순위 P0, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 parser negative/property tests 및 malicious fixtures; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: parser negative/property tests 및 malicious fixtures
- 실패 시: 허용 문법 축소는 명시적 오류로; 요구사항 변경 금지; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-03"></a>
### T-03 — 전이 엔진
- 요구사항: [FR-004](SPEC.md#fr-004--), [ALG-001](SPEC.md#alg-001--)
- 목적/구현: 전이 엔진 계약 충족; 순수 transition, guard, simultaneous effects, contribution ledger, trace/reward attribution
- 선행 작업: T-02; 우선순위 P0, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 oracle 5개 및 invalid transition state immutability; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: oracle 5개 및 invalid transition state immutability
- 실패 시: 첫 실패 trace 최소화 및 회귀 추가; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-04"></a>
### T-04 — 저장소/API/worker 기반
- 요구사항: [FR-001](SPEC.md#fr-001--), [FR-010](SPEC.md#fr-010--), [SEC-001](SPEC.md#sec-001--)
- 목적/구현: 저장소/API/worker 기반 계약 충족; SQLite migration/transactions; FastAPI version CRUD, run metadata, job cancellation, validation and typed errors
- 선행 작업: T-02; 우선순위 P0, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 API integration, restart/rollback/conflict, malicious input; uvicorn smoke; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: API integration, restart/rollback/conflict, malicious input; uvicorn smoke
- 실패 시: atomic transaction rollback, stale draft 복구; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-05"></a>
### T-05 — bounded search / pair engine
- 요구사항: [FR-005](SPEC.md#fr-005--), [ALG-002](SPEC.md#alg-002--), [NFR-002](SPEC.md#nfr-002--)
- 목적/구현: bounded search / pair engine 계약 충족; BFS, state key, per-signature baseline vs max, bounds, deterministic priority, progress and cancellation
- 선행 작업: T-03; 우선순위 P0, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 independent exhaustive oracle, +40 expected, cutoff, perf smoke; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: independent exhaustive oracle, +40 expected, cutoff, perf smoke
- 실패 시: unsafe pruning 제거, partial 표시; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-06"></a>
### T-06 — replay / blame / rule graph
- 요구사항: [FR-006](SPEC.md#fr-006--), [FR-007](SPEC.md#fr-007--), [ALG-003](SPEC.md#alg-003--)
- 목적/구현: replay / blame / rule graph 계약 충족; pair replay, deletion-based 1-minimality, reward attribution, AST graph and source mapping
- 선행 작업: T-05; 우선순위 P1, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 independent replay + graph edges, no causal overclaim; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: independent replay + graph edges, no causal overclaim
- 실패 시: unminimized original retained; graph degradation explicit; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-07"></a>
### T-07 — patch synthesis/Pareto
- 요구사항: [FR-008](SPEC.md#fr-008--), [ALG-004](SPEC.md#alg-004--), [NFR-002](SPEC.md#nfr-002--)
- 목적/구현: patch synthesis/Pareto 계약 충족; template grammar, candidate AST diff, constrained mutation, replay/golden/search metrics, frontier
- 선행 작업: T-05 T-06; 우선순위 P0, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 brute force candidate oracle, known zero-gap preserve50 candidate, bounds; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: brute force candidate oracle, known zero-gap preserve50 candidate, bounds
- 실패 시: return no-safe-candidate/partial; never auto-apply; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-08"></a>
### T-08 — verification engine
- 요구사항: [FR-009](SPEC.md#fr-009--), [ALG-005](SPEC.md#alg-005--)
- 목적/구현: verification engine 계약 충족; fresh search, golden paths, prior exploit, invariants, PASS/FAIL/INCONCLUSIVE semantics
- 선행 작업: T-07; 우선순위 P0, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 normal damage, new exploit, timeout fail-closed tests; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: normal damage, new exploit, timeout fail-closed tests
- 실패 시: store failure evidence, patch fix or mark blocker; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-09"></a>
### T-09 — frontend shell / Rule Studio
- 요구사항: [FR-002](SPEC.md#fr-002--), [UI-001](SPEC.md#ui-001--)
- 목적/구현: frontend shell / Rule Studio 계약 충족; React TS layout, Monaco or accessible editor, synchronized forms, typed API, routes, validation
- 선행 작업: T-02 T-04; 우선순위 P1, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 Playwright form/YAML edit roundtrip; console check; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: Playwright form/YAML edit roundtrip; console check
- 실패 시: keep draft and explicit retry; no static mock; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-10"></a>
### T-10 — 자연어 초안·해석 비교
- 요구사항: [FR-003](SPEC.md#fr-003--), [FR-012](SPEC.md#fr-012--), [SEC-002](SPEC.md#sec-002--)
- 목적/구현: 자연어 초안·해석 비교 계약 충족; template parser, optional Ollama JSON adapter, ambiguity variants/source provenance, compare traces; no provider required
- 선행 작업: T-02 T-03 T-09; 우선순위 P1, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 five supported cases plus ambiguity, timeout and offline E2E; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: five supported cases plus ambiguity, timeout and offline E2E
- 실패 시: fallback manual form, reject malformed suggestions; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-11"></a>
### T-11 — Simulator / Hunter / Replay UI
- 요구사항: [FR-004](SPEC.md#fr-004--), [FR-005](SPEC.md#fr-005--), [FR-006](SPEC.md#fr-006--), [UI-001](SPEC.md#ui-001--)
- 목적/구현: Simulator / Hunter / Replay UI 계약 충족; real API integration, controls, results, progress/cancel, dual timelines, inspection
- 선행 작업: T-04 T-05 T-06 T-09; 우선순위 P1, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 browser full path fixture + failure/partial/cancel; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: browser full path fixture + failure/partial/cancel
- 실패 시: reproduce via API then UI state fix; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-12"></a>
### T-12 — Graph / Patch / Verify / History UI
- 요구사항: [FR-007](SPEC.md#fr-007--), [FR-008](SPEC.md#fr-008--), [FR-009](SPEC.md#fr-009--), [FR-010](SPEC.md#fr-010--), [UI-001](SPEC.md#ui-001--)
- 목적/구현: Graph / Patch / Verify / History UI 계약 충족; React Flow graph; patch frontier, side-by-side diff and collateral, verification and explicit version apply/restore
- 선행 작업: T-04 T-06 T-08 T-09; 우선순위 P1, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 browser patch→verify→apply→reload; stale/failed test; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: browser patch→verify→apply→reload; stale/failed test
- 실패 시: disable unsafe apply, preserve original; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-13"></a>
### T-13 — Dashboard / Report
- 요구사항: [FR-011](SPEC.md#fr-011--), [UI-001](SPEC.md#ui-001--)
- 목적/구현: Dashboard / Report 계약 충족; actual run summaries, report export, version/hash/bounds provenance
- 선행 작업: T-11 T-12; 우선순위 P1, 예상 난이도 M
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 export schema and UI cross-check, empty/error path; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: export schema and UI cross-check, empty/error path
- 실패 시: fix shared contract; no invented stats; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-14"></a>
### T-14 — QA / benchmark / security / UI polish
- 요구사항: [FR-013](SPEC.md#fr-013--), [UI-001](SPEC.md#ui-001--), [NFR-002](SPEC.md#nfr-002--), [NFR-003](SPEC.md#nfr-003--), [SEC-001](SPEC.md#sec-001--), [SEC-002](SPEC.md#sec-002--)
- 목적/구현: QA / benchmark / security / UI polish 계약 충족; three cases + adverse fixtures, independent review, 85% branch coverage, audit/secret scan, accessibility desktop, E2E, benchmark
- 선행 작업: T-10 T-13; 우선순위 P1, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 full CI commands and clean logs, manual browser screenshots, perf runs; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: full CI commands and clean logs, manual browser screenshots, perf runs
- 실패 시: fix severity by priority; rerun full regression; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-15"></a>
### T-15 — release/OSS documentation
- 요구사항: [NFR-001](SPEC.md#nfr-001--), [NFR-003](SPEC.md#nfr-003--), [SEC-002](SPEC.md#sec-002--)
- 목적/구현: release/OSS documentation 계약 충족; license + third-party notices, README verified commands/screenshots, clean clone smoke, commit-based ZIP and manifest
- 선행 작업: T-14; 우선순위 P1, 예상 난이도 M
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 extract zip smoke, license/source audit, release rubric gates; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: extract zip smoke, license/source audit, release rubric gates
- 실패 시: do not release; record unresolved blocker; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-16"></a>
### T-16 — Z3 adapter
- 요구사항: [ALG-006](SPEC.md#alg-006--)
- 목적/구현: Z3 adapter 계약 충족; encode supported transition subset; independent cross-check and optional optimization; preserve bounds
- 선행 작업: T-08; 우선순위 P2, 예상 난이도 H
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 oracle agreement, unknown handling, benchmark; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: oracle agreement, unknown handling, benchmark
- 실패 시: fallback to required reference engine, record optional status; 재현 기록→수정→회귀, 차단 시 상태 기록

<a id="t-17"></a>
### T-17 — CLI/CI extension
- 요구사항: [FR-014](SPEC.md#fr-014--)
- 목적/구현: CLI/CI extension 계약 충족; headless runner sharing same API-independent core; CI usage sample
- 선행 작업: T-13; 우선순위 P3, 예상 난이도 M
- 완료 조건: 위 구현 실제 코드 존재, 관련 SPEC 수용 기준 모두 충족 및 CLI/API parity and exit statuses; 증거를 PROGRESS/EVALUATION에 연결
- 테스트: CLI/API parity and exit statuses
- 실패 시: mark optional deferred; no downgrade of required tests; 재현 기록→수정→회귀, 차단 시 상태 기록

## 추적 매트릭스
| Requirement | Priority | Work items | Planned test/evidence |
|---|---|---|---|
| FR-001 | P0 | [T-04](PLAN.md#t-04) | API/SQLite round trip; tests/test_versions.py |
| FR-002 | P0 | [T-02](PLAN.md#t-02), [T-09](PLAN.md#t-09) | parser unit 및 Playwright studio |
| FR-003 | P1 | [T-10](PLAN.md#t-10) | tests/test_draft.py 및 studio E2E |
| FR-004 | P0 | [T-03](PLAN.md#t-03), [T-11](PLAN.md#t-11) | tests/test_engine.py 및 simulator E2E |
| FR-005 | P0 | [T-05](PLAN.md#t-05), [T-11](PLAN.md#t-11) | tests/test_search.py; 독립 exhaustive oracle |
| FR-006 | P0 | [T-06](PLAN.md#t-06), [T-11](PLAN.md#t-11) | tests/test_blame.py; replay E2E |
| FR-007 | P1 | [T-06](PLAN.md#t-06), [T-12](PLAN.md#t-12) | tests/test_graph.py 및 graph E2E |
| FR-008 | P0 | [T-07](PLAN.md#t-07), [T-12](PLAN.md#t-12) | tests/test_patch.py; patch E2E |
| FR-009 | P0 | [T-08](PLAN.md#t-08), [T-12](PLAN.md#t-12) | tests/test_verify.py 및 E2E |
| FR-010 | P1 | [T-04](PLAN.md#t-04), [T-12](PLAN.md#t-12) | tests/test_versions.py; history E2E |
| FR-011 | P1 | [T-13](PLAN.md#t-13) | tests/test_report.py 및 dashboard E2E |
| FR-012 | P1 | [T-10](PLAN.md#t-10) | tests/test_interpretations.py 및 studio E2E |
| FR-013 | P0 | [T-01](PLAN.md#t-01), [T-14](PLAN.md#t-14) | tests/test_examples.py 및 E2E |
| ALG-001 | P0 | [T-02](PLAN.md#t-02), [T-03](PLAN.md#t-03) | tests/test_dsl.py tests/test_engine.py |
| ALG-002 | P0 | [T-05](PLAN.md#t-05) | tests/test_search.py tests/test_search_oracle.py |
| ALG-003 | P1 | [T-06](PLAN.md#t-06) | tests/test_blame.py |
| ALG-004 | P0 | [T-07](PLAN.md#t-07) | tests/test_patch.py tests/test_pareto.py |
| ALG-005 | P0 | [T-08](PLAN.md#t-08) | tests/test_verify.py |
| UI-001 | P1 | [T-09](PLAN.md#t-09), [T-11](PLAN.md#t-11), [T-12](PLAN.md#t-12), [T-13](PLAN.md#t-13), [T-14](PLAN.md#t-14) | Playwright tests/e2e/workflow.spec.ts + screenshots |
| NFR-001 | P1 | [T-01](PLAN.md#t-01), [T-15](PLAN.md#t-15) | clean env log, CI |
| NFR-002 | P1 | [T-05](PLAN.md#t-05), [T-07](PLAN.md#t-07), [T-14](PLAN.md#t-14) | tests/test_limits.py; benchmark logs |
| NFR-003 | P1 | [T-14](PLAN.md#t-14), [T-15](PLAN.md#t-15) | CI, archive smoke, report |
| SEC-001 | P0 | [T-02](PLAN.md#t-02), [T-04](PLAN.md#t-04), [T-14](PLAN.md#t-14) | tests/test_security.py and dependency audit |
| SEC-002 | P1 | [T-10](PLAN.md#t-10), [T-14](PLAN.md#t-14), [T-15](PLAN.md#t-15) | license/audit report, tests/test_security.py |
| ALG-006 | P2 | [T-16](PLAN.md#t-16) | tests/test_solver.py |
| FR-014 | P3 | [T-17](PLAN.md#t-17) | tests/test_cli.py |
실제 코드 경로·테스트 케이스/커밋은 PROGRESS에서 업데이트, 검증 결과는 EVALUATION round에 추가. 테스트와 요구사항 연결이 없는 작업은 완료 불가.
## Quality commands (예정; T-01에서 생성 후 실제 실행 검증)
- `python -m venv .venv`; activate; `python -m pip install -e ".[dev]"` (root pyproject)
- `ruff check . && ruff format --check . && mypy backend/rulebreak`
- `pytest -q --cov=rulebreak --cov-branch --cov-report=term-missing`; core branch coverage≥85%, per-module 보고.
- `uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000`; API smoke health endpoint 또는 document actual endpoint.
- `cd frontend && npm ci && npm run lint && npm run typecheck && npm test -- --run && npm run build`
- `npx playwright install chromium && npx playwright test`; configure webServer to real backend/frontend; no network mocks for critical E2E.
- `npm audit` and `pip-audit` (actual exit and severity, no blind --force fixes); secret scan; inventory/license review.
- Benchmark script to create at T-14: 3 fixtures×5 runs, report runtime, state counts, cutoff, hardware; failure/cancel paths. Security malformed YAML and API cases.
- Clean checkout from exact release commit (no untracked files), execute README install/run/tests; `git archive --format=zip --output=rulebreaker-source.zip <verified-commit>` outside repo; unzip test and verify source/locks/README/LICENSE/NOTICE, no secret/local DB; record sha256 and commit in release report. Do not submit e-Class automatically. Public repo URL + source ZIP due 2026-12-06 23:59 KST.
Final: every mandatory requirement and required task VERIFIED; all hard gates in RUBRIC, A/B/C each≥90 with evidence; no unresolved Critical/High; README matches code; optional gaps explicit. Failure does not become success because time runs out.
## 실행 명령 확정 · 2026-12-04
- T-01/T-15의 재현 가능한 기본 설치는 README의 Python 3.11 + uv locked sync 및 Node 24 + npm ci 절차로 확정했다. editable 설치 단계에서 transitive 버전도 고정하기 위해 uv.lock을 사용한다.
- T-14 CI는 pytest coverage JSON의 실제 분기 수를 scripts/check_core_coverage.py로 검사한다. npm 생성기 하위 잠금 파일 설치 후 api:check로 OpenAPI의 실제 응답 계약을 확인한다. Ruff, mypy, ESLint, TypeScript, Vitest 및 Playwright gate는 원래 기준을 유지한다.
- 제출 ZIP의 커밋, 바이트 해시와 포함 파일은 scripts/audit_tree.py --ref COMMIT --zip ARCHIVE --release로 검사한다. 라이선스 미결정 상태에서 얻은 실패는 차단 조건으로 남긴다. 선택 기능 T-16 solver adapter 및 T-17 제품 CLI는 보류하며 별도 독립 Z3 비교는 제품 내장 기능으로 계산하지 않는다.

## 2026-12-04 · T-15 라이선스 관리 확정

소유자가 MIT와 Junsuk Lee(2026)를 지정했다. NFR-003, SEC-002, T-15는 전체 잠금 의존성·플랫폼 선택 항목, 빌드 도구, 복사/생성 코드, 데이터·에셋, 선택 모델의 원본 근거까지 추적한다. npm/Python SHA와 원문, 개별 검토 범위, 소스 ZIP·wheel·sdist·프런트엔드 정적 배포물의 실제 고지를 함께 확인한다. 기존 기능·점수 문턱과 T-16/T-17의 우선순위는 유지한다.

루트에서 `.venv/bin/python scripts/oss_inventory.py --check`, `npm run build --prefix frontend`, `uv build --out-dir <빈-출력-폴더>`, `.venv/bin/python scripts/check_license_artifacts.py --frontend frontend/dist --python-dist <출력-폴더>`를 실행한다. 커밋 후 `git archive`와 `scripts/audit_tree.py --ref HEAD --zip <ZIP> --release`로 원본 고지·메타데이터·소스 일치를 검사한다. 신규 조건/버전의 거부, 원본 고지 변경 및 누락의 음성 회귀는 tests/test_license_policy.py에서 유지한다.

## 보드게임 외부 검증 · 2026-12-04

추가 검증 흐름은 공식 국면 → 독립 재현 가능한 변이 → 변경 전 실행 → 개발군 교착·순환 개선 → 회귀 → 동결 엔진의 미사용 게임 평가 순으로 실행했다. 주평가 입력·정답·독립 실행기·원시 결과는 [벤치마크](benchmarks/README.md)에 보관한다. 다음 개발은 행동 후조건과 보상 없는 모델의 수정 검증을 대상으로 하며 새 최종용 자료가 필요하다.

## 보드게임 의미 검증 추가 작업

1. 고정 데이터 재현 및 새 게임 3종 이상 봉인.
2. P0 상태·전이·권한·종료 의도, 규칙 단독의 증거 한계, 자연어 원문과 실행 결과의 독립 대조.
3. P1 원인 위치, 반례 재생, 후보 생성 및 정상 행동·새 경고·진행 검사.
4. P2 Studio 전체 흐름의 실제 Chromium 검증 및 최종 게이트. 진행 상태와 재개 명령은 [반복 기록](ITERATIONS.md)에 둔다.

## 전환 전 V2의 구현 및 독립 검증 순서

고정 계약과 150건 재평가를 기반으로 V2 의미 검증·Studio·수정을 통합했다. 당시 계획의 다음 우선순위는 복합 결함의 근거별 원인 분리, 독립적인 정상 행동 보존 검증과 수정, 자유 서술의 의미 보존, 새로운 독립 평가자의 채점기 검토다. 각 반복에서 `.venv/bin/pytest -q`, V1 primary, V2의 new/legacy/prose, 프런트엔드 계약·빌드·브라우저 게이트를 다시 실행한다. 개발·검증 게이트 달성 이후에만 동결 제품을 새 독립 최종에 공급한다.

## 전환 전 V2의 구조화 작성 재개 계획 · 2026-12-04

1. ed42483 작업 사본과 미커밋 자료를 보존하고 Python, 프런트엔드, Chromium, 고정 V1/V2를 재측정한다. 최종 자료는 개발과 분리한다.
2. 독립 평가자가 UI 기능 목록과 작성·왕복·입력 오류 판정 조건을 고정한다. 제품은 공통 컴파일러·의미 검증·원인 추적·수정 보존과 폼·YAML 작성을 병행한다.
3. 초기 배치, 승패와 우선순위, 중첩 조건, 명시 의무, 재생, 보고서까지 실제 진입점에서 검증한다. 새 기능의 독립 시험과 기존 동아리·퀘스트·봉사 경로를 함께 실행한다.
4. 각 실패를 기록하고 수정한 제품으로 개발·검증 지표를 다시 측정한다. 개발 게이트 달성 후 고정 제품, 새 게임 최종 채점, 새 설치, Linux CI 및 배포 ZIP을 검사한다.

자연어 목표와 이전 계획은 기록으로 보존한다. 이 단계에서 사용한 필수 입력과 합격 기준은 이전 V2 계약에 보존되어 있다. [전환 전 V2 계약](GOAL_V2.md#previous-v2-release)

세부 과제는 재현 실패 → 관련 코드·테스트 → 구현 → 영향 범위 재검사 단위로 진행한다. UI, DSL 왕복, 상태 전이, 탐색, 수정 보존의 검사를 각각 해당 변경에 연결한다. 단계 통합과 안정 판정에는 전체 관련 회귀를 실행하고 봉인 최종 채점은 개발·검증 통과 이후에 실시한다. 원본 로그와 JSON을 저장하고 논의에는 실패 ID, 분모, 전후 차이와 다음 가설을 기록한다.
