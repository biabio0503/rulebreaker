# API 연결과 증거의 출처

모든 제품 요청은 같은 출처의 `/api/v1`을 사용한다. 생성된 OpenAPI 타입과 AJV 응답 검사를 그대로 거친다. 잘못된 응답, 컴파일 오류, 연결 실패에는 오류 메시지와 가능한 필드/행을 표시한다. [스키마 동기화 실행](logs/api-contract.txt) · [API·CLI·오라클 시험](logs/api-cli-oracle.txt)

| 화면 | 요청과 입력 | 사용한 응답과 실패 처리 | 검증 |
|---|---|---|---|
| Welcome·예제·프로젝트 | GET /projects, /examples, POST /projects에 name과 source 또는 example_id | 실제 프로젝트 ID와 head. 모델/의도 실패 후 재선택, API 연결 재시도 | workspace-welcome, 시나리오 A·F·I |
| 편집·저장 | POST /validate {source}, POST /projects/{id}/revisions {source,parent_id,goldens}, GET /projects/{id}, /revisions/{id} | 정규화 AST·span·source와 불변 판본. 구문/타입 오류의 원문 보존, 409에서 최신 head와 양쪽 원문·보호 수순 확인 후 저장 | workspace-authoring, C·H |
| 독립 의도 | POST /semantic/intent-file {source,intent_source} | 적용 가능한 properties·include_rule_checks. 오류가 있는 의도 YAML은 편집기에 남는다 | B, 잘못된 계약 |
| 분석 실행 | POST /semantic/result?include_violation_step=true&explanation_version=2 에 {source,contract} | AnalysisPacket의 status, reason, search_extent, states, transitions, findings, witness별 certainty와 observed. 중단/취소 시 이전 성공 보존 | A·E·F·G·I·J, workspace-request-order |
| 재생·상태 검사 | packet의 candidate.initial, witness.moves/trace, 동일 지문의 finding_details. POST /semantic/replay에 input, candidate_hash, receipt | 단계별 before/after 및 관측 근거. 검산 성공은 matched로 표시. 저장 원문·모델 해시가 모두 같은 판본만 필요 시 POST /simulate로 부가 실행 근거를 보충한다 | D, 96수 경계 시험, [재시작 후 독립 재생](logs/offline-api.json) |
| 원인·커버리지 | POST /semantic/causes에 input,candidate_hash,witness,goldens. packet.analysis.contract_coverage | 후보, 보호 근거·검산 범위와 계약별 검사/위반/공허. 제안은 /semantic/contracts/review → 명시 승인 /semantic/contracts/adopt → 실행으로 연결 | A·E, contract-review·cause-analysis 회귀 |
| 정적 규칙 그래프 | GET /revisions/{id}/graph | GraphDTO.nodes/edges/path/line/column/truncated. 오류 재시도, 다른 원문에 과거 좌표를 적용하는 동작 차단 | D, graph-evidence, 경계 시험 |
| 추가 분석·저장 도구 | /semantic/liveness, /semantic/resources, /board/analyze, /board/finish, 기존 /simulate 및 저장 작업·판본·보고서 경로 | 각 서비스 고유 결과, 예산 한계·오류·저장 작업의 실제 상태. 의미 분석 대기 취소와 저장 작업 취소를 구분 | 기존 E2E와 Python 전체 회귀 |

화면의 최초 분석에 과거 결과 캡처를 입력하는 경로는 없다. 브라우저 테스트의 응답 지연·연결 차단은 테스트 코드 안에서만 적용했다. 공개 패킷 324개를 재생성해 공식 원시 판정과 대조했고, 이전 Studio·Markdown의 표현도 검사했다. 새 워크스페이스의 실제 화면은 브라우저 시나리오로 별도 검증했다. [공개 패킷 대조](logs/public-parity.json) · [기존 표시 회귀](logs/public-display.json)
