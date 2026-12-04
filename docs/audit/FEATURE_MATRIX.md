# RuleBreak 기능 감사

2026-12-04 KST. 평가 대상은 로컬 기본 앱과 구조화 DSL v1이다. `codex/dev`의 시작점은 `c11a04d`, 최종 실행 기준은 `35d8005`다. 탐지·설명 엔진은 `ce93dcc`, 브라우저 제품은 `93f8205`에서 고정했다. 시작할 때 세 작업 트리가 모두 깨끗했다. `git merge-base --is-ancestor`로 탐지 `777a42e`와 설명 `445709a`가 현재 제품의 조상임을 확인했다. 두 개발 브랜치의 HEAD는 그대로 보존했다. [병합 이력 및 인계](../parallel/INTEGRATION.md)

PASS는 아래 범위의 실행 증거가 있는 기능이다. PARTIAL은 일부만 작동하는 기능, FAIL은 실행 실패, MISSING은 미구현, UNSUPPORTED는 제품 계약 밖의 기능이다. 판정 단위는 사용자가 실행할 수 있는 기능이다. 결함 모집단에서의 성공률과 원인 적중률은 [별도 실측](../../benchmarks/reports/pre-optimization-baseline.md)에 있다.

| 기능 | 판정 | 검증한 동작과 근거 |
|---|---|---|
| 프로젝트 생성·저장 | PASS | 빈 프로젝트와 예제에서 저장, SQLite 재시작 후 HEAD·원문·반례 재개. [재개 검사](../../scripts/audit_offline_api.py) |
| 실제 보드게임 예제 | PASS | Dashboard의 커넥트 포 국면에서 첫 수의 금색 행동을 재생. 독립 격자로 정상 승·패·무승부 대조. [보드게임 검사](BOARDGAME_TEST_REPORT.md) |
| 구조화 규칙 작성 UI | PASS | 빈 폼에서 상태, 행동·효과, 검증 의무, 종료식 작성. 자동검증이 돌아와도 편집 중인 피연산자를 보존. [작성 흐름](../../frontend/tests/e2e/audit-session.spec.ts) · [편집 경쟁 회귀](../../frontend/tests/e2e/validation-draft.spec.ts) |
| YAML 편집 | PASS | 원인 위치에서 식을 직접 수정하고 저장 전 편집본을 재분석. 잘못된 원문과 진단 확인. [Studio](../../frontend/tests/e2e/studio.spec.ts) |
| YAML 가져오기·내보내기 | PASS | 파일을 불러와 폼에서 변경하고 내보낸 원문 및 실행 의미 확인. [입력 검사](../../frontend/tests/e2e/authoring-input.spec.ts) |
| UI↔YAML 동기화 | PASS | 4개 내장 모델의 이름·구조 편집 8건에서 컴파일 해시와 타입 포함 AST 일치. 고급 필드·주석 보존 및 초기값·승패·역할·전이 왕복. [왕복 검사](../../scripts/check_form_roundtrip.py) · [메타데이터 회귀](../../frontend/tests/e2e/structured-metadata.spec.ts) |
| 규칙서 미리보기 | PASS | 폼에서 작성한 효과가 규칙서에 나타나며 같은 식을 시뮬레이터로 실행. [브라우저 검사](../../frontend/tests/e2e/audit-session.spec.ts) |
| 공통 DSL·실행 모델 | PASS | 양 편집 경로가 같은 컴파일러를 사용하며 모든 효과가 직전 상태를 참조. [독립 전이 검산](../../tests/test_engine_oracle.py) |
| 규칙 유효성 검사 | PASS | 잘못된 YAML·미선언 변수·불리언 자리에 정수 입력을 거부하고 이전 판본 유지. 합법적인 문법으로 작성한 결함 모델은 저장·실행. [API 회귀](../../tests/regression/test_official_game_audit.py) |
| 게임 시뮬레이터 | PASS | 자원 이동, 허용·거부, 여러 플레이어의 공유 상태, 종료 후 거부를 확인. [보드게임 검사](BOARDGAME_TEST_REPORT.md) |
| 규칙 단독 A | PASS | 모델 내부 의무 위반을 찾고, 의도가 없는 상태와 탐색 중단을 구분. [20종 수용 검사](../../tests/detection/test_acceptance.py) |
| 설계 의도 B | PASS | 외부에서 제공한 조건으로 동작열을 찾고 주체·권한·기한·최초 위반을 독립 대조. [독립 검사](../../tests/detection/test_finding_oracle.py) |
| 정상 기준 C | PASS | UNO의 같은 두 수에서 손패 7장과 5장의 차이를 재현. 명시적으로 허용한 표기 차이에서는 확정 경고 0건. [판본 비교](../../tests/regression/test_official_game_audit.py) |
| 논리적 허점 탐지 | PASS | 20종 각각에 결함·정상·경계·허용 예외·다중 규칙 조합 입력. 그래프 성질은 완결성까지 검산. [유형별 판정과 조건](../parallel/detection/SEMANTICS.md) |
| 발생 조건 설명 | PASS | 상태·주체·대상·관측값·위반 시점과 범위를 표시. 진단 키와 같은 이름의 게임 변수도 구분. [관측 회귀](../../tests/detection/test_observation_collisions.py) |
| 원인·관련 규칙 추적 | PASS | 직접 원인 후보·관련 규칙·의도 위치를 표시하고 해당 원문으로 이동. 원인을 특정하지 못한 행도 보존. [위치별 실측](../evidence/functional-audit/observations.json) |
| 규칙 의존성 그래프 | PASS | 실행 증거와 연결된 선행 행동 및 상태 읽기·쓰기, 저장 판본의 누적값·승패·검증 의무·대상 필터와 YAML 좌표를 대조. [그래프 API](../../tests/test_graph.py) · [Studio 그래프](../../frontend/tests/unit/explanation/evidence.test.ts) |
| 반례 생성·재생 | PASS | 실제 API에 전체 증인 또는 영수증을 보내 검산. 독립 상태표로 행동열·프레임·목표 결함 및 그래프 폐쇄 대조. [재생 결과](FUNCTIONAL_TEST_REPORT.md) |
| 규칙 버전 관리 | PASS | 새 판본, 부모 연결, 비교·복원, 동시 저장 충돌 및 잘못된 편집의 원본 보존 확인. [저장 회귀](../../tests/test_versions.py) · [판본 브라우저](../../frontend/tests/e2e/review.spec.ts) |
| 분석 보고서 생성·내보내기 | PASS | 실제 의미 검증 JSON·Markdown, 저장 실행 보고서, 새 판본 해시와 원문 대조. [의미 보고서](../../frontend/tests/e2e/semantic-report.spec.ts) · [저장 실행](../../tests/test_report.py) |

## 제외 기능과 과거 기록

자연어 변환, LLM, Ollama, 외부 AI API, 자동 수정 방향·후보 생성, 자동 패치, Patch Lab, 수정 후보 검증은 UNSUPPORTED다. 기본 UI에서 새 작업을 시작할 메뉴가 없고 기본 OpenAPI에서 과거 생성·적용 POST 7개가 제외됐다. 새 프로세스에서 기본 앱을 로드하고 OpenAPI를 생성했을 때 초안·패치 패키지 로드가 0개였다. 과거 실행의 읽기 전용 보고서와 명시적으로 호출하는 역사 재현 팩터리는 회귀 대상이다. [제품 경계 API](../../tests/test_product_api_scope.py) · [화면 경계](../../frontend/tests/e2e/product-scope.spec.ts)
