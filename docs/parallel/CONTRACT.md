# 공통 분석 결과 v1

3단계는 원시 분석 결과를 생산하고 4단계는 같은 자료로 설명·재생·보고서를 만든다. 파일 형식은 `rulebreak.analysis-result.v1`이며, 3단계 생산자는 `POST /api/v1/semantic/result`이며, 고정 fixture로 오프라인 소비자를 검증할 수 있다. [JSON Schema 2020-12](analysis-result.v1.schema.json) · [실행 fixture](fixtures/)

## 전송 경계

| 경계 | 입력과 출력 | 소비 규칙 |
|---|---|---|
| `POST /api/v1/semantic/result` | `SemanticInput → AnalysisPacket` | 양 판본의 원문 식별자, 실제 report와 정렬된 finding_details를 반환한다. 위반 수 번호가 필요하면 `?include_violation_step=true`로 요청한다. |
| `POST /api/v1/semantic/analyze` | `SemanticInput → SemanticReport` | 편집 중인 YAML을 직접 받는다. 봉투의 `input`은 실제 요청, `analysis`는 기존 응답 전체다. |
| `POST /api/v1/semantic/replay` | 같은 입력과 candidate/reference 실행 해시, `witness` 또는 `receipt` 중 하나 → `{matched}` | 영수증은 기존 `evidence_hashes[i]`, 종류, 조건 ID, 주체, 행동열을 사용한다. 해시 불일치는 409, 증거 불일치는 `matched: false`가 될 수 있다. 그래프 주장은 엔진이 다시 탐색한다. |
| `POST /api/v1/simulate` | 저장한 `revision_id`와 최대 128개 `GoldenStep` → `Simulation` | 행동 주체 관점의 전후 값, guard, 효과 이벤트를 얻을 수 있다. 편집본을 저장 판본으로 오인하거나 긴 경로를 잘라 처음부터 이어 붙이면 재생 의미가 바뀐다. |
| 기존 파일·별도 API | Studio의 `rulebreak.semantic-report.v1`, `/runs/hunt`의 `Job/HuntEvidence`, 보상 쌍 재생, `/board/analyze`, 판본별 그래프·실행 보고서 | 각각 기존 필드와 판정 체계를 사용한다. Hunt의 요청 깊이 내 COMPLETE를 의미 검증의 PROVEN으로 승격하지 않는다. |

봉투 전체를 위 엔드포인트에 보내면 요청 타입과 맞지 않는다. 영수증은 최대 256수, 완전 witness DTO는 최대 512수를 표현한다. 실제 재생에는 요청의 깊이 상한(현재 최대 256수)과 HTTP 본문 한도도 적용한다. 기존 다운로드의 `editor_base_revision_id`는 편집을 시작한 판본을 가리킨다. 저장 작업을 거치지 않은 편집 내용의 분석도 지원한다. HTTP 입력 오류, 용량 제한, 동시 검사 제한 등은 기존 오류 응답으로 처리한다. 엔진이 결과를 반환한 경우에만 봉투를 구성한다. [API와 fingerprint](../../backend/rulebreak/api/semantic.py) · [기존 내보내기와 재생](../../frontend/src/screens/SemanticPanel.tsx)

## 필드와 근거

result 생산자의 확장 필드 및 생략 의미는 [3단계 변경 기록](ENGINE_CHANGES.md)에 있다. 경로에서 `w`는 `analysis.findings[i]`, `d`는 같은 인덱스의 `finding_details[i]`다. '확장'은 v1 파일에서 표현할 수 있으나 현행 분석 응답에서 직접 제공하지 않는 정보다.

