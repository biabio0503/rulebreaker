# Phase 4–6 인수인계

공통 제품 기준은 `b307b887888289d9ab9362a57ac18e11200e1801`이다. 각 담당자는 이 SHA에서 독립 worktree를 분기한다. 통합 안전성, 공식 B 성능 게이트 및 봉인 상태의 판정은 [통합 결정](INTEGRATION_DECISION.md)에 기록했다.

## 입력에서 출력까지

1. `rulebreak.dsl.compiler.compile_model(source)`로 구문과 타입을 검사한다. `Compiled.expressions[DSL 경로]`의 `Expr`에서 연산, 자식과 참조를 조회한다. `Compiled.model`은 편집 가능한 독립 사본을 만들므로 반복문에서는 모델 사본을 한 번 받아 쓴다. 외부 의무는 `PropertyBinder`로 바인딩해 전후 상태, 행위자, 인자 범위를 보존한다.
2. 정적 읽기/쓰기 표시는 `rulebreak.graph.dependencies.build_graph`를 쓴다. 표시 그래프에는 노드 상한이 있다. 전체 미검증 영역은 `graph.contract_coverage.static_coverage(engine, duties)`를 사용한다. 행동·변수별 간접 쓰기의 전체 인덱스를 생성하고 컴파일된 표현식을 읽는다. 실제 원인 추적은 주체·수순·발화한 효과를 아는 `verify.cause_slice.trace_sources`에 맡긴다.
3. `verify.symmetry.symmetry_families(compiled)`는 가족 후보 ID를 돌려준다. `hypotheses(compiled, strategy, used_ids)`에서 `mapping`과 target/peer, 조건·위치가 결합된다. 변수 치환은 타입·범위·파라미터 역할 및 일대일 대응이 성립해야 한다. 관측기는 같은 도달 상태·행위자에서 형제 수를 실제로 실행한다. `result.symmetry.observations`는 표현식 검사 횟수다.
4. `verify_semantic(compiled, SemanticRequest(...))`로 A/B를 실행한다. 명시 상태·이력 슬롯을 포함한 결합 키와 한도를 보존한다. B의 `contract_coverage`는 한 번의 live 탐색에서 누적된 기회·적용·검사·위반과 정적 범위를 결합한다. 동일 증인의 재생·반사실 실행·대칭성 검사에서 기존 카운터를 다시 사용하면 중복 집계된다. B에서 추론도 요청하면 `symmetry.contract_status`로 주 탐색의 계약 판정을 확인할 수 있다.
5. `analyze_causes(compiled, request, witness, goldens)`는 검산된 증인과 보호 시나리오에 귀속된다. `candidates`, `minimal_sets`, `interventions`, `complete`를 함께 읽는다. 동료 행동 가정의 관측에는 지목한 위치와 최초 수가 있으며 숨은 설계 의도의 최소 개입 증명은 없다. 보관한 결과를 다시 열 때 의무 ID, 판본 지문, 증인 해시, 행위자, 최초 위반 시점을 함께 확인한다.
6. V2 API 패킷은 `/api/v1/semantic/result?explanation_version=2`, 상세는 `/causes`, 재생은 `/replay`를 사용한다(뒤의 두 경로에도 `/api/v1/semantic` 접두어 사용). 파일 CLI는 `python -m rulebreak.verify 모델 [--contract 계약] [--symmetry] [--cause-index 0]`. Studio에서는 결과 JSON·Markdown과 보호 시나리오가 결합된 상세 원인 JSON을 내보낼 수 있다. 계약 제안을 사용자가 채택하면 새로운 계약 지문으로 실행해야 한다.

## 병렬 담당 범위

|단계|권장 변경 범위|독립 검산 및 통합 지점|
|---|---|---|
|4 자원 보존량 추론|별도 자원 분석 모듈·해당 합성 테스트. 기존 전이의 원자적 적용 결과 소비|도달 전이와 가중합, 공급·소비·거부·행위자 예외 오라클. 가설을 E1에 기록|
|5 설계 계약 확장|별도 제안 생성·채택 어댑터와 해당 테스트. 기존 속성 스키마와 바인더 재사용|중복·상충·공허 대조, 제안과 채택 구분. 독립 설계자가 계약 동결 후 E2 짝비교|
|6 도달 가능성·생존성|별도 그래프 분석과 소형 전수 오라클. 기존 SCC 및 증인 재생 접점|접두 경로·모든 출선·비종료 검산, 깊이/시간 중단 음성의 한계. 5의 채택 의무가 필요하면 고정 인터페이스로 합류|

`semantic_v2.py`, `semantic_checks.py`, `semantic_types.py`, `dsl/schema.py`, `api/detection_result.py`, `AnalysisResults.tsx`, `report.ts` 및 OpenAPI 생성물은 충돌 가능성이 높다. 단계마다 독립 파일과 실험 폴더에서 검증하고 통합자가 공통 파일을 순차 결합한 뒤 타입을 재생성한다. 4의 자원 후보·5의 채택 계약이 없어도 하위 모듈은 고정된 합성 입력으로 개발할 수 있다. 상호 의존 결과의 효과는 실제 연결 이후에 평가한다.

각 단계는 개발 분할에서 후보를 선택하고 입력·채점기·후보 SHA를 먼저 고정한다. 기존 채택 증인의 개별 손실과 신규 적중을 따로 보관하고, 공개 506행과 사전등록 E1, 해당 단계의 독립 오라클, API/CLI/Studio/내보내기를 재실행한다. 제품 프로세스에 개별 정답·변이 위치를 전달하지 않는다. 이번 통합에는 E2 자동 확장·Phase 4–6 구현이나 신규 봉인 게임 실행이 포함되지 않았다.
