# 규칙 DSL 문법 레퍼런스

RuleBreak는 UTF-8 YAML 문서 하나를 읽어 실행 모델을 만든다. 예를 들어 `state.cash`는 아래 표에서 최상위 키 `state` 밑에 있는 `cash`를 뜻한다. `actions[]`는 행동 목록의 개별 항목이다. 처음 작성한다면 [YAML 환불 실습](../rule-modeling.md)부터 시작할 수 있다.

## 모델 파일

| 필드 | 형식과 의미 |
|---|---|
| `schema_version`, `id` | 필수. 버전은 정수 `1`. 모델 ID는 영문자로 시작하고 영숫자·밑줄·하이픈을 써서 80자 이내로 짓는다. |
| `actors` | 필수. 고유한 참여자 ID 1~4개. 예: `[member]`. |
| `state` | 필수. 변수 ID → 자료형·초기값 매핑, 0~64개. 변수와 기여 카운터의 이름은 서로 구분한다. |
| `reward`, `contribution` | 필수. 보상은 `{min: 0, max: 100, initial: 0}` 같은 정수 범위. 기여는 이름 → 정수 범위 매핑(1~32개)이며 음수로 시작하거나 감소할 수 없다. |
| `actions`, `normal_actions` | 필수. 행동 목록 1~32개. `normal_actions`에는 정상 정책 비교용 행동 ID를 중복 없이 적거나 빈 목록 `[]`를 쓴다. |
| `game` | 선택. `name`, `description`, `version`, 역할 `roles`, 구성 요소 `components`, 표시용 `action_names`·`state_names` 등. 한글 표시 이름을 여기에 쓸 수 있다. |
| `setup` | 선택. 참여자 ID → `state`·`reward`·`contribution`의 시작값. 해당 참여자의 초기값만 재정의한다. 공유 상태의 시작값은 `state.<ID>.initial`에 쓴다. |
| `invariants`, `terminal` | 선택. 상태마다 검사할 불리언 식 목록(최대 64개)과 종료 여부를 평가할 불리언 식. 기본값은 각각 `[]`, `false`. |
| `outcomes` | 선택. `id`·`when`·`result`를 가진 승패 조건 목록. 위에서부터 참여자 중 한 명 이상이 조건을 만족하는 첫 항목을 적용한다. 결과는 `win`, `loss`, `draw` 중 하나다. |
| `obligations` | 선택. 모델에 포함해 보관하는 검증 조건 목록(최대 64개). 아래 독립 계약과 같은 속성 형식을 쓴다. |
| `context`, `endpoint`, `normal_paths` | 선택. 보상 비교에 쓰는 상태 변수 목록, 비교할 종점의 조건(기본 `true`), 정상 행동 ID의 수순 목록. 게임이 끝날 시점은 `terminal`에 적는다. |

참여자·상태·행동·매개변수 등의 ID는 영문자 또는 밑줄로 시작하는 영숫자·밑줄 1~64자다. 상태·기여·매개변수 이름에는 `reward`, `true`, `false`, Python 키워드, `__`로 시작하는 이름을 사용할 수 없다. YAML에서 `on`, `off`, `yes`, `no` 등은 불리언으로 읽힐 수 있으므로 이름에는 `paid`, `open_gate`처럼 의미가 분명한 문자열을 사용한다.

## 상태, 행동과 효과

| 위치 | 형식 또는 기본값 | 예 |
|---|---|---|
| `state.<ID>` | `bool`은 불리언 초기값, `int`는 32비트 부호 있는 정수의 닫힌 범위와 초기값 | `{type: int, min: 0, max: 8, initial: 4}` |
| `state.<ID>` | `enum`은 중복 없는 열거값 1~16개와 그중 하나인 초기값. 선택 필드 `labels`에 표시명 지정 | `{type: enum, values: [ready, paid], initial: ready}` |
| `state.<ID>.scope` | 생략 시 `actor`(참여자별). `shared`는 같은 값을 공유 | `{type: bool, scope: shared, initial: false}` |
| `actions[].id`, `.actors` | 행동 ID 필수. 주체 목록은 생략 시 모든 참여자, 지정 시 등록된 참여자 1명 이상 | `id: cancel`, `actors: [member]` |
| `actions[].params` | 행동에 전달할 인자 0~4개. 상태와 같은 자료형·초기값 형식 사용. 한 모델에서 참여자·인자를 조합해 상태당 열거하는 행동 후보 총합은 최대 4,096개 | `params: {count: {type: int, min: 1, max: 2, initial: 1}}` |
| `actions[].guard` | 실행 직전에 계산하는 불리언 식, 생략 시 `true` | `guard: cash >= 3 and stage == 1` |
| `actions[].effects` | 필수 목록, 0~64개. 조건을 만족한 효과들이 직전 상태를 읽어 한 번에 반영됨. 한 행동이 같은 상태에 `set`할 수 있는 횟수는 1회 | `[{set: cash, value: cash + 3}]` |
| 효과 항목 | `set`은 상태 대입, `add_reward`는 보상 증감, `add_contribution`은 기여 카운터 증가. 선택 키 `if`로 효과 하나의 전제 지정 | `{if: stage == 1, add_reward: 2}`, `{add_contribution: work, value: 1}` |

