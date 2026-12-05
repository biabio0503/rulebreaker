# Phase 12 프론트엔드 구현 순서

대상은 현재 React/TypeScript/Vite 클라이언트다. Phase 11 HTML은 화면과 상호작용의 검토 기준으로 사용한다. 제품에서는 기존 AST 편집기, API transport와 런타임 응답 검증, 판본 저장과 증거 재생 로직을 재사용한다.

| 순서 | 변경 지점 | 첫 통합 산출물 | 통과 조건 |
|---|---|---|---|
| 0. 계약 동결 | frontend/src/api/{client.ts,contracts.d.ts,schemas.json,transport.ts}, frontend/src/workspace.ts의 실제 타입 점검 | OpenAPI를 소스로 공통 snapshot/selection/commands와 분류 표 확정 | Phase 10 패킷, 공허·partial·옛 replay 영수증을 fixture로 읽음. API 생성물 동기화 |
| 1. 공통 기반 | App.tsx·workspace.ts, 신규 workspace/{shell,state,ui}, style.css에서 토큰 연결 | 툴바·활동 표시줄·좌우 패널·하단 디버그·상태바, 레이아웃과 요청 버전 관리 | 빈 프로젝트·불러오는 중·연결 실패·키보드 포커스·낮은 폭. 탭 간 초안/이전 결과 유지 |
| 2A. 작성 | screens/{Studio,RuleForm,YamlEditor,PropertyEditor,SemanticInputs}.tsx, formYaml.ts 재사용 | 원문/폼·설계 의도·설정·저장, Explorer 탐색 | 의도 파일 분리, 주석/고급식/유효 모델 보존, 저장 409, 파일 불러오기·되돌리기 |
| 2B. 결과 | screens/SemanticPanel.tsx, components/explanation/, FindingReplay.tsx 재사용 | 결과 분류, 원인 후보, 커버리지·승인, 단계별 증거, 정적/발견 그래프, 이전 비교 | 모델·계약 불일치 재생 차단, 부분 탐색+발견 공존, 환불 재검증이 전체 PASS로 승격되지 않음 |
| 2C. 시작 | screens/Dashboard.tsx, 신규 workspace/onboarding/ | 예제와 실제 저장 프로젝트, 도움말·시연 경로 | 실카탈로그 4종, 합성 예제 출처/모델 조건 표시. Phase 13 행사 패키지 없이도 열리는 경로 |
| 3. 도구 연결 | screens/{Simulator,Hunter,Replay,ReviewGraph,ReviewHistory,ReportScreen,LivenessAnalysis,ResourceAnalysis,ContractReviewPanel}.tsx | 기존 URL에서 대응 작업 선택, 증거·그래프·저장 범위 유지 | 저장 보상 run 서버 취소/부분·보고서, 활성/자원·구 판본 복원·제안 승인 직접 조작 |
| 4. 통합·수용 | frontend/tests/unit, frontend/tests/e2e, 실제 로컬 API | 실제 엔진 결과를 사용하는 응답/오류·수정/재검증 검증 | 두 데스크톱 폭, 좁은 화면, 여섯 과제, 이전 76개 시나리오×2 보존·동등 검사 |
| 5. 인계 | 화면별 실증·OpenAPI 타입 검사·회귀 원장 | Phase 13에서 추가할 예제에 필요한 원문/별도 의도/보호 수순/출처 목록 | 기존 예제 및 행사 평가 입력 파일의 해시 보존 |

## 제품 데이터 연결

- 의미 분석은 기존 `POST /semantic/result` 응답을 사용한다. 업로드·재생·승인·보상 작업은 고유 호출로 유지한다. Phase 11 설계를 위해 변경해야 하는 서버 인터페이스는 확인되지 않았다. 실행 시간·서버 취소·백그라운드 A/B 영구 저장을 새 제품 요구로 추가하지 않는다.
- 기존 컴포넌트의 API 호출과 결과 선택을 한꺼번에 교체하지 않는다. 먼저 공통 어댑터를 실제 Studio 결과에 연결한 뒤 같은 응답을 새 Inspector로 읽는다. 파일을 옮길 때 기존 호출자와 옛 경로를 단계별로 검증한다.
- A/B 결과 보존의 최소 범위는 프로젝트 편집 세션과 파일 내보내기다. 서버 영구 저장이 필요해지면 v1 패킷·판본·데이터 마이그레이션과 비용을 별도 검토해야 한다.
- 원문 좌표는 실제 spans로 가져온다. 계약 편집에서 지원하지 않는 kind는 전체 원문 편집으로 연결한다. 성능을 이유로 유효하지 않은 데이터를 마지막 정상 분석에 대신 넣지 않는다.

## 실행 순서와 게이트

저장소 루트에서 기존 설치 지침으로 로컬 API와 frontend를 실행한다. 공통 계약 통합 직후 `npm --prefix frontend run api:check`, `npm --prefix frontend run typecheck`, `npm --prefix frontend test -- --run`을 실행한다. 화면 통합 후 `npm --prefix frontend run lint`, `npm --prefix frontend run format:check`, `npm --prefix frontend run build`, `npm --prefix frontend run e2e`를 실행한다. 의존성·패키지·API 변경이 생기면 기존 저장소 검증 절차와 공개 고지를 다시 적용한다.

1. 행사 환불에서 지문이 같은 증인 재생, 세 번째 수의 잔액, 수동 변경 및 동일 조건 재검증을 실제 API로 확인한다.
2. VIP는 정상 초대 행동과 충분한 계약 적용을, 커넥트 포는 잘못 허용된 첫 수와 저장 판본 시뮬레이션을 확인한다.
3. 모든 모드에서 공허/미완료/시간·상태 제한, 원문 오류, 네트워크 단절, 중복 요청, 응답 순서 역전과 409 보존을 시험한다.
4. 전환 후 과거 저장 프로젝트, 영수증 전용 재생, 빈 run·보고서, 진단 좌표와 원문 왕복이 동작해야 한다. 새 화면 수를 늘리는 것으로 회귀 검사를 대체하지 않는다.
