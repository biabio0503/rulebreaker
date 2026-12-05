# YAML로 규칙 모델 작성하기

새 모델을 설계할 때는 YAML로 시작하는 것을 권장한다. 참여자, 상태, 행동을 한 문서에서 읽을 수 있고, 여러 행동이 같은 상태를 읽거나 쓸 때 함께 수정할 수 있다. **규칙 편집**의 **폼**도 같은 모델을 편집한다. 개별 구성 요소를 화면에서 추가하거나 수정하려면 [GUI 규칙 편집 가이드](guides/gui-editor-guide.md)를 따른다.

## 모델의 기본 구조

먼저 누가 행동하는지(`actors`), 무엇을 기억해야 하는지(`state`), 어떤 순서로 행동할 수 있는지(`actions`)를 정한다. 신청 전과 결제 후에 허용되는 행동이 다르다면, 분석기가 둘을 구분할 수 있도록 단계 값을 상태에 넣는다.

| 입력 | 작성할 내용 |
|---|---|
| `schema_version`, `id` | 정수 `1`과 모델 식별자. 프로젝트 화면 이름과 모델 ID는 따로 지정한다. |
| `actors`, `state`, `setup` | 참여자 목록, 변수별 자료형·초기값, 필요할 때 참여자별 시작값. `scope: actor`는 참여자마다 별도 값, `scope: shared`는 모두가 읽는 하나의 값이다. |
| `reward`, `contribution` | 분석 엔진이 보관하는 보상과 하나 이상의 기여 카운터. 각각 정수 최솟값·최댓값·초기값을 지정한다. 실습의 참가비 잔액은 별도의 상태 `cash`에 기록한다. |
| `actions`, `normal_actions` | 행동마다 ID, 실행 전제 `guard`, 실행 시 변경할 `effects`를 쓴다. `normal_actions`는 정상 정책의 보상 비교에 쓸 행동 ID 목록이다. 빈 목록도 허용되며, 실제 실행 가능 여부는 행동의 조건이 정한다. |
| `invariants`, `terminal` | 도달한 상태에서 항상 참이어야 할 식의 목록과 행동을 마칠 조건. |
| 별도 계약 파일의 `properties` | 실행 규칙을 검사할 기대 동작. 예를 들어 취소 전후의 잔액 차이를 명시한다. |

변수는 참·거짓(`bool`), 유한 범위 정수(`int`), 열거형(`enum`)을 쓴다. 정수는 `min <= initial <= max`를 만족해야 한다. 열거형은 가능한 값 목록 `values`에 `initial`을 포함한다. 참여자별 시작값을 바꾸려면 예를 들어 `setup: {member: {state: {cash: 5}}}`로 적는다. 그 외 참여자는 변수에 적은 기본값으로 시작한다. [DSL 문법 레퍼런스](guides/dsl-reference.md)

## 실습 1. 신청할 수 있는 첫 모델 만들기

1. 시작 화면에서 **새 프로젝트**를 누른다. **프로젝트 이름**에 `환불 실습`을 입력하고 **만들기**를 누른다.
2. **규칙 편집 → YAML**을 선택한다. 편집창의 기본 문서를 모두 선택해 아래 내용으로 바꾼다. `stage`의 0·1·2·3은 각각 신청 전·신청 완료·결제 완료·취소 완료를 뜻한다. 초기 잔액은 4다.

```yaml
schema_version: 1
id: refund_practice
actors: [member]
state:
  stage: {type: int, min: 0, max: 3, initial: 0}
  cash: {type: int, min: 0, max: 8, initial: 4}
reward: {min: 0, max: 100, initial: 0}
contribution:
  work: {min: 0, max: 10, initial: 0}
normal_actions: [apply]
invariants: ["cash >= 0"]
terminal: stage == 3
actions:
  - id: apply
    actors: [member]
    guard: stage == 0
    effects:
      - {set: stage, value: 1}
```