`effects: []`는 값을 갱신하지 않는 행동도 표현한다. `guard`가 거짓이거나 적용할 효과의 결과가 범위를 벗어나면 행동이 거부된다. 반면 `invariants`는 도달한 상태의 설계 조건을 검사하므로 위반한 상태와 그 행동열을 관측할 수 있다.

## 표현식

| 용도 | 허용되는 문법 | 예 |
|---|---|---|
| 값 읽기 | 상태·기여 이름, 보상 `reward`, 해당 행동의 인자. `active_player`로 행동 주체를 참조 가능 | `cash`, `count`, `"active_player == 'member'"` |
| 불리언 | `true`, `false`, `and`, `or`, `not`, 괄호 | `paid and not returned` |
| 정수 | 정수 리터럴, 덧셈, 뺄셈, 단항 부호 | `cash - 3`, `cash + count` |
| 비교 | 같은 자료형의 `==`·`!=`, 정수의 `<`·`<=`·`>`·`>=`. 연쇄 비교 가능 | `0 <= stage <= 3` |
| 열거형 값 | DSL 식 안에서 따옴표로 감싼 열거값. YAML이 안쪽 따옴표를 보존해야 함 | `guard: "phase == 'paid'"`, `{set: phase, value: "'ready'"}` |

식은 최대 1,024자다. 대입은 효과 항목의 `set`과 `value`로 적고, 식 안에서 같음을 검사할 때는 `==`를 사용한다. 모델 YAML은 최대 256 KiB이며 중복 키·앵커·별칭·명시적 YAML 태그가 있으면 로더가 위치와 함께 오류를 반환한다. [YAML 로더](../../backend/rulebreak/dsl/source.py) · [자료형·필드 정의](../../backend/rulebreak/dsl/schema.py) · [식 문법](../../backend/rulebreak/dsl/expressions.py)

## 독립 계약 파일

계약 문서의 최상위 `properties`에 1~64개의 의무를 적는다. 각 `id`는 이 목록과 모델의 `obligations` 전체에서 고유해야 한다. `include_rule_checks: true`를 최상위에 추가하면 B 분석에서 모델 규칙 검사도 포함한다.

| 항목 | 의미 |
|---|---|
| `id`, `kind`, `source` | 계약 이름, 검사 종류, 사람이 읽는 근거 문장. 환불 실습은 전후 상태를 비교하는 `transition`을 쓴다. |
| `action`, `actor`, `params` | 검사할 행동과 적용 범위. `transition`·`permission`·`action_limit`에는 행동 ID가 필요하다. |
| `when`, `expect` | 적용 조건과 기대하는 불리언 식. `when`의 기본값은 `true`. 전이 계약은 `expect`에서 `pre_cash`, `post_cash`처럼 행동 직전과 직후의 값을 함께 읽는다. |
| 종류별 조건 | 상태 불변 `invariant`, 허용 여부 `permission`, 전이 `transition`, 종료 `terminal`, 기한 `response`, 자원 `resource_conservation`·`resource_growth`, 행동 횟수 `action_limit`, 교착 `deadlock`, 닫힌 순환 `closed_cycle`, 도달 `reachability`. 종류에 따라 필수 입력이 달라진다. 예를 들어 `response`에는 허용된 행동 수 기준 기한 `within`(1~256), `action_limit`에는 `limit`(0~256)이 필요하다. |

[실습 계약 파일](refund-practice/intent.yaml) · [종류별 세부 검증](../../backend/rulebreak/dsl/schema.py) · [계약식에 허용되는 이름](../../backend/rulebreak/dsl/properties.py) · [분석 및 디버깅 가이드](analysis-guide.md)
