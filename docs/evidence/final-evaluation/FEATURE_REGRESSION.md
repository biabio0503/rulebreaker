# 고정 제품 기능 재검증

제품 커밋 `a4ac8d7f28d00566e03443802a9d51fb36c392ad`을 분리한 로컬 복제본에서 검사했다. 기준 감사와 같은 20개 기능이 실행 검사를 통과했다. 모듈 전체의 통과 수가 여러 기능을 함께 입증하며, 중복 집계할 수 없다.

| 기준 감사 기능 | 판정 | 이번 실행에서 확인한 동작 | Python 및 두 해상도 Chromium 회귀(파일별 통과 수) |
|---|---|---|---|
| 프로젝트 생성·저장 | PASS | 새 프로젝트 저장 및 SQLite 재시작 후 판본·증인 보존 | test_versions (7), custom-project.spec.ts (2) |
| 실제 보드게임 예제 | PASS | 커넥트 포의 실제 수·차례 및 오델로 후반 국면 | test_connect_four_endgame (1), boardgames.spec.ts (4) |
| 구조화 규칙 작성 UI | PASS | 폼 편집과 비동기 검증 후 값 보존 | test_structured_authoring (15), validation-draft.spec.ts (2) |
| YAML 편집 | PASS | 폼·원문 왕복과 유효 판본 저장 | test_structured_authoring (15), studio.spec.ts (2) |
| YAML 가져오기·내보내기 | PASS | YAML 파일 왕복에서 고급 필드·실행 의미 보존 | test_structured_authoring (15), authoring-input.spec.ts (4) |
| UI↔YAML 동기화 | PASS | 편집 8건의 타입 포함 AST·컴파일 해시 대조 | test_structured_authoring (15), structured-metadata.spec.ts (2) |
| 규칙서 미리보기 | PASS | 규칙서 미리보기에서 작성한 효과 확인 후 실행 | test_structured_authoring (15), audit-session.spec.ts (2) |
| 공통 DSL·실행 모델 | PASS | 독립 전이기 및 작성된 님의 선택별 전이 대조 | test_engine_oracle (4), structured-nim.spec.ts (2) |
| 규칙 유효성 검사 | PASS | 구문·참조·타입 오류의 원문 보존과 저장 방지 | test_official_game_audit (11), authoring-input.spec.ts (4) |
| 게임 시뮬레이터 | PASS | 보드게임의 허용과 거부·종료 상태 | test_official_game_audit (11), boardgames.spec.ts (4) |
| 규칙 단독 A | PASS | 내장 의무 위반 재생과 편집 후 재검증 | test_acceptance (60), audit-session.spec.ts (2) |
| 설계 의도 B | PASS | 독립 의도 조건의 관측값·주체·시점 | test_finding_oracle (100), semantic-v2.spec.ts (2) |
| 정상 기준 C | PASS | 두 판본의 같은 수와 명시적 허용 차이 | test_official_game_audit (11), semantic-v2.spec.ts (2) |
| 논리적 허점 탐지 | PASS | 20종 결함과 정상·경계 및 복합 입력 | test_acceptance (60), semantic-v2.spec.ts (2) |
| 발생 조건 설명 | PASS | 발생 조건의 실제 값과 최초 위반 단계 표시 | test_observation_collisions (4), live-engine.spec.ts (52) |
| 원인·관련 규칙 추적 | PASS | 원인 후보의 치환과 해당 작성 위치 선택 | test_witness_attribution (14), live-engine.spec.ts (52) |
| 규칙 의존성 그래프 | PASS | 읽기·쓰기·실행 그래프와 원문 이동 | test_graph (4), audit-session.spec.ts (2) |
| 반례 생성·재생 | PASS | 독립 전이표와 실제 API 영수증 재생 | test_finding_oracle (100), audit-session.spec.ts (2) |
| 규칙 버전 관리 | PASS | 판본 생성·부모 연결·비교·복원·충돌 거부 | test_versions (7), review.spec.ts (4) |
| 분석 보고서 생성·내보내기 | PASS | 실제 의미 검증 결과 및 저장 보고서 내보내기 | test_report (3), semantic-report.spec.ts (2) |

Python 테스트별 결과는 [JUnit XML](python-junit.xml)에, Playwright 시나리오 및 두 해상도 결과는 [오프라인 Chromium 로그](offline-chromium.log)에 있다. [폼·YAML 지문 8건](form-roundtrip.json), [공개 Studio 결과·접두부 대조](studio-parity.json), [화면·Markdown 설명 대조](frontend-render.json), [API 재시작 및 실제 영수증 재생](offline-api.log), [로컬 자원 검사](runtime-resource-source.json).
