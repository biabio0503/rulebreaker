# RuleBreak

[![MIT License](docs/third-party/mit-badge.svg)](LICENSE)

**RuleBreak는 행사 운영자와 보드게임 설계자를 위한 오프라인 규칙 디버거다.** 참가비를 결제한 사람이 취소하면 잔액이 1에서 2가 되어야 하는데 실제로는 4가 된다. RuleBreak에 규칙과 환불 계약을 입력하면, 이 차이가 처음 나타나는 세 행동과 잔액을 바꾼 규칙을 함께 볼 수 있다.

수동 플레이테스트는 사람이 고른 수순을 확인한다. RuleBreak는 유한하게 모델링한 상태에서 가능한 행동을 열거한다. 규칙 자체에 적힌 의무를 검사하거나 별도의 설계 계약을 추가할 수 있다. 발견 결과에는 사용한 입력, 탐색을 멈춘 이유, 재생 가능한 증거가 함께 남는다. 설치 후에는 로컬 브라우저와 API만으로 작성·분석·수정·재검증을 진행한다.

## 목차

| 읽을 내용 | 바로가기 |
|---|---|
| 내 규칙 작성하기 | [작성 방식 선택](#규칙-작성-방식) · [YAML 작성 가이드](docs/rule-modeling.md) · [GUI 편집 가이드](docs/guides/gui-editor-guide.md) · [DSL 문법 레퍼런스](docs/guides/dsl-reference.md) |
| 직접 사용하기 | [지원 환경](#지원-환경-platform-support) · [설치 및 실행](#설치-및-실행) · [행사 환불 시연](#행사-참가비-환불) · [수정 및 재검증](#규칙-수정과-재검증) · [커넥트 포](#보드게임의-차례-오류) |
| 화면에서 근거 따라가기 | [분석 및 디버깅 가이드](docs/guides/analysis-guide.md) · [사용자와 디버깅 흐름](#사용자와-디버깅-흐름) · [계약 커버리지](#설계-계약-커버리지) |
| 분석 원리 이해하기 | [DSL과 상태 공간 탐색](#규칙-dsl과-분석-파이프라인) · [A/B 모드](#ab-모드의-검사-근거) · [반례와 원인](#반례와-원인-추적) · [Finding Explainer](#finding-explainer와-기대-결과) |
| 평가 읽기 | [평가 방법과 재현](#벤치마크-평가-파이프라인) · [행사 및 보드게임 결과](#분야별-평가-결과) · [테스트 체계](#테스트와-검증) |
| 소스 찾기 | [시스템 아키텍처](#시스템-아키텍처) · [디렉터리 구조](#디렉터리-구조) · [기술 스택](#기술-스택) |
| 개발자 안내 | [CLI 및 API](#cli-및-api) · [지원 범위와 한계](#지원-범위와-한계) · [참고자료·라이선스·기여](#참고자료와-기여) |

## 지원 환경 (Platform Support)

**공식 지원 환경은 Apple Silicon Mac의 macOS 데스크톱이다.** Intel Mac은 별도 검증하지 않았다. CI는 macOS에서 실행한다. [Phase 16 로컬 검증](EVALUATION.md#phase-16--규칙-편집기-입력-검증) · [Phase 15 전체 회귀](EVALUATION.md#phase-15--최종-제출-회귀) · [macOS CI](.github/workflows/ci.yml)

| 항목 | 실행 요구사항 | 실제 검증 환경 |
|---|---|---|
| 운영체제·CPU | Apple Silicon Mac | macOS 26.7.3 arm64에서 CLI·로컬 API·웹 워크스페이스 검증 |
| Python | 프로젝트 명세 `>=3.11,<3.15` | CPython 3.11.18. 설치에는 검증한 3.11 계열 권장 |
| Node.js·패키지 관리자 | Node.js 24.x, npm, uv 0.13.12 | Node.js 24.22.0, npm 11.19.1, uv 0.13.12. 최소 패치 조합은 미측정 |
| 브라우저·화면 | JavaScript를 켠 데스크톱 브라우저에서 로컬 주소 접속 | Phase 16 Chromium 관련 회귀 1280×800·1440×900. 1920×1080은 Phase 13 패널 조작 검수. Safari 개별 검증은 미실시 |
| 저장 공간 | Python 내장 SQLite, 쓰기 가능한 로컬 폴더 | 첫 API 실행 시 DB 자동 생성. 별도 DB 서버 설치 불필요 |
| 네트워크·API 키 | 최초 의존성 설치에 인터넷 또는 준비된 캐시 필요 | 설치 후에는 외부 API 키 없이 로컬 루프백으로 실행. 외부 IP를 차단한 상태에서 브라우저 환불 분석 성공 |

## 설치 및 실행

**1. 소스 열기.** macOS 터미널에서 공개 저장소를 복제하고 프로젝트 폴더로 이동한다.

```sh
git clone https://github.com/biabio0503/rulebreaker.git
cd rulebreaker
```

제출 ZIP을 받았다면 Finder에서 압축을 푼다. 터미널에 `cd`와 공백을 입력하고 `README.md`와 `pyproject.toml`이 들어 있는 폴더를 끌어다 놓은 다음 Return을 누른다. 태그별 소스는 GitHub Release에서도 받을 수 있다. [RuleBreak 릴리스](https://github.com/biabio0503/rulebreaker/releases)

**2. 실행 도구 준비.** Python 3.11과 Node.js 24가 이미 있으면 아래 버전 확인부터 진행한다. Homebrew를 사용하는 Mac에서는 다음 명령으로 두 도구와 npm을 준비할 수 있다. 새 터미널에서도 Homebrew의 Node.js 24를 쓰려면 같은 `export` 명령을 실행한다. [Homebrew 설치 안내](https://brew.sh/) · [Python 3.11](https://formulae.brew.sh/formula/python@3.11) · [Node.js 24](https://formulae.brew.sh/formula/node@24)

```sh
brew install python@3.11 node@24
export PATH="$(brew --prefix python@3.11)/bin:$(brew --prefix node@24)/bin:$PATH"
```

**3. 의존성 설치.** 아래 첫 세 줄에서 Python 3.11.x, Node.js v24.x, npm 버전이 출력되는지 확인한다. 최초 설치에는 인터넷 또는 준비된 패키지 캐시가 필요하다.

```sh
python3.11 --version
node --version
npm --version
python3.11 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.13.12
.bootstrap/bin/uv sync --locked --extra dev --python python3.11
npm ci --prefix frontend
```

**4. API 실행.** 첫 번째 터미널에서 실행하고 창을 열어 둔다. 첫 실행 시 현재 폴더에 `rulebreak.sqlite3`가 생성된다. 저장 위치는 시작 전에 `RULEBREAK_DB_PATH`로 지정할 수 있다.

```sh
.venv/bin/uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000
```

**5. 화면 열기.** 두 번째 터미널에서 같은 프로젝트 폴더로 이동한다. Homebrew로 실행 도구를 설치했다면 이 터미널에서도 2단계의 `export PATH`를 먼저 실행한다. API가 `{"status":"ok"}`를 반환하는지 확인하고 프론트엔드를 실행한다.

```sh
curl -fsS http://127.0.0.1:8000/api/v1/health
npm run dev --prefix frontend
```

브라우저에서 워크스페이스를 열고 **환불 예제 열기**를 누르면 첫 분석을 시작할 수 있다. 종료할 때는 각 터미널에서 Ctrl+C를 누른다. 다음 실행 때는 4–5단계부터 진행한다. [워크스페이스](http://127.0.0.1:5173) · [API 상태 확인](http://127.0.0.1:8000/api/v1/health)

## 규칙 작성 방식

**새 모델, 특히 상태·행동·계약의 관계가 복잡한 모델은 YAML로 작성하는 것을 기본으로 권장한다.** GUI의 폼과 YAML 편집기는 같은 실행 규칙을 편집한다. 폼으로 처음부터 작성하거나 YAML을 가져온 뒤 한 항목만 수정해도 된다.

| 작성 방식 | 언제 사용하나 | 시작하는 곳 |
|---|---|---|
| YAML 직접 작성 | 상태 선언과 이를 참조하는 여러 행동을 함께 보고 일괄 수정하거나, 규칙을 파일로 공유하고 재사용할 때 | 새 프로젝트 → 규칙 편집 → YAML. [YAML 규칙 작성 가이드](docs/rule-modeling.md) · [DSL 문법 레퍼런스](docs/guides/dsl-reference.md) |
| YAML 가져오기 | 다른 사람이 공유한 모델, 외부에서 작성한 파일, 기존 예제를 이어서 사용할 때 | 시작 화면의 **YAML 열기**, 편집 중에는 **YAML 가져오기**. 독립 설계 계약은 **설계 계약**에서 별도로 연다. |
| GUI 작성·편집 | YAML 문법을 입력하지 않고 상태·행동을 만들거나, 전제조건·효과·설계 계약을 하나씩 확인하며 수정할 때 | 새 프로젝트 → **폼**, 또는 **설계 계약**. [빈 프로젝트로 따라 하는 GUI 규칙 편집 가이드](docs/guides/gui-editor-guide.md) |

아래 시연은 완성된 환불 예제에서 출발한다. 직접 작성한 모델에서도 같은 순서로 기대값과 실제값을 비교하고 반례를 재생할 수 있다. [규칙 분석 및 디버깅 가이드](docs/guides/analysis-guide.md)

## 행사 참가비 환불

**1. 예제 열기.** 시작 화면에서 **환불 예제 열기**를 누른다. 규칙과 세 개의 설계 계약이 준비된 프로젝트가 열린다. 아래 화면들은 Phase 13에서 로컬 API와 Chromium으로 검수한 실제 실행이다. [시연 검수 기록](EVALUATION.md#phase-13--최종-uiux-검수)

![시작 화면에서 행사 참가비 환불 예제 선택](docs/design/phase13/screens/01-welcome.png)

**2. 실행 규칙과 계약 읽기.** 규칙 탐색기에서 취소 행동을 찾아 YAML의 `guard`와 두 효과를 읽는다. 설계 계약에서 `refund_amount`를 열어 취소 후 잔액 조건을 확인한다. 아래는 예제가 직렬화하는 규칙의 발췌다. 현재 모델은 취소 시 잔액에 3을 더한다. [모델 원본](docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p25092fcbf8.json) · [설계 계약](docs/optimization/2026-12-05/phase9-event-benchmark/inputs/contracts/p25092fcbf8.json) · [온보딩의 YAML 변환](frontend/src/workbench/onboarding/samples.ts)

```yaml
state:
  cash: {type: int, min: 0, max: 8, initial: 4}
actions:
  - id: cancel
    guard: paid and not started
    effects:
      - {set: returned, value: true}
      - {set: cash, value: cash + 3}
```

![편집기에서 모델의 상태와 행동을 선택하는 화면](docs/design/phase13/screens/02-editor.png)

**3. 분석 실행.** 설계 계약을 사용해 **분석 실행**을 누른다. 발견 목록에서 환불 결함을 선택하면 취소가 허용된 세 번째 행동에서 계약이 처음 깨진다. 이 실행은 7개 상태에서 35개 전이를 시도했다. 환불 계약을 두 번 검사해 두 번 모두 위반을 관측했고 대표 발견 한 건을 표시한다.

| 단계 | 방문자 행동 | 주요 상태 변화 | 잔액 |
|---|---|---|---:|
| 0 | 초기 상태 | 신청·결제·번호 지급·경기 시작·환불 플래그 모두 거짓 | 4 |
| 1 | `apply` 참가 신청 | `application`이 참이 된다 | 4 |
| 2 | `pay` 결제 | `paid`가 참이 되고 참가비 3이 차감된다 | 1 |
| 3 | `cancel` 취소 | `returned`가 참이 되고 종료 조건이 성립한다 | 4 |

![분석 후 환불 결함과 세 행동의 반례를 선택한 화면](docs/design/phase13/screens/03-refund.png)

**4. 기대값과 실제값 비교.** 계약식 `post_cash == pre_cash + 1`에 직전 잔액 1을 넣으면 기대 잔액은 2다. 실제 잔액은 4다. 엔진의 `analysis.findings[0]`에서 발췌한 아래 두 불리언 값은 계약식의 기대·관측 진릿값이다. 잔액은 `observed`에 있다. [실제 실행에서 추출한 관측 기록](docs/design/phase11/prototype/captures.js) · [응답 검증 시나리오](frontend/tests/e2e/workspace-scenarios.spec.ts)

```json
{
  "property_id": "refund_amount",
  "kind": "transition",
  "basis": "intent",
  "certainty": "CONFIRMED",
  "expected": true,
  "actual": false,
  "observed": {"pre_cash": 1, "post_cash": 4, "step_reason": "ALLOWED"}
}
```

설명 API는 같은 반례에서 `finding_details[0].expectation`을 구성한다. 검사기는 기대 변화량 +1, 실제 변화량 +3, 초과분 +2를 표시한다. [기대 결과 추출](backend/rulebreak/api/expectations.py) · [검사기 비교표](frontend/src/components/explanation/FindingComparison.tsx)

```json
{
  "kind": "exact", "field": "cash", "before": 1,
  "expected": 2, "actual": 4,
  "expected_delta": 1, "actual_delta": 3, "difference": 2
}
```

![검사기에서 기대 잔액 2와 실제 잔액 4, 초과분 2를 비교](docs/design/phase13/screens/04-comparison.png)

**5. 반례와 원인 후보 확인.** 반례 디버거에서 첫 수부터 재생하고 취소 단계의 전후 상태를 펼친다. 관련 규칙으로 이동하면 `cancel`의 두 번째 효과가 잔액을 썼음을 확인할 수 있다. 의존성 그래프에서 인접한 규칙을 살펴본 뒤 같은 결함의 최초 위반 단계로 돌아올 수 있다.

![저장 판본의 의존성 그래프와 선택한 반례 단계](docs/design/phase13/screens/05-graph-debugger.png)

### 설계 계약 커버리지

계약을 입력했다고 해서 그 전제가 실행 중에 성립한다는 보장은 없다. B 모드의 모니터는 주 탐색에서 의무별 기회, 전제 성립, 적용, 실제 검사와 위반을 센다. 정적 참조와 실제 검사 범위를 함께 보면 어느 행동이나 변수가 계약에서 빠졌는지 조사할 수 있다. 환불 원본에서 검사된 범위는 행동 **2/5**, 변수 **1/8**, 계약 **2/3**이다. 같은 데이터를 API의 `analysis.contract_coverage`와 실행 보고서에서 확인할 수 있다. [관측기](backend/rulebreak/verify/coverage_monitor.py) · [집계](backend/rulebreak/verify/contract_coverage.py)

![계약별 검사 횟수와 미적용 영역을 보여 주는 커버리지 화면](docs/design/phase13/screens/06-coverage.png)

### 규칙 수정과 재검증

**6. 한 줄을 수정하고 새 판본 저장.** `cancel.effects[1].value`를 `cash + 3`에서 `cash + 1`로 직접 바꾼다. 새 판본을 저장하고 **동일 조건 재검증**을 실행한다. 이전·현재 실행의 입력과 한도를 비교한 뒤 계약별 결과를 읽는다.

수정본에서 `refund_amount`는 **2회 검사, 위반 0회**였다. 전체 도달 공간을 탐색했지만 별도 계약 `large_bib_deposit`은 번호 지급 시 `cash >= 5`라는 전제가 한 번도 성립하지 않았다. 따라서 환불 위반은 사라졌고 전체 판정은 **보류(`INCONCLUSIVE`)**다. [수정 전후의 관측 기록](docs/design/phase11/evidence/current/refund.json) · [실행 비교 구현](frontend/src/workbench/analysis/ExecutionComparison.tsx)

![같은 조건으로 재검증한 뒤 이전 실행과 환불 계약 결과 비교](docs/design/phase13/screens/08-recheck.png)

### 보드게임의 차례 오류

예제 라이브러리에서 **커넥트 포 · 마지막 네 칸**을 열고 규칙 단독으로 분석한다. 38수를 둔 뒤 네 칸이 비어 있는 국면이며 시작 차례는 빨강이다. 금색의 첫 `drop_gold`는 거부되어야 하지만 해당 행동의 실행 조건에 차례 검사가 빠져 허용된다. 같은 디버거에서 1수짜리 반례를 재생하고 `turn_gold` 의무와 행동 조건을 나란히 확인할 수 있다. 이 예제 실행은 **85상태·680전이 시도**다. [예제 YAML](examples/connect-four-endgame/model.yaml) · [국면과 출처](examples/README.md)

![커넥트 포에서 금색의 첫 수가 허용된 차례 오류](docs/design/phase13/screens/07-connect-four.png)

## 사용자와 디버깅 흐름

```mermaid
flowchart TD
  open["프로젝트 또는 예제 열기"] --> edit["규칙 탐색기 → 폼 또는 YAML 편집기"]
  edit --> run["모드와 설계 계약 확인 → 분석 실행"]
  run --> pick["검사기에서 결함 선택"]
  pick --> compare["기대와 실제 비교"]
  pick --> debug["반례 디버거에서 최초 위반과 전후 상태 확인"]
  debug --> locate["관련 행동·효과의 YAML 위치"]
  locate --> savedGraph["저장 판본의 의존성 그래프"]
  savedGraph -->|선택한 결함으로 복귀| debug
  compare --> fix["규칙 직접 수정"]
  locate --> fix
  fix --> save["새 판본 저장 → 동일 조건 재검증"]
  save --> diff["이전 실행과 계약별 관측 비교"]
```

1. 화면은 실행 ID, 결함 인덱스, 반례 단계로 선택 대상을 식별한다. 결함을 선택하면 검사기와 디버거가 같은 증거를 읽는다. 단계 이동은 행동 경로를 규칙 탐색기·편집기와 공유한다. [선택 상태](frontend/src/workbench/debugger/selection.ts) · [디버거](frontend/src/workbench/debugger/CounterexampleDebugger.tsx)
2. 자유 탐색에서는 다른 그래프 노드와 원문을 볼 수 있다. 저장 판본과 편집 원문이 일치할 때 관련 경로를 연결한다. 실행 이후 편집한 경우에는 이전 분석임을 표시한다. [저장 판본 그래프](frontend/src/workbench/SavedGraph.tsx) · [규칙 탐색기](frontend/src/workbench/authoring/RuleExplorer.tsx)
3. 저장은 부모 판본에서 새 자식을 만든다. 재검증은 이전 계약·예산으로 새 입력을 분석한다. 최근 두 실행의 증거와 소스 차이를 비교하고, 판본 이력에서는 과거 소스를 복원할 수 있다. [실행 비교](frontend/src/workbench/analysis/compare.ts) · [판본 저장](backend/rulebreak/storage/store.py)

## 규칙 DSL과 분석 파이프라인

RuleBreak의 DSL은 누가 어떤 조건에서 무엇을 변경할 수 있는지 기술한다. `actors`는 참여자, `state`는 공유 또는 참여자별 bool·유한 범위 int·enum, `actions`는 행동의 주체·유한 매개변수·허용 조건·효과다. `terminal`은 종료식, `invariants`는 상태에서 유지해야 할 식, `obligations`는 허용 여부나 전후 관계처럼 검사할 의무를 담는다. 실행 규칙과 의무를 독립적으로 쓸 수 있어, 환불 효과와 환불 계약이 서로 어긋나는지 물을 수 있다. [작성 가이드](docs/rule-modeling.md) · [모델 스키마](backend/rulebreak/dsl/schema.py)

```mermaid
flowchart TD
  src["폼 또는 YAML + 검사할 의무"] --> parse["제한된 YAML 로딩 · 스키마와 식 타입 검사"]
  parse -->|입력 오류| diagnostic["경로·행·열 진단"]
  parse -->|컴파일 성공| init["초기 상태 검사 · 탐색 큐 등록"]
  init --> queue{"확장할 상태가 있는가?"}
  queue -->|있음| step["깊이 확인 · 가능한 행동별 전이 시도"]
  step --> check["허용·거부와 전후 상태에 해당하는 의무 검사"]
  check --> record["위반 경로 복원 · 허용된 새 결합 상태만 등록"]
  record --> queue
  queue -->|큐 소진| finish["깊이 경계 또는 그래프 의무·미적용 의무 확인"]
  step -->|예산 소진| result["발견 · 종료 사유 · 탐색 범위"]
  queue -->|조기 종료 조건 충족| result
  finish --> result
  result --> packet["행동열 재생 · 단계 상세와 기대 결과 → 검사기"]
```

1. **입력을 실행 모델로 만든다.** 로더가 크기·중첩·중복 키를 검사하고 YAML 경로의 위치를 기록한다. 컴파일러는 선언된 변수, 행동 매개변수와 허용 연산으로 식을 바인딩하고 결과 타입을 검사한다. 성공하면 정규화된 모델 지문과 위치표를 얻는다. 문법 파싱에 PyYAML을 사용하며 허용식·타입·진단·실행 의미는 프로젝트가 구현한다. [로더](backend/rulebreak/dsl/source.py) · [컴파일러](backend/rulebreak/dsl/compiler.py) · [식 처리](backend/rulebreak/dsl/expressions.py)
2. **한 행동을 원자적으로 실행한다.** 실행기는 참여자·행동·인자의 가능한 조합을 받아 허용 조건을 검사한다. 모든 조건부 효과와 새 값은 같은 이전 상태에서 평가한다. 유효하면 함께 반영하고 범위 오류가 발생하면 원래 상태를 유지한다. 결과에는 허용 사유와 실제 실행된 효과가 남는다. [상태 표현](backend/rulebreak/engine/types.py) · [전이 엔진](backend/rulebreak/engine/transitions.py)
3. **너비 우선으로 확장한다.** 발견 순서로 저장한 상태 배열과 커서가 큐 역할을 한다. 방문 키에는 실행 상태와 횟수·응답 기한 같은 의무 모니터가 포함된다. 겉으로 같은 잔액이라도 남은 응답 기한이 다르면 별도로 확장한다. 각 행동 시도의 의무를 검사한 뒤 새로 도달한 결합 상태만 부모와 행동을 기록해 큐에 넣는다. 거부된 행동도 권한 계약의 증거가 될 수 있다. [의미 탐색 루프](backend/rulebreak/verify/semantic_v2.py) · [검사 종류](backend/rulebreak/verify/semantic_checks.py)
4. **관측과 종료를 나누어 기록한다.** 위반을 보존한 뒤 다른 의무의 탐색을 계속할 수 있다. 모든 대상에 반례가 있고 추가 관찰이 필요 없는 등 구현의 조기 종료 조건을 충족하면 먼저 반환한다. 깊이 경계의 노드는 더 확장하지 않는다. 상태·시간·전이·증거 예산 소진도 결과에 남는다. 교착은 그 상태의 행동들을 조사한 뒤, 도달 불가나 닫힌 순환은 필요한 그래프를 전개한 뒤 판단한다. 발견 유무와 별개로 `search_extent`를 확인한다. [그래프 검사](backend/rulebreak/verify/semantic_graph.py) · [알고리즘과 적용 한계](docs/algorithms.md)

### A/B 모드의 검사 근거

```mermaid
flowchart TD
  model["같은 실행 모델 · 모델 내부 의무 · 탐색 예산"]
  model --> a["A rules · 불변식과 선언에서 얻는 진행성 검사"]
  model --> b["B intent · 외부 properties 바인딩"]
  b --> opt["include_rule_checks 설정에 따라 규칙 검사 추가"]
  a --> engine["공통 전이 엔진과 의미 탐색"]
  opt --> engine
  engine --> ev["발견 · 증거 · 탐색 범위"]
  engine -->|B의 주 탐색 관측| cov["설계 계약별 검사·위반 횟수"]
```

1. 두 모드 모두 모델 내부의 의무를 검사한다. A에서는 규칙 선언으로 뒷받침할 수 있는 조건을 묻는다. B에서는 설계자가 외부에서 제공한 독립적인 의도까지 검사할 수 있다. [의무 바인딩](backend/rulebreak/dsl/properties.py) · [검사 구성](backend/rulebreak/verify/semantic_checks.py)
2. 같은 실행기가 행동을 시도하고 같은 탐색기가 증거를 구성한다. 결과를 읽을 때는 어떤 근거에서 나온 발견인지, 명시적 의무와 추론된 잠재 위험 중 어느 쪽인지, 어디까지 탐색했는지를 함께 확인한다. [결과 타입](backend/rulebreak/verify/semantic_types.py)

| 질문 | A · 규칙 단독 | B · 설계 의도 |
|---|---|---|
| 검사 근거는 어디에 있나? | 모델 내부 의무·불변식, 종료·승패 선언에 따른 진행성 검사 | 모델 내부 의무와 외부 `properties`. `include_rule_checks`로 불변식 등 규칙 검사도 포함 가능 |
| 예제에서 무엇을 물을 수 있나? | 커넥트 포 모델에 선언한 금색 차례 의무가 실제 행동과 일치하는가? | 행사 모델 밖에서 작성한 “취소 시 1 환불”이 실제 지급과 일치하는가? |
| 결과를 어떻게 읽나? | 반례와 근거, 예산과 종료 사유를 확인한다 | 같은 결과에 의무별 동적 커버리지를 더해 전제가 성립한 범위를 확인한다 |

### 반례와 원인 추적

탐색기가 부모 상태와 선택한 행동을 거슬러 올라가 반례의 행동열을 복원한다. 반례의 프레임에는 단계별 허용·거부와 참여자별 전후 상태가 담긴다. API가 이 수순을 같은 모델에서 다시 실행해 실제 효과와 원문 위치를 보강한다. 원문 위치는 위반과 관련된 선언, 실제 기록자와 읽은 변수로 연결된다. 사용자는 원본 입력과 지문을 붙여 반례 재생을 요청할 수 있다. [반례 구성·검산](backend/rulebreak/verify/semantic_v2.py) · [단계 상세 생성](backend/rulebreak/api/detection_result.py)

원인 후보를 더 조사하면 선택한 증거의 일치 여부를 확인하고, 관측된 행동과 선행 쓰기에서 후보를 좁힌다. 지원하는 개입을 시험하고 제공된 정상 수순의 보존 여부를 조사한다. 결과의 최소성은 시험한 개입 범위에 한정된다. 원인 후보 위치를 보는 것과 인과관계를 입증하는 것은 서로 다른 수준의 증거다. [원인 후보 추적](backend/rulebreak/verify/cause_slice.py) · [개입 분석](backend/rulebreak/verify/cause_analysis.py)

### Finding Explainer와 기대 결과

```mermaid
flowchart TD
  raw["원본 finding<br/>행동열 · 관측값"] --> replay["행동열 재생<br/>효과와 원문 위치"]
  raw --> first["최초 위반 표식 확인"]
  raw --> extract["끝점의 전후 상태와<br/>계약식·관측 대조"]
  replay --> details
  extract -->|값 결정 가능| value["기대값과 실제값<br/>수치 차이"]
  extract -->|여러 값 가능| range["상한·하한·범위<br/>또는 논리 조건"]
  extract -->|근거 부족| missing["원본 증거<br/>추출 제한 사유"]
  value --> details["버전 2 설명 상세"]
  range --> details
  missing --> details
  first --> ui["브라우저에서 증거 지문과<br/>선택 단계 확인"]
  details --> ui
  ui --> text["도메인 표시명으로 제목·설명 구성"]
  text --> show["검사기 비교표 · 관련 규칙과 계약 · 디버거"]
```

1. **증거와 설명의 기준점을 잡는다.** 원본 발견에는 의무 ID·행동열·관측이 있다. API는 실제 재생 프레임과 최초 위반 표식을 제공한다. 디버거는 그 표식으로 이동한다. 기대 결과 계산에는 증거 **끝점**의 전후 프레임을 사용한다. 환불에서는 세 번째 행동이 두 기준점에 모두 해당한다. 초기 상태에서 깨진 의무는 0단계로 표시한다. 도달 불가·닫힌 순환의 그래프 인증서에는 최초 위반 단계가 비어 있을 수 있다. [패킷 조립](backend/rulebreak/api/detection_result.py) · [증거 선택](frontend/src/components/explanation/evidence.ts)
2. **계약이 결정하는 만큼만 해석한다.** 허용 의무는 기대 허용·거부를, 단일 상태 등식은 실행 전 값 등으로 결정할 수 있는 기대값을 준다. 부등식은 경계와 포함 여부를 보존한다. 같은 필드의 양쪽 경계는 범위로, 복합 조건은 논리 관계로 표시할 수 있다. 관측·프레임이 불일치하거나 값을 안전하게 도출할 수 없으면 식이나 제한 사유와 원본 증거를 제공한다. 환불의 `difference`는 실제 4에서 기대 2를 뺀 값이다. [결정적 기대 결과 추출기](backend/rulebreak/api/expectations.py)
3. **같은 증거만 화면에 결합한다.** 브라우저는 발견의 증거 해시와 상세의 해시를 대조한다. 행동·상태·역할 메타데이터를 사용해 제목과 설명을 만들고, 계약과 관련 소스 위치를 검사기에 연결한다. 이 과정은 코드에 정의된 식과 서식을 사용하며 외부 LLM 호출이 없다. [Finding Explainer](frontend/src/components/explanation/findingExplainer.ts) · [검사기](frontend/src/components/explanation/AnalysisResults.tsx)

## 벤치마크 평가 파이프라인

```mermaid
flowchart TD
  cases["공개 평가 사례 · 정상 대조군 · 등록 결함 표적"] --> freeze["입력·정답·적격성 기준·분할과 엔진·예산 고정"]
  freeze --> board["보드게임 공식 E0 · V1과 V2 A/B"]
  freeze --> event["별도 행사 평가 · 개발 계열과 독립 계열"]
  board --> predictions["제품 입력만으로 예측 및 증거 수집"]
  event --> predictions
  predictions --> judge["독립 검사로 반례·인증서 검산 → 등록 표적과 대조"]
  judge --> counts["적중 · 미탐 · 정상 오탐 · 정밀도 집계"]
  counts --> archive["분모 · 입력 지문 · 원시 결과 · 재현 절차 보존"]
  board -.-> gate["벤치마크 성능 목표 미달 → 신규 3게임 봉인 유지"]
```

1. 사례는 정상 규칙과 등록 결함을 포함한다. A 적격 양성은 제품 예측 전에 규칙 자체의 명시 의무나 필연적인 실행 의미에서 해당 표적을 판별할 수 있다고 인증한 사례다. 전체 양성 분모도 함께 보존한다. 공개 보드게임 E0는 V1 182행과 V2 A/B 각 162행으로 총 506행이다. [평가 계약](BENCHMARK_V2.md) · [공개 실행기](scripts/run_public_baseline.py)
2. 행사 평가는 5개 분야 25개 규칙 계열의 75개 모델을 사용했다. 개발 35개와 독립 계열 40개를 나누고 입력·채점 기준을 `a126ac2`에서 동결했다. 고정 엔진 `4dd5ba2`에서 A/B 각각 75개를 실행했다. V2 비교 예산은 깊이 24, 상태 12,000, 전이 시도 1,000,000, 시간 3초다. [행사 평가 사양](docs/optimization/2026-12-05/phase9-event-benchmark/EVENT_BENCHMARK_SPEC.md) · [격리 실행기](docs/optimization/2026-12-05/phase9-event-benchmark/runner/collect.py)
3. 행사 예측과 반복 수집을 동결한 뒤 별도 채점기가 증거를 재생하거나 그래프 인증서를 검산하고 등록 표적과 대조했다. 다른 결함을 찾았어도 등록 표적을 찾았는지는 따로 채점한다. 비용을 제외한 예측과 채점이 두 실행에서 각각 150/150행 일치했다. 반복 측정은 표본 수에 더하지 않는다. 입력·결과 SHA-256 목록, 환경과 명령을 보존한다. [독립 검산](docs/optimization/2026-12-05/phase9-event-benchmark/scoring/independent.py) · [채점](docs/optimization/2026-12-05/phase9-event-benchmark/scoring/grade.py) · [재현 기록](docs/optimization/2026-12-05/phase9-event-benchmark/REPRODUCE.md)

### 분야별 평가 결과

| 동결 엔진의 평가 집합 | A 전체 양성 적중 | B 전체 양성 적중 | 정상 모델의 확정 오탐 A / B |
|---|---:|---:|---:|
| 행사·이벤트 전체 (결함 50, 정상 25) | 15/50 | 41/50 | 0/25 · 0/25 |
| 위 행사 중 독립 계열만 (결함 25, 정상 15) | 7/25 | 21/25 | 0/15 · 0/15 |
| 공개 보드게임 V2 (결함 107, 정상 55) | 28/107 | 28/107 | 0/55 · 0/55 |

**행사.** 75개 모델 중 7개는 공개 운영 자료 일부를 참고했고 68개는 합성했다. 결함 50개는 모두 인위적으로 주입했다. A 사전 적격은 15/15였다. 전체 양성에서는 A가 35개, B가 9개의 표적을 놓쳤다. 사례 정밀도는 A 15/15, B 41/44다. 정상 모델의 확정 오탐이 0이어도 결함 모델에서 다른 표적을 보고하면 사례 정밀도가 낮아질 수 있다. 독립 계열은 개발 계열과 분리했고 수집·채점도 분리했다. 행사 모델 및 변이 작성자가 설계 계약도 작성했으므로 외부 사용자가 작성한 계약에 같은 결과가 나올지는 미측정이다. [행사 평가 보고서](docs/optimization/2026-12-05/phase9-event-benchmark/EVENT_BENCHMARK_REPORT.md) · [미탐 분석](docs/optimization/2026-12-05/phase9-event-benchmark/FAILURE_ANALYSIS.md)

**보드게임.** A 사전 적격은 28/30으로, 전체 양성 28/107과 분모가 다르다. 사례 정밀도는 A 28/39, B 28/35였다. 제출된 증거 검산은 A 48/48, B 40/40이었다. 증거가 재현되는지와 등록 결함을 얼마나 찾았는지는 별도 지표다. 사전 정의한 벤치마크 성능 목표는 충족하지 못했으며 신규 봉인 3게임은 미개봉·미측정이다. 이 성능 평가는 CI의 코드 품질·회귀 검사와 별도로 해석한다. 행사 독립 계열의 결과는 별도의 공개 평가다. [공식 E0 결과](docs/optimization/2026-12-05/phase8/FINAL_EVALUATION.md) · [도메인별 비교](docs/optimization/2026-12-05/phase9-event-benchmark/DOMAIN_COMPARISON.md)

### 테스트와 검증

현재 `main`의 검증 상태는 [main 브랜치 CI 이력](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)에서 커밋과 결과를 함께 확인한다. 아래는 2026-12-05에 완료된 커밋 `e4ada2d`의 macOS 전체 회귀 기록이다. [해당 커밋의 성공한 CI](https://github.com/biabio0503/rulebreaker/actions/runs/47520022767)

| 검증 항목 | 통과 결과 |
|---|---:|
| Python 단위·속성·API 테스트 | 983개 |
| Vitest 프론트엔드 단위 테스트 | 61개 |
| Playwright Chromium 브라우저 테스트 | 204개 |
| 핵심 코드 분기 커버리지 | 3,252/3,708 (87.70%, 기준 85%) |

같은 실행에서 README의 A/B CLI 예제, 코드 형식·타입·정적 검사, OpenAPI 동기화, 프론트엔드 빌드, 라이선스·배포물·소스 ZIP 검사도 통과했다. 위 수치는 명시한 커밋의 기록이며 이후 변경의 통과 여부는 `main` CI 이력에서 확인한다.

Python 단위·속성·독립 오라클 테스트가 전이와 탐색을 검산한다. API 계약 검사는 생성한 응답 스키마와 타입을 확인하고, Vitest는 증거 해시·선택·기대값 표시를, Playwright는 로컬 API에서 편집·재생·저장·재검증 흐름을 확인한다.

**과거 UI 검수.** Phase 13에서 결함 설명·선택·실행 비교 관련 단위 검사 43/43, 1440px Chromium에서 관련 시나리오 13개와 다른 두 화면 폭에서 패널 조작 각 1건을 확인했다. 당시 전체 회귀와 해당 UI 검수의 범위는 검수 기록에 따로 남아 있다. [엔진 테스트](tests/) · [프론트엔드 테스트](frontend/tests/) · [CI 명령](.github/workflows/ci.yml) · [Phase 13 검수](EVALUATION.md#phase-13--최종-uiux-검수)

<details>
<summary>저장소 루트에서 실행하는 개발 검증 명령</summary>

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy backend/rulebreak
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:/tmp/rulebreak-coverage.json
.venv/bin/python scripts/check_core_coverage.py /tmp/rulebreak-coverage.json
(
  set -e
  cd frontend || exit 1
  npm ci --prefix scripts/contracts
  npm run api:check
  npm run format:check
  npm run lint
  npm run typecheck
  npm test -- --run
  npm run build
  npx playwright install chromium
  npx playwright test
)
```

괄호 안의 프론트엔드 명령은 별도 셸에서 실행하고 중간 검사가 실패하면 멈춘다. 종료 후에도 현재 터미널은 프로젝트 루트에 남는다. 브라우저 테스트는 임시 DB와 8011/4173 포트를 사용한다. macOS CI도 같은 Chromium 시나리오를 실행한다. API 스키마 변경 시 `frontend`에서 `npm run api:generate`로 생성물을 갱신한다. 공개 평가의 재실행 명령과 측정 조건은 별도 문서에 있다. [공개 기준선 재현](docs/optimization/2026-12-05/BASELINE.md)

</details>

## 시스템 아키텍처

```mermaid
flowchart TD
  subgraph browser["로컬 브라우저 · React / TypeScript"]
    studio["규칙 편집기 · 판본 선택"]
    panels["Finding Explainer · 검사기<br/>반례 디버거 · 의존성 그래프"]
  end
  subgraph server["로컬 FastAPI"]
    api["API 라우터"]
    semantic["동기 A/B 분석<br/>DSL · 실행 엔진 · 상태 탐색"]
    evidence["계약 검증 · 반례 구성과 재생<br/>기대 결과 추출 · 원인 조사"]
    graphAPI["저장 판본의<br/>의존성 그래프 추출"]
    jobs["hunt 작업 관리자<br/>별도 워커"]
    db[("SQLite<br/>프로젝트 · 판본 · 작업 결과")]
    api --> semantic --> evidence
    api --> graphAPI
    api --> jobs --> db
    api <-->|판본·작업 보고서| db
  end
  studio -->|원문·계약 또는 저장 요청| api
  evidence -->|분석 패킷| panels
  graphAPI -->|노드·간선| panels
```

1. **작성과 표시.** 브라우저에서 규칙 탐색기, 폼·YAML 편집기, 분석 검사기, 반례 디버거가 선택 상태를 공유한다. API 클라이언트는 OpenAPI에서 생성한 스키마로 응답을 검사한다. 그래프의 정적 관계는 백엔드가 계산하며, 브라우저는 선택 노드의 이웃과 현재 반례에서 관측한 효과를 표시한다. [워크스페이스](frontend/src/workbench/Shell.tsx) · [API 클라이언트](frontend/src/api/client.ts) · [의존성 추출](backend/rulebreak/graph/dependencies.py)
2. **의미 분석.** 워크스페이스는 편집 중인 원문과 계약을 한 요청에 넣어 동기식 결과 API를 호출한다. API는 컴파일한 모델과 탐색 결과를 증거 패킷으로 조립한다. 브라우저는 최근 두 실행을 메모리에 보관해 비교하고 JSON·Markdown으로 내보낼 수 있다. [분석 API](backend/rulebreak/api/semantic.py) · [패킷](backend/rulebreak/api/detection_result.py) · [실행 이력과 비교](frontend/src/screens/SemanticPanel.tsx)
3. **판본과 저장 작업.** SQLite에는 프로젝트의 현재 판본, 부모 ID·원문·AST·지문·정상 수순을 가진 불변 판본이 있다. 저장과 복원은 현재 부모를 확인하며 충돌 시 HTTP 409를 반환한다. 별도 `/runs/hunt`는 판본 ID로 보상·불변식 탐색을 예약한다. 워커가 작업 상태·종료 사유·결과를 남기고 보고서 API가 저장 결과와 판본으로 JSON·Markdown을 생성한다. [저장소](backend/rulebreak/storage/store.py) · [작업 관리자](backend/rulebreak/worker/manager.py) · [보고서](backend/rulebreak/api/reports.py)

### 디렉터리 구조

```text
backend/rulebreak/
  dsl/                 YAML 위치표, 스키마, 식 타입 검사와 컴파일
  engine/              상태 표현, 행동 전이와 재생
  verify/              A/B 의미 탐색, 의무별 관측, 증거 검산·원인 조사
  search/ · blame/     보상 경로 탐색과 효과별 차액 추적
  graph/               규칙 의존성과 계약의 정적 참조
  api/                 FastAPI 라우트, 증거 패킷과 기대 결과 추출
  storage/ · worker/   SQLite 판본·실행 저장, 별도 작업 감독
frontend/
  src/workbench/       시작 화면, 탐색기, 패널 간 선택, 실행 비교
  src/components/explanation/   증거 해석, 비교표, 그래프·재생 화면
  src/screens/         규칙 폼, 시뮬레이터, 의미 분석, 판본·보고서
  tests/               Vitest 단위 테스트, Playwright 브라우저 시나리오
examples/              커넥트 포 등 실행 모델과 보존할 정상 수순
benchmarks/            공개 보드게임·합성 평가 자료와 실행 도구
tests/                 Python 코어, API·저장소, 독립 오라클과 회귀
scripts/               공개 평가 실행, 스키마·품질·고지 검증 도구
docs/                  작성·알고리즘·API 가이드, 평가와 실제 UI 증거
LICENSES/              외부 구성 요소의 원문 고지
pyproject.toml · uv.lock          Python 패키지 명세·잠금
frontend/package-lock.json        프론트엔드 의존성 잠금
.github/workflows/ci.yml          CI의 품질·브라우저·배포 고지 검사
```

행사 온보딩은 공개 행사 평가의 특정 모델·계약을 읽고 표시 이름을 덧붙인다. 보드게임 예제는 예제 라이브러리에서 저장 판본으로 연다. [행사 입력 연결](frontend/src/workbench/onboarding/samples.ts) · [예제 카탈로그](backend/rulebreak/api/examples.py)

### 기술 스택

| 분류 | 기술 | 버전 | 사용 목적 | 직접 구현 또는 외부 활용 |
|---|---|---|---|---|
| 백엔드 런타임 | Python | 3.11 기준, 명세 ≥3.11 및 <3.15 | 유한 상태 전이·탐색, 반례와 원인 분석 | 언어·표준 라이브러리 활용, 분석 알고리즘 직접 구현 |
| 로컬 API | FastAPI / Uvicorn | 0.165.1 / 0.55.0 | 요청 검증·OpenAPI / ASGI 서버 | 외부 프레임워크, 라우트·작업 수명 직접 구현 |
| DSL | PyYAML / Pydantic | 6.0.4 / 2.14.4 | YAML 로딩과 데이터 스키마 | 외부 파서·타입 활용, 식 바인딩·실행 의미 직접 구현 |
| 데이터 저장 | SQLite / Python sqlite3 | Python 런타임에 연동, 별도 잠금 없음 | 판본·정상 수순·작업 결과 저장 | 외부 DB, 스키마와 판본 충돌 처리 직접 구현 |
| 프론트엔드 | React / React DOM / TypeScript | 19.3.1 / 19.3.1 / 6.0.3 | 패널 렌더링과 타입 있는 상태 공유 | 외부 도구, 검사기·디버거 직접 구현 |
| 규칙 편집·응답 검증 | react-simple-code-editor / yaml / Ajv | 0.14.1 / 2.9.0 / 8.20.0 | 원문 편집·경로 찾기·응답 스키마 검사 | 외부 라이브러리, 원문·증거 연결 직접 구현 |
| API 타입 생성 | openapi-typescript / TypeScript | 7.13.0 / 5.9.3 | FastAPI OpenAPI에서 프론트엔드 타입 생성 | 외부 생성기, 도메인 모델·생성 스크립트 직접 작성 |
| 시각화 | React / SVG | React 19.3.1, 브라우저 내장 SVG | 선택 노드 주변 읽기·쓰기·실행 관계 | 그래프 배치와 상호작용 직접 구현 |
| 빌드 | Node.js / Vite | 24.x / 8.3.3 | 개발 서버와 정적 번들 | 외부 도구 |
| 테스트 | pytest / Hypothesis / Vitest / Playwright Test | 9.2.0 / 6.170.28 / 5.0.3 / 1.64.1 | 단위·생성 기반 검사, UI·브라우저 회귀 | 외부 러너, 테스트·오라클 직접 작성 |
| 코드 품질 | Ruff / mypy / ESLint / Prettier | 0.17.6 / 2.4.1 / 10.16.0 / 3.9.10 | 형식·타입·정적 검사 | 외부 도구 |
| CI | GitHub Actions checkout / setup-python / setup-node | v7.0.1 / v7.1.0 / v7.2.0 | 잠금 설치, 검사, 빌드, 라이선스 확인 | 외부 액션 SHA 고정, 워크플로 직접 작성 |

패키지 버전은 저장소의 잠금 파일 기준이다. [Python 명세](pyproject.toml) · [uv 잠금](uv.lock) · [프론트엔드 명세](frontend/package.json) · [npm 잠금](frontend/package-lock.json) · [CI 워크플로](.github/workflows/ci.yml) · [SVG 구현](frontend/src/components/explanation/Neighborhood.tsx)

프론트엔드 개발용 TypeScript 6.0.3과 API 타입 생성용 TypeScript 5.9.3은 별도 잠금 환경이다. [타입 생성 도구 명세](frontend/scripts/contracts/package.json) · [생성 도구 잠금](frontend/scripts/contracts/package-lock.json) · [직접·간접 의존성과 배포 고지](THIRD_PARTY_NOTICES.md)

## CLI 및 API

아래 CLI 명령은 `README.md`와 `pyproject.toml`이 있는 프로젝트 루트에서 실행한다. 서버 없이 커넥트 포 예제의 모델 내부 의무를 검사하고 첫 발견의 원인 후보를 JSON으로 확인할 수 있다.

```sh
.venv/bin/python -m rulebreak.verify examples/connect-four-endgame/model.yaml --cause-index 0
```

B 모드는 실행 규칙과 독립 설계 계약을 함께 검사한다. 프로젝트 루트에서 [GUI 작성 실습의 모델](docs/guides/refund-practice/model.yaml)과 [독립 계약](docs/guides/refund-practice/intent.yaml)을 직접 실행한다. [CLI 구현](backend/rulebreak/verify/__main__.py)

이 명령은 행동 3개·계약 1개인 축소 실습 모델을 사용한다. 앞의 [기본 제공 환불 예제](#행사-참가비-환불)는 행동 5개·계약 3개다. 환불 오류와 기대 잔액은 같지만 탐색 수치·커버리지·수정 후 전체 판정은 다르다. 실습에서 취소 효과를 `cash + 1`로 수정하면 이 모델과 계약의 전체 탐색 판정은 `PROVEN`이다. 기본 제공 예제는 별도 계약 `large_bib_deposit`이 미적용이어서 수정 후에도 전체 `INCONCLUSIVE`다. [실습 수정 후 검증](EVALUATION.md#phase-16--작성-실습-재현)

```sh
.venv/bin/python -m rulebreak.verify \
  docs/guides/refund-practice/model.yaml \
  --contract docs/guides/refund-practice/intent.yaml
```

환불 계약 `refund_amount`의 확정 위반과 `apply → pay → cancel`의 반례를 확인할 수 있다. 세 번째 행동에서 직전 잔액은 1, 실제 잔액은 4다. 기대 잔액 2는 계약식 `post_cash == pre_cash + 1`과 직전 잔액에서 계산한다. CLI 결과의 계약 판정 `expected: true`, `actual: false`는 잔액 숫자가 아닌 불리언 값이다. [실습 분석 근거](docs/evidence/phase16/refund-practice-result.json)

예제 폴더의 `contract.json`은 정상 플레이 수순(`goldens`)을 담는 별도 형식이므로 독립 설계 계약과 구분한다.

로컬 HTTP 기본 경로는 `/api/v1`이다. 실행 중인 서버의 OpenAPI JSON에서 요청·응답 스키마 전체를 읽을 수 있다. [OpenAPI](http://127.0.0.1:8000/openapi.json) · [분석 API](docs/analysis-api.md) · [판본·작업·오류 API](docs/api-v1.md)

| 메서드와 경로 (기본 경로 기준) | 입력 → 결과 |
|---|---|
| `POST /validate` | `source` → AST, SHA-256, 원문 위치 또는 진단 |
| `POST /semantic/result?include_violation_step=true&explanation_version=2` | `source`, `contract`, 선택적 `goldens` → 원본 분석과 발견별 단계·기대 결과 |
| `POST /semantic/replay` · `POST /semantic/causes` | 원래 입력과 지문에 결합된 증거 → 재생 일치 여부 또는 원인 후보 |
| `POST /projects/{id}/revisions` · `GET /revisions/{id}/graph` | 원문·부모 ID로 판본 저장, 저장 판본 ID로 정적 노드·간선 조회 |
| `POST /runs/hunt` · `GET /runs/{id}` · `GET /runs/{id}/report` | 판본과 탐색 조건으로 작업 예약 → 상태 확인 → 저장 결과의 보고서 |

## 지원 범위와 한계

- 명시한 참여자, 상태, 유한 행동·인자와 DSL로 표현한 규칙을 검사한다. 예제의 커넥트 포는 마지막 네 칸의 국면이며, 공식 게임 전체나 자연어 규칙서의 모든 의미를 검증하지 않는다. [모델링 범위](docs/rule-modeling.md)
- 확정 결함, 잠재 위험, 미적용 계약, 한도 내 미발견을 각각 표시한다. 도달 공간을 모두 방문해도 작성하지 않은 의도는 확인할 수 없다. 상태 수·전이 수·깊이·시간에 따른 중단은 해당 실행의 분석 범위로 남는다. [제품 지원 범위](docs/submission-preparation/PRODUCT_SCOPE.md)
- 한 행동에서 값을 바꾼 효과와 검산된 경로는 조사 가능한 근거다. 유일한 원인이나 자동 수정의 정당성은 이 정보만으로 결정할 수 없다. 설계자가 직접 수정하고 같은 계약·한도로 새 판본을 재검증한다. [원인 분석](backend/rulebreak/verify/cause_analysis.py)

## 참고자료와 기여

RuleBreak가 작성한 코드·문서·합성 예제에는 MIT License가 적용된다. 저작권자는 Junsuk Lee(2026)다. 배포할 때는 저작권과 허가 고지를 보존한다. 외부 패키지와 자산에는 각 권리자의 조건이 적용된다. 문서 구성 참고, 알고리즘 참고, 직접 구현 범위와 라이브러리별 고지를 출처 문서에서 확인할 수 있다. [MIT 원문](LICENSE) · [참고와 재사용 내역](REFERENCES.md) · [외부 오픈소스 고지](THIRD_PARTY_NOTICES.md) · [고지 원문](LICENSES/)

기여할 때는 재현할 모델, 기대한 상태와 실제 상태, 분석 모드와 한도를 함께 적는다. 규칙 변경은 기존 행동열, API 변경은 OpenAPI 계약, UI 변경은 판본 저장과 재생 경로를 기준으로 검증한다. [기여 가이드](CONTRIBUTING.md) · [변경 이력](CHANGELOG.md) · [기술 자료 안내](docs/submission-preparation/DOCUMENTATION_POLICY.md)