3. **검증**을 누른다. **모델 유효**가 표시되고 왼쪽 **규칙 탐색기 → 행동 규칙**에 `apply`가 나타난다. `actions[].actors`를 생략하면 등록된 모든 참여자에게 이 행동을 허용한다. 여기서는 `actors: [member]`로 행동 주체를 명시했다. 신청하면 단계가 1이 되어 같은 참여자의 재신청은 차단된다.

## 실습 2. 결제와 취소 추가하기

앞 문서 맨 끝에 아래 두 항목을 **첫 줄 앞의 공백 두 칸까지** 복사한다. 세 행동은 하나의 `actions` 목록에 속한다. `pay`는 단계가 1이고 잔액이 3 이상일 때 잔액 3을 차감하고 단계를 2로 옮긴다. `cancel`은 단계가 2일 때 잔액 3을 더하고 단계를 3으로 바꾼다. 한 행동의 모든 효과는 행동 **직전 값**을 읽고 한 번에 적용된다.

```yaml
  - id: pay
    actors: [member]
    guard: stage == 1 and cash >= 3
    effects:
      - {set: stage, value: 2}
      - {set: cash, value: cash - 3}
  - id: cancel
    actors: [member]
    guard: stage == 2
    effects:
      - {set: stage, value: 3}
      - {set: cash, value: cash + 3}
```

**검증 → 버전 저장**을 누른다. **모델 유효 · 저장된 판본**을 확인한다. 이 모델의 `invariants`는 잔액이 0 이상인지 검사하고, `terminal`은 취소 완료 후 추가 행동을 막는다. 둘 다 성립해도 취소 때 지급한 금액이 설계와 같은지는 따로 검사할 수 있다. [GUI에서 작성한 완성 모델](guides/refund-practice/model.yaml)

## 실습 3. 독립 설계 계약으로 지급액 확인하기

행사 운영 방침은 “참가자가 취소하면 수수료를 제외한 1만 돌려준다”이다. **설계 계약 → 검증에 사용할 근거 → 설계 의도 검증**을 선택한다. **설계 의도 YAML 편집**을 눌러 **독립 설계 의도 YAML**의 전체 내용을 다음으로 바꾼 뒤 **의도 검증 및 반영**을 누른다.

```yaml
properties:
  - id: refund_amount
    kind: transition
    action: cancel
    expect: post_cash == pre_cash + 1
    source: 참가를 취소하면 수수료를 제외한 1을 돌려준다.
```

`transition`은 지정한 행동의 전후 관계를 검사한다. `pre_cash`는 취소 직전 잔액이고 `post_cash`는 직후 잔액이다. **최대 행동 수**를 24로 두고 **분석 실행**을 누른다. 발견 목록에서 `refund_amount`를 선택해 **확정 결함**과 `apply → pay → cancel` 반례를 확인한다. 잔액은 신청 후 4, 결제 후 1이다. 취소 직전 1에서 계약이 기대한 잔액은 2이고 실제 잔액은 4다. 취소 효과만 `cash + 1`로 바꾸고 같은 계약으로 다시 분석하면 두 값이 2로 일치한다. [독립 계약 파일](guides/refund-practice/intent.yaml) · [분석 및 디버깅 가이드](guides/analysis-guide.md)

