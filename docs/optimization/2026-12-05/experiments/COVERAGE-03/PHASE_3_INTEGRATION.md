# Phase 3 통합 보고서

최종 작업 브랜치는 `feature/phase3-design-contract-coverage`, 작업 트리는 `rulebreaker-phase3`다. 분기점은 Phase 0 사전등록 완료 커밋 `66bf2c8c2a54f101378dbff5e91e674c2dc3b609`이다. 그 직전 `48b28c4`가 합성 자료를 동결했고, 이전 `958d1fe`는 공개 기준선 보고서다. 최초 임시 작업은 진행 중인 Phase 1의 `d4e9275`를 출발점으로 삼았다. 분기점을 확인한 뒤 Phase 0에서 새 작업 트리를 만들고 Phase 3에서 작성한 변경만 옮겼다. Phase 1의 원인 실험 커밋은 최종 브랜치 이력에 포함되지 않는다.

## 모듈 간 인터페이스

| 접점 | 정보 흐름과 병합 시 확인할 내용 |
|---|---|
| graph/dependencies.py → graph/contract_coverage.py | 표시 그래프와 AST 참조 추출을 공유한다. 커버리지의 행동별 소스·쓰기 인덱스는 표시 그래프의 노드 절단과 독립적으로 생성한다. |
| verify/semantic_checks.py → verify/coverage_monitor.py | 원래 검사가 실행되는 위치에서 같은 주체·범위의 기회, 전건, 면제 후 적용, 실제 검사, 위반, 실행·검사된 행동과 필드를 집계한다. 승인 간선·상태 접수 단위이며 실제 호출 횟수에는 동일 상태로의 재방문도 포함한다. |
| verify/semantic_v2.py, witness_timing.py | B의 실제 BFS에만 관측기를 연결한다. 최초 위반 시점을 위한 재생, 경로 복원과 과거 영수증에는 방문을 다시 더하지 않는다. Phase 1 통합 시 `_Machine.attach`와 원인 수집 방식은 Phase 1이 소유하고 이 단계의 카운터는 실제 BFS에서만 증가해야 한다. |
| verify/contract_coverage.py, coverage_types.py, semantic_types.py | 기존 결과에 선택적 `contract_coverage`를 추가한다. 검색 범위와 종료 사유, 의무별 관측으로 공허와 미확정 및 위반을 구별한다. 검증된 영역은 그 조건에서 한 번 이상 검사한 선언 행동·변수의 집합이다. 계약 후보를 생성하거나 적용하는 기능은 없다. |
| api/detection_result.py, CLI | Studio v2 및 semantic/analyze, 파일 CLI는 같은 보고서를 사용한다. v1 설명 패킷의 기존 바이트와 영수증 해시는 보존한다. |
| frontend/src/components/explanation, frontend/src/api | AnalysisResults.tsx와 report.ts의 결과 표시·Markdown 구간은 다른 단계 설명 UI와 겹칠 수 있다. 각 섹션을 보존하고 최종 통합 API에서 `npm run api:generate`로 contracts.d.ts 및 schemas.json을 함께 재생성한다. |
| 프로젝트 관리 문서 | 실험과 원시 자료는 이 디렉터리에 둔다. 공통 관리 문서에는 Phase 3을 찾기 위한 링크와 실측 결과만 추가한다. |

## 후속 통합 검증

다른 단계에서 중요하다고 판정한 행동·표적에는 이름·주체·필드를 명시한 별도 소비 인터페이스가 필요하다. 이 버전은 주어진 계약과 같은 실행의 근거만 사용한다. 정적 중복·충돌은 제한된 AST 패턴과 겹치는 범위를 기준으로 표시한 후보이며 임의의 두 수식에 대한 논리적 동치를 결정하지 않는다.

통합 후 개발 전수표, 기존 영수증, 전체 공식 506회와 두 화면 폭 결과를 다시 확인한다. 병렬 개발 환경에서 수집한 시간·RSS는 잠정치다. 최종 통합 커밋에서는 다른 세션의 측정과 겹치지 않는 시간에 단일 worker로 비용을 재측정한다. 커버리지 결과는 별도 계약을 추가하는 E2나 공식 탐지율에 가산하지 않는다.

## 통합 담당자가 확인할 파일

`dsl/expressions.py::ObservedValues`는 기존 전이 엔진의 읽기 추적 딕셔너리를 공유 위치로 옮긴 것이다. `engine/transitions.py`의 기존 호출도 이 클래스에 연결했다. 중첩 논리식에서 평가되지 않은 변수를 검사한 것으로 표시하는 오류를 고치는 데 필요했다. 효과의 원자적 실행과 원인 추적에 사용하던 스냅숏 계약을 보존했다. `Checks.observe_search()`는 실제 B 탐색에서 한 번 호출한다. `DutyObservations`는 실행 중에만 갱신되고 `build_contract_coverage`가 반환 시 직렬화 가능한 보고서를 만든다.

실제 동시 변경이 관측된 파일은 `AnalysisResults.tsx`, `report.ts`, `contracts.d.ts`, `schemas.json`이다. `api/semantic.py`의 `SemanticReport`는 `SemanticResult`를 상속하므로 Phase 3 필드는 재선언 없이 전달된다. 새 소비자는 의무 ID를 키로 조회하고 구형 패킷에 필드가 없는 경우를 허용해야 한다. Phase 1의 원인 집합, Phase 2의 대칭 행동 추론 및 그 점수를 전제로 삼는 호출은 없다. 신규 의무를 받아들이는 결정은 별도 단계에 속한다.

[실측 결과와 재현 명령](RESULTS.md) · [검증한 제품 트리](logs/product-tree-audit.json) · [506행 비교](metrics/preservation.json)

선행 단계와 동시 검증할 때 브라우저 회귀는 이 폴더의 `browser.config.ts`로 허용된 프런트엔드 루프백 포트 5173과 API 전용 포트 8233을 사용한다. 4173/8011에서 실행되던 다른 작업 트리의 프로세스는 그대로 사용하도록 두었다. 전용 임시 DB 경로와 단일 Playwright worker를 지정한다.
