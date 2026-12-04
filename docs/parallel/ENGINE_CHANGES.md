# 3단계 엔진과 생산자 API 변경 사항

공통 기준은 `parallel-base-v1`이며 브랜치는 `codex/detection`이다. 기존 다섯 v1 fixture, witness 직렬화와 fingerprint 규칙, 분석·재생 API를 유지한다. 지원 조건별 입력, 논리식, 적용 범위와 한계는 별도 표에 정리했다. [20개 판정 조건](detection/SEMANTICS.md)

## 호출과 반환

- `POST /api/v1/semantic/result`에 기존 SemanticInput을 보내면 `rulebreak.analysis-result.v1` 봉투를 반환한다. 기본 호출은 과거 v1에 정의된 step 확장만 사용한다. `?include_violation_step=true`를 붙이면 finding_details의 선택 필드도 제공한다. 공통 TS 클라이언트 `api.analysisResult(body, signal)`는 이 필드를 요청한다.
- `violation_step`은 초기 위치에서 0, 이후에는 마지막으로 시도한 행동의 1 기반 번호다. 교착은 진입한 뒤의 위치다. 닫힌 순환과 목표의 도달 불가에는 null을 반환한다. 순환 구간은 기존의 0 기반 loop_start로 식별한다. 봉투에서 필드가 생략되면 기본 호출 또는 이전 생산자의 출력이다.
- 요청 본문의 정확한 source와 reference, 생략 또는 명시한 기본값을 보관한다. subject의 source_sha256은 UTF-8 원문, analysis의 candidate_hash 및 reference_hash는 정규화 모델에 대응한다. 초기 승패 평가가 실패하면 subject.initial은 생략하고 원래 평가 종료 상태를 보존한다.
- 각 detail의 finding_id는 증거 SHA-256 앞에 `finding-`을 붙인 값이다. 동일 증거를 다시 받으면 같은 ID다. expect, 위치, 모델, 행동열 등이 달라지는 판본 사이에서 영구적으로 같은 결함임을 보장하지 않는다. 단계별 rule_id는 행동 ID와 원문 효과 인덱스에 해당한다.
- 양쪽 행동열을 각자의 엔진으로 재실행해 guard, 평가한 효과, 커밋 여부, 대상 바인딩, 실제 상태 변화와 소스 위치를 제공한다. 롤백된 효과는 fired=false이고, guard의 null은 미평가다. 한쪽 모델에 없는 행동도 유효한 거부 시도다. 종료 상태의 달성과 전체 탐색의 완결 여부는 각각 원래 witness와 report에서 읽는다.
- 원시 실행 내역도 증거 예산에 포함한다. 큰 실행 내역을 담을 수 없으면 `evidence_size_limit`과 partial을 보존한다. 일반 분석보다 먼저 이 한도를 만날 수 있다. 기존 report와 receipt 재생 형식은 동일하다.
- 구조화된 AST는 기존 `POST /api/v1/render-model`에 `{"ast": ...}`로 주고 응답의 source를 result에 전달한다. 작성 중인 YAML은 바로 result에 보낸다. 별도 저장 판본은 필요하지 않다.

## DSL과 판정

- SemanticProperty의 기존 kind·필드는 유지한다. 선택적인 criterion, prerequisite_actions, fulfill_action, rotation을 추가했다. 이력을 쓰는 조건은 reset_action도 사용할 수 있다. 새 필드는 미사용 시 기존 조건 직렬화와 증거 해시에 들어가지 않는다.
- Action.target_bindings는 역할을 매개변수 이름에 연결한다. 예를 들어 `target_bindings: {recipient: to}`는 해당 수의 params.to를 제공한다. 빈 맵은 확인된 무대상, 미선언은 역할 미상이다. 작성용 메타데이터이므로 실행 digest에서 제외한다. 양쪽에 선언된 역할 대응이 다르면 기준 비교가 invalid_input을 반환한다.
- `contract.independent_invariant_causes` 또는 코어 키워드 인자로 독립 불변식 진입 탐색을 켠다. 기본 분석은 첫 대표 사례에서 조기 종료할 수 있다. 기준 비교의 필드 순서를 고정하고 그래프 영수증에서 JSON 인자의 순서와 스칼라 타입을 구별했다.
- 확장된 역할과 조건을 폼에서 새로 작성하려면 통합 단계에서 폼 컨트롤을 연결해야 한다. 현재 YAML, 독립 의도 파일, 구조화 API가 이를 받는다. 구형 모델의 enum 이름이나 기존 폼에서 만든 임의 인자에 대상 역할을 추정해서 붙이지 않는다.

[실제 복합 조건 봉투](fixtures/interaction.json) · [원시 계약](CONTRACT.md) · [검증 인계](ENGINE_HANDOFF.md)