제품의 **환불 예제 열기**에서는 단계 변수 대신 신청·결제·번호 지급·경기 시작·환불 여부를 따로 기록하므로, 번호 지급 후 취소하는 경우도 검사한다. 화면이 이 모델과 계약을 읽어 YAML로 변환하는 과정과 실제 예제 결과는 README에서 확인할 수 있다. [모델 원본](optimization/2026-12-05/phase9-event-benchmark/inputs/models/p25092fcbf8.json) · [계약 원본](optimization/2026-12-05/phase9-event-benchmark/inputs/contracts/p25092fcbf8.json) · [대표 사례](../README.md#행사-참가비-환불)

## 가져오기, 내보내기와 판본 저장

| 하려는 일 | 화면에서 할 일 |
|---|---|
| 파일로 새 프로젝트 시작 | 시작 화면에서 **YAML 열기**를 눌러 UTF-8 `.yaml` 또는 `.yml` 모델 파일을 선택한다. |
| 현재 프로젝트의 모델 교체 | **YAML 가져오기**를 누른다. 파일 검증이 성공하면 편집기에 반영한다. 저장 전 편집 내용이 있으면 교체 여부를 확인한다. |
| 폼에서 수정한 모델 확인 | **규칙 편집 → 폼**에서 입력을 마치고 **폼 반영**을 누른다. **실시간 YAML 미리보기** 또는 **YAML**에서 수정한 값과 경로를 확인한다. 폼은 유지한 항목에 연결된 주석도 보존하며, 구조 변경 시 들여쓰기나 인용 방식이 달라질 수 있다. |
| 로컬에 저장하거나 공유 | 현재 모델이 유효하면 **버전 저장**으로 프로젝트 판본을 만들고 **YAML 내보내기**로 모델 파일을 내려받을 수 있다. 독립 계약도 공유하려면 **설계 계약 → 설계 의도 내보내기**로 `design-intent.yaml`을 함께 받는다. |
| 받은 독립 계약 다시 사용 | 모델을 연 뒤 **설계 계약 → 설계 의도 검증 → 설계 의도 YAML 편집 → 설계 의도 파일 열기 → 의도 검증 및 반영**을 차례로 사용한다. |

## 오류를 고칠 때

| 증상 | 확인할 곳과 수정 예 |
|---|---|
| YAML을 읽지 못하거나 같은 키 오류 | 목록 항목의 들여쓰기와 중복 키를 확인한다. 결제·취소는 기존 `actions:` 아래의 항목으로 추가한다. **오류 위치로 이동**에 표시된 행·열부터 읽는다. |
| 자료형·범위 오류 | `schema_version: 1`처럼 숫자를 따옴표 없이 쓴다. `bool` 상태의 `initial`에는 `true` 또는 `false`를, 정수에는 선언 범위 안의 정수를 쓴다. |
| 조건·효과에 잘못된 이름 | `set: cash`는 `state.cash`를 먼저 선언해야 한다. 한 행동에서 같은 변수는 한 번만 설정한다. 비교에는 `==`를 사용한다. |
| 열거 값이 변수명으로 해석됨 | 열거형 상태 `phase`가 `paid`인지 확인하는 식은 `guard: "phase == 'paid'"`로 쓴다. 문자열 리터럴용 안쪽 따옴표도 필요하다. |
| 규칙 파일을 열 때 `properties` 오류 | 모델 내장 검증 조건의 키는 `obligations`다. 독립 계약 파일은 설계 계약 탭에서 따로 열고 모델과 계약 전체에서 고유한 ID를 사용한다. |
| 모델은 유효하지만 원하는 행동이 나타나지 않음 | 허용 주체, 직전 단계, `guard`, `terminal`과 효과 적용 후 값의 범위를 확인한다. 예를 들어 `cash`의 범위가 0~8인데 결과가 -1이면 해당 전이는 거부된다. |

## 더 복잡한 국면 표현하기

행동마다 `actors`로 참여자를 제한하거나 `params`로 유한한 대상·수량을 선언할 수 있다. 예를 들어 카드 구매의 조건은 `gold >= 3 and stock >= 1`로, 효과는 자신의 `gold`를 3 줄이고 공유 `stock`을 1 줄이는 두 개의 대입으로 쓴다. 공유 소유권은 참여자 ID들을 값으로 가진 열거형으로 표현할 수 있다. 차례·라운드·횟수 제한은 상태 및 행동의 조건·효과에 기록한다. 기대하는 행동 횟수나 순서는 별도의 검증 조건으로도 작성할 수 있다. [유한 매개변수 예제](../frontend/src/screens/take-example.yaml) · [승패가 있는 커넥트 포 국면](../examples/connect-four-endgame/model.yaml)

역할 이름과 구성 요소 설명은 화면 표시용이다. 실제 소유권이나 카드 이동을 검사하려면 그 국면의 상태와 전이를 선언한다. 유한한 상태로 표현할 수 있도록 다룰 카드 수·잔액 범위 등을 먼저 정하고 생략한 규칙을 게임 설명에 기록한다. [제품의 지원 범위](submission-preparation/PRODUCT_SCOPE.md)
