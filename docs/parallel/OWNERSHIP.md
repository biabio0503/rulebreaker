# 병렬 작업의 파일 소유권

경로는 저장소 루트 기준이다. 두 세션은 `parallel-base-v1`에서 시작하며 각자 자기 worktree에서 커밋한다. 아래에 없는 기존 파일은 통합 담당자가 조율한다. 읽기·테스트 실행은 양쪽에서 가능하다.

## 3단계 · codex/detection

| 수정할 경로 | 담당 영역 |
|---|---|
| `backend/rulebreak/dsl/**`, `engine/**`, `search/**`, `verify/**` (모두 `backend/rulebreak/` 아래) | 실행 모델·전이, 검증 조건, 탐색·종료, 원시 반례와 그래프 증명. `verify/semantic_causes.py`는 기존 증거 해시에 들어가는 직접 쓰기 위치, `verify/semantic_graph.py`는 실행 그래프 증명이다. |
| `backend/rulebreak/blame/invariant.py` | 검증 엔진이 직접 호출하는 원시 불변식 출처. 기존 witness 재생을 검사한다. |
| `backend/rulebreak/api/{analysis,board,semantic,wire,models,main,reports}.py`, `backend/rulebreak/api/detection_*.py`, `backend/rulebreak/report/contract.py`, `backend/rulebreak/worker/**` | 공통 HTTP API·DTO·진입점, 보고서 wire 모델, 탐색 예산·실행 상태. API 파일에 있는 기존 재생 어댑터도 한 소유자가 수정한다. |
| `frontend/scripts/contracts/**`, `frontend/src/api/**` | 공통 클라이언트, OpenAPI 기반 TS 타입과 런타임 스키마. 변경은 백엔드 모델에서 시작해 생성물을 함께 커밋한다. |
| `docs/parallel/{CONTRACT.md,analysis-result.v1.schema.json,fixtures/**}` 및 후속 버전 스키마·fixture, `tests/test_parallel_contract.py`, `frontend/tests/unit/parallel-contract.test.ts` | 계약·생산자 예제·호환성 테스트. 과거 증거와 영수증이 새 구현에서도 재생되는지 확인한다. |
| `tests/test_{engine*,search*,dsl,expressions,schema,compiler_review,analysis_api,semantic_api,semantic_v2,semantic_v2_boundaries,semantic_independent_causes,semantic_progress_evidence}.py`, `tests/regression/{test_progress_oracle,test_hunt_endpoint_bounds}.py`, 새 `tests/detection/**` | 탐지·검증·전이 오라클. 기존 독립 원인 실패 테스트의 요구 조건과 짧은 탐색의 기본 동작을 함께 인수한다. |
| 새 `docs/parallel/detection/**` | 설계 결정, 테스트 결과, 변경 요청에 대한 판정과 관련 커밋. |

## 4단계 · codex/explanation

| 수정할 경로 | 담당 영역 |
|---|---|
| `backend/rulebreak/blame/replay.py`, 새 `backend/rulebreak/explanation/**`, `backend/rulebreak/graph/**`, `backend/rulebreak/report/export.py` | 생산된 증거로 원인·발생 조건·재생·읽기/쓰기 의존성 그래프·보고서를 구성한다. 검증 조건의 참거짓과 실행 효과는 3단계의 데이터를 사용한다. |
| `frontend/src/components/{Trace,FindingReplay}.tsx`, 새 `frontend/src/components/explanation/**` | 원시 프레임의 제시, 주체·대상·전후 값, 생략된 확장 필드의 표시. |
| `frontend/src/screens/{SemanticPanel,Hunter,Replay,ReviewGraph,ReportScreen}.tsx`, `frontend/src/screens/{report,review}.css`, 새 `frontend/src/screens/explanation/**`, `frontend/src/download.ts` | 분석과 재생을 연결하는 결과 화면과 내보내기. 입력과 결과가 같은 파일에 있는 SemanticPanel·Hunter도 4단계 단독 소유다. 입력 DTO와 요청 의미를 유지한다. |
| `tests/test_{blame,board_blame,graph,report}.py`, 새 `tests/explanation/**`, `frontend/tests/unit/explanation/**`, `frontend/tests/e2e/{semantic-report,report,review}.spec.ts`, 새 `frontend/tests/e2e/explanation/**` | 소비자 회귀, 누락 정보 표시, 영수증 재생, YAML 이동, 보고서·그래프 표시. 공통 fixture를 읽고 화면 기대값은 별도 테스트에 둔다. |
| `docs/parallel/CHANGE_REQUESTS.md`, 새 `docs/parallel/explanation/**` | 부족한 증거, 기대 의미와 재현 사례를 기록한다. 3단계의 판정과 병합 커밋을 연결한다. |

4단계는 공통 API/스키마·생성 타입·실행 모델·원시 fixture에 직접 패치를 넣지 않는다. 새로운 필드·판정·확실성·증명 자료가 필요하면 요청 문서에 기록한다. 해당 값이 필수인 화면은 미제공 상태를 처리하고, 나머지 화면은 v1 fixture로 계속 개발할 수 있다. [요청 양식](CHANGE_REQUESTS.md)

## 통합 · codex/dev

- `docs/parallel/{OWNERSHIP,INTEGRATION}.md`, `PROGRESS.md`, `EVALUATION.md`, `PLAN.md`, `SPEC.md`, 루트 설정·잠금 파일, CI, 패키지·라이선스와 저장소 공통 기록은 통합 담당자가 관리한다. 각 브랜치의 결정과 검증 기록을 통합 문서에 반영한다.
- `backend/rulebreak/storage/**`, 2단계 작성 경로(`frontend/src/formYaml.ts`, `screens/Studio.tsx`, 폼·설정·편집기 등), `frontend/src/{App.tsx,workspace.ts,style.css}`, 공용 테스트 설정·기존 복합 E2E는 통합 담당자가 연결한다. 기존 보관·벤치마크 결과와 봉인 평가는 이번 작업에서 사용하지 않는다.
- `git diff --name-only parallel-base-v1...<branch>`로 수정 범위를 확인한다. 두 담당자가 같은 기존 경로를 필요로 하면 통합 담당자가 먼저 이 문서에 단일 작성자를 지정한다. 새 API·모델 필드의 정의와 의미 변경 권한은 3단계에 속한다.