| 데이터 | 접근 경로 | 근거와 제공 범위 |
|---|---|---|
| 모드·검증 입력 | `input.contract`, `analysis.mode` | 기존 `SemanticRequest`의 rules / intent / reference. 독립 조건, 판본 정렬 및 허용·필수 관측 정책까지 보존한다. |
| 규칙·버전 | `candidate.model_id`, `analysis.candidate_hash`, 선택적 `candidate.revision_id` | DSL 모델 ID와 컴파일러의 정규화 실행 해시를 사용한다. 저장 판본 ID는 정확히 그 판본을 분석했을 때만 붙인다. 기준 모델에도 같은 규칙을 적용한다. |
| 정확한 원문·생산자 | `input.source`, `input.reference`, 양쪽 `source_sha256`, 선택적 `producer_commit` | YAML 문자열을 UTF-8로 인코딩한 원본 바이트의 SHA-256. 주석·서식이 달라도 실행 해시는 같을 수 있다. 생산자 Git 커밋은 실행 소프트웨어의 출처다. |
| 범위·종료 | `analysis.bounds, states, transitions, coverage, status, search_extent, reason` | 깊이, 상태 수, 초, 시도 횟수 예산과 실제 상태 수·전이 시도·조건별 검사 횟수. `reason`은 원래 문자열 그대로 전달한다. 의미 검증 요청에는 난수 seed가 없다. |
| 결함 ID·증거 ID | `d.finding_id`, `d.evidence_sha256` | 확장. 생산자가 파일 안에서 유일한 불투명 ID를 부여한다. 증거 해시는 `analysis.evidence_hashes[i]`를 복사한다. 다른 실행·판본 간 동일 결함의 영구 ID는 별도 요구사항이다. |
| 유형·검증 조건 ID와 출처 | `w.kind, property_id, basis, source, condition` | 기존 유형 문자열을 보존한다. basis는 explicit / intent / structural / inferred / reference. 조건 객체는 존재할 때 원형으로 보관한다. 기준 판본의 관측 차이와 조건 간 모순에는 condition이 null일 수 있다. |
| 확실성·위반·기대·실제 | `w.certainty, condition, expected, actual, observed` | expected와 actual은 bool/int/string 타입을 보존한다. observed는 추가 관측값이다. 기준 모드에서는 property_id가 지목하는 관측과 비교 정책을 함께 읽는다. `impacts[i]`는 별도의 영향도다. |
| 초기 상태 | `w.initial, w.reference_initial`, 선택적 `candidate.initial, reference.initial` | 증인은 모든 주체의 `ActorView`를 제공한다. 정상 결과처럼 증인이 없는 경우 봉투에 같은 판본의 엔진 초기 뷰를 담을 수 있다. |
| 행동열·주체·인자 | `w.moves[j].action, actor, params` | 바로 실행한 순서다. `w.actor`는 관측 대상 주체다. 기준 모델은 `reference_moves`의 자체 이름·인자를 쓴다. 거부된 시도와 0수 반례도 유효하다. |
| 행동 대상 | `d.candidate_steps[j].targets[]` | 확장. 역할과 실제 값을 기록한다. 인자에서 가져오면 `parameter`를 지정하고 그 수의 params 값과 타입까지 일치시킨다. 명시적인 대상 바인딩이 있는 경우만 제공한다. 일반 enum·인자명만으로 수신자를 결정할 수 없다. |
| 각 행동의 전후 상태 | `w.trace[j].before, after, allowed, reason` | 모든 주체별 상태·보상·기여·종료와 선택적 승패다. 기준 쪽은 `reference_trace`. Simulator의 한 주체 스냅샷으로 전체 뷰를 대체하면 안 된다. |
| 변경된 상태 변수 | `d.candidate_steps[j].changed_state_variables` | 전후 `ActorView.state`의 타입과 값을 비교한 결과다. 키는 주체, 값은 변한 변수명 목록이다. 공유 변수는 실제로 관측한 각 주체 뷰에 나타난다. 보상·기여·승패는 각 뷰의 별도 필드다. |
| 실행 규칙·조건 평가 | `d.candidate_steps[j].execution.guard, effects[]` | 확장. 기존 `Step.guard`와 `EffectDTO`를 사용한다. 실행된 효과 규칙 ID는 `fired == true`인 이벤트의 `rule_id`다. 각 `condition`과 guard는 bool 또는 null이다. 평가 오류·미평가의 null을 false로 만들지 않는다. 하위 식별 평가 로그는 별도 확장이 필요하다. |
| YAML 위치·원인 | `w.locations, w.causes`, 선택적 수별 `locations` | 기존 Location의 side(candidate/reference/intent), path(키 또는 0부터 시작하는 인덱스), 1부터 세는 line/column을 사용한다. 좌표가 없으면 path만 표시한다. 부모 노드 좌표로 안내하는 경우도 있다. 독립 조건 문서의 정확한 원문 좌표는 별도 수집이 필요하다. |
| 도달 불가능·순환의 근거 | `w.kind, observed, certificate, loop_start, moves` | 기존 `GraphCertificate{members, edges, digest}`와 실제 행적을 보존한다. 아래 증명 범위를 따른다. |

`reference_steps`도 기준 판본의 행동·프레임에 같은 규칙으로 대응한다. 효과의 조건은 전이 이전 상태에서 평가한다. 조건이 참이어도 행동이 롤백되면 `fired`는 false다. 같은 값을 다시 대입하면 실행된 규칙이 있어도 실제 상태 변화는 없을 수 있다. [원시 의미 결과 모델](../../backend/rulebreak/verify/semantic_types.py) · [실행 이벤트와 Simulator 직렬화](../../backend/rulebreak/api/wire.py)

## 결합 규칙과 판정

1. `input.contract.mode`와 `analysis.mode`, 기본값을 채운 요청 bounds와 결과 bounds가 일치한다. reference 모드에만 기준 원문·식별자·실행 해시가 함께 존재한다. 선택적 저장 ID는 실제 저장 원문과 해시로 확인한다.
2. `analysis.findings, impacts, evidence_hashes, finding_details`는 같은 길이와 순서다. `analysis.witness`는 첫 결과, 빈 결과에서는 null이다. 각 detail의 증거 해시는 원래 witness 전체를 기존 Python `fingerprint`로 직렬화한 값과 같다. 추가 필드를 witness 안에 넣으면 영수증과 과거 재생이 깨진다. `finding_id`, `property_id`, 그래프 digest는 서로 다른 식별자다.
3. 한쪽의 moves와 trace는 같은 길이다. step 확장을 제공하면 같은 길이의 배열을 두고, 근거가 없는 수는 빈 객체로 둔다. i번째 before는 첫 수의 initial 또는 앞 수의 after와 일치한다. 배열·필드를 생략하면 미제공이다. 빈 targets는 확인된 무대상, 빈 changed_state_variables는 확인된 무변화다. 추정치로 빈칸을 채우지 않는다.
4. 결과 status, 개별 certainty, 탐색 범위를 따로 읽는다. 확정된 반례가 있어도 조기 종료 또는 예산 소진으로 `CONFIRMED + partial`이 가능하다. 깊이 제한의 `BOUNDED_NO_FINDING`, 오류·취소의 `INCONCLUSIVE`, 추론된 `POTENTIAL_RISK`, 판본 요구가 명시되지 않은 `NEEDS_INTENT`를 보존한다. exhaustive에서도 조건 미행사로 INCONCLUSIVE가 가능하다.
5. 교착은 해당 비종료 상태에서 가능한 선택을 모두 시험해 합법 후속 상태가 없는 경우다. `observed.tested_choices`와 경로를 참조한다. 도달 불가능성은 목표 미관측과 **완결한 도달 그래프**의 인증서를 요구한다. 증인의 moves가 비어도 초기 상태와 그래프 근거가 있다.
6. 닫힌 비종료 강연결요소의 순환은 해당 요소의 인증서, 진입 경로, 비어 있지 않은 한 바퀴로 표현한다. `loop_start`는 첫 순환 행동의 0 기반 인덱스다. digest는 엔진이 계산한 상태·모니터·후속 간선의 요약이며 원본 그래프 자체는 제공하지 않는다. 4단계에서 독립적인 증명 검사는 기존 replay로 수행한다. 정적 규칙 의존성 그래프의 순환은 이 실행 증명과 의미가 다르다. [탐색·증거 생성](../../backend/rulebreak/verify/semantic_v2.py) · [그래프 인증서](../../backend/rulebreak/verify/semantic_graph.py)

## 스키마 검증과 변경

스키마는 저장소의 OpenAPI 산출물을 `urn:rulebreak:local:openapi`로 참조한다. Ajv2020에 `frontend/src/api/schemas.json`을 먼저 등록한 뒤 봉투 스키마를 compile하면 네트워크 없이 검증할 수 있다. JSON Schema는 필드 형식과 모드별 독립 조건의 유무를 검사한다. 입력의 전체 교차 필드 검사는 기존 `SemanticInput`의 Pydantic 검증을 따른다. 동일 원문·해시, 여러 배열의 대응, 반례·증명 재현은 API 테스트가 검사한다. [소비자 스키마 검사](../../frontend/tests/unit/parallel-contract.test.ts) · [실제 분석·재생 검사](../../tests/test_parallel_contract.py)

실행 fixture 5개는 합성 게임에 기존 API를 실행해서 캡처했다. normal은 명시적 불변식의 PROVEN, defect는 기준과 다른 상태값, deadlock은 독립 진행 조건 위반, cycle은 진입 1수와 순환 2수, unreachable은 도달 상태 2개에서 목표 부재다. defect의 양쪽 execution은 같은 원문을 저장해 호출한 Simulator 결과다. 대상 역할은 이 예제에서 작성자가 명시한 바인딩이며 준비 단계의 수동 표기다. 새 생산자는 DSL에 선언한 target_bindings를 사용한다. 다른 fixture는 수별 확장 없이도 소비할 수 있다.

API·실행 모델·스키마·fixture의 소유자는 3단계다. 기존 필드의 타입·단위·널 의미·확실성·정렬·해시·증명 의미를 바꾸려면 새 버전과 과거 입력·출력 재생 경로를 설계한다. 4단계는 필요한 변경과 최소 사례를 요청 문서에 기록한다. [소유권](OWNERSHIP.md) · [변경 요청](CHANGE_REQUESTS.md) · [병합 검증](INTEGRATION.md)

## 모니터 관측값과 모델 필드

행동 순서의 `prerequisites_met`, 차례의 `next_turn`, 응답의 `age` 등은 해당 증인에서 검증기가 계산한 값이다. 같은 이름이 조건식의 변수나 행동 인자에도 쓰이면 `observed`에는 모니터 값을 원래 키로, 식에서 읽은 값은 `field.<이름>`으로 함께 기록한다. 예를 들어 선행 행동을 건너뛴 반례에서 모델 불리언이 참이면 `prerequisites_met: false`와 `field.prerequisites_met: true`를 함께 받는다. 이름 충돌이 없는 기존 증인의 키와 해시는 유지한다.
