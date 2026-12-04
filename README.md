# RuleBreak

[![MIT License](docs/third-party/mit-badge.svg)](LICENSE)

RuleBreak는 보드게임 설계자가 직접 작성한 규칙을 실행하고, 예상과 다른 수가 왜 가능했는지 조사하는 **오프라인 규칙 디버깅 IDE**다. 설치 후에는 로컬 브라우저와 백엔드에서 규칙 작성, 시뮬레이션, 분석과 반례 재생을 진행한다. 같은 판본의 규칙서·원인 위치·보고서를 함께 확인할 수 있다.

공개 C 모드에서 명시한 의무 위반으로 등록 결함을 탐지한 사례는 **38/107**, 정상 사례 오탐은 **0/55**였다. 별도로 자동 상태 관측까지 재생해 등록 결함의 결과를 확인한 사례는 **99/107**이고, 그중 개발 분할 밖에서는 **37/43**이었다. 정상 사례 55개 중 27개에서도 추가 차이가 관찰됐다. 기존 V2 성능 게이트는 미달했고, 봉인된 신규 게임 3종의 일반화 성능은 미측정이다. 공개 집중 모드의 실행 시간 P95는 수정 전 253.0ms에서 수정 후 298.5ms로 늘었다. [공식 채점과 실행 비용](docs/optimization/C_STATE_DEADLINE.md) · [관측의 판정 기준](docs/optimization/C_STATE_OBSERVATIONS.md) · [기존 게이트 평가](docs/optimization/FINAL_EVALUATION.md)

Rule Studio의 빈 폼에서 소유자·대상·차례·행동 제한을 정하고, 저장한 판본을 Simulator에서 실행할 수 있다. YAML 가져오기와 폼 편집, 규칙서 미리보기, 지원하는 상태 자료형과 한계는 작성 가이드에 예시와 함께 설명한다. [규칙 작성 가이드](docs/rule-modeling.md)

## 설치 및 실행

소스 ZIP을 풀거나 [제출 브랜치](https://github.com/biabio0503/rulebreaker/tree/submission/c-state-final)를 복제한 뒤, `pyproject.toml`이 있는 폴더에서 시작한다. Python 3.11과 Node.js 24, npm이 필요하다. 아래는 macOS 또는 Linux용 명령이다. 이미 uv가 있다면 처음 두 줄을 건너뛰고 `.bootstrap/bin/uv` 대신 `uv`를 사용할 수 있다.

```sh
python3.11 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.13.12
.bootstrap/bin/uv sync --locked --extra dev --python python3.11
npm ci --prefix frontend
```

두 터미널을 같은 저장소 루트에 열어 각각 실행한다.

```sh
.venv/bin/uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000
```

```sh
npm run dev --prefix frontend
```

브라우저에서 [로컬 워크스페이스](http://127.0.0.1:5173)를 연다. [API 상태](http://127.0.0.1:8000/api/v1/health)에서 서버 상태를 확인할 수 있다. 기본 데이터 파일은 루트의 `rulebreak.sqlite3`이다. 다른 위치에 저장하려면 서버를 시작할 때 `RULEBREAK_DB_PATH`를 지정한다. 두 서버는 각 터미널에서 Ctrl+C로 종료한다.

## 첫 분석 · 커넥트 포의 차례 오류

1. **Dashboard**에서 **커넥트 포 · 마지막 네 칸** 예제를 연다. 시작 위치는 빨강 차례다. 빈 프로젝트를 선택하면 참여자·상태·행동·승패를 직접 정의할 수 있다.
2. **Rule Studio**에서 폼과 YAML을 바꾸어 보며 같은 규칙의 조건과 효과를 확인한다. 규칙서 미리보기에서 이를 문장으로 읽는다. 입력 오류가 있으면 표시된 위치를 고쳐 다시 검증한다. Studio에서 YAML을 가져오거나 내보낼 수 있다.
3. **Simulator**에서 참여자와 행동을 선택해 실행하고 허용·거부 및 전후 상태를 본다. 예제에는 금색이 자신의 차례보다 먼저 둘 수 있는 오류가 들어 있다.
4. Studio의 의미 검증에서 **입력 규칙**을 선택하고 **현재 규칙 검사**를 누른다. 첫 수의 반례에서 기대한 차례와 실제로 허용된 수를 대조한다. **재생할 단계**에서 각 수의 참여자·대상·효과와 전후 상태를 확인하고, **행동열 다시 재생**으로 엔진에 같은 반례를 재검증한다. 원인 규칙을 열어 해당 조건을 확인하고 **Rule Graph**에서 행동이 읽고 쓰는 상태를 따라간다.
5. 규칙을 직접 바꿀 때는 새 판본으로 저장하고 같은 조건으로 다시 실행한다. **Version History**에서 이전 판본을 비교·복원할 수 있다. 의미 검증 결과의 내보내기를 이용하면 사용한 입력, 탐색 범위와 반례를 JSON으로 보관할 수 있다. **Report**에서는 저장한 탐색 실행을 선택해 보고서를 확인한다.

| 조사할 내용 | 선택할 분석 모드 |
|---|---|
| 규칙 자체의 조건을 위반하는 행동이 있는가? | 규칙 단독 A. 현재 모델의 명시적 의무와 불변식을 검사한다. |
| 별도로 정한 게임 설계 의도가 지켜지는가? | 설계 의도 B. 근거와 검증 조건을 입력한다. |
| 특정 판본과 지정한 동작이 같은가? | 정상 기준 C. 기준 YAML과 비교할 관측, 허용 차이를 입력한다. |

탐색이 끝난 이유와 범위를 결과에서 확인한다. 제한에 도달하면 더 깊은 상태의 위반은 미확인이다. 후속 탐지 성능 평가에는 이전의 실제 게임·입력 모드별 결과와 원래 분모를 사용한다. [예제의 시작 위치와 공식 자료](examples/README.md) · [규칙 작성 가이드](docs/rule-modeling.md) · [공개 평가와 한계](benchmarks/v2/results/structured-integrated-7e1d7d3/README.md)

## C 모드 예제 · 모노폴리의 주택 매도

1. Dashboard에서 **새 프로젝트**를 만들고 Studio의 **YAML** 편집기에 후보 판본의 내용을 붙여 넣는다. [후보 YAML](benchmarks/mutations/8197f37c2d85ede0.yaml)
2. **규칙 검증 V2**를 펼쳐 **정상 기준과 판본 정책**을 선택하고 **비교할 판본의 YAML**에 정상 판본을 붙여 넣는다. **일치 필수 항목**에 `permission, terminal, reward`를 입력하고 **추가 상태 관찰**은 **관련 상태 자동 관찰**로 둔다. [정상 YAML](benchmarks/games/monopoly/model.yaml)
3. **탐색 자원 한도**에서 **최대 전이 수**를 `1000000`으로 설정하고 **현재 규칙 검사**를 누른다. **확정 결함**에 표시된 `permission`은 명시한 행동 허용 조건이 두 판본에서 달랐다는 뜻이다. **행동열 다시 재생**을 누르면 **규칙에서 반례 재생 확인**이 표시된다.
4. **추가로 관찰된 상태 차이**에서 `indiana · 2수 · sell_indiana · kentucky = 4`를 선택하고 **두 판본에서 관찰 수순 재생**을 누른다. 켄터키에 지은 다음 인디애나 주택을 팔면 후보판은 매도를 허용해 3채에서 2채가 되고, 정상판은 거부해 3채를 유지한다. 이 항목은 공식 경고와 별도로 재생한 상태 변화다. [화면](docs/evidence/c-observations/example/monopoly.png) · [두 판본의 재생값](docs/evidence/c-observations/example/monopoly-ui.json) · [Studio 보고서](docs/evidence/c-observations/example/monopoly.md)

## 구성과 테스트

`backend/rulebreak/dsl`은 YAML을 타입이 있는 유한 모델로 변환한다. `engine`은 한 행동의 조건과 효과를 동일한 이전 상태에서 평가한다. `search`, `blame`, `verify`, `graph`가 탐색, 원인 분석, 의미 검증과 의존성 그래프를 구현한다. FastAPI, SQLite, 별도 worker 프로세스는 이 코어를 호출한다. React/TypeScript 화면은 로컬 API를 사용한다.

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy backend/rulebreak
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:/tmp/rulebreak-coverage.json
.venv/bin/python scripts/check_core_coverage.py /tmp/rulebreak-coverage.json
cd frontend
npm ci --prefix scripts/contracts
npm run api:check
npm run format:check
npm run lint
npm run typecheck
npm test -- --run
npm run build
npx playwright install chromium
npx playwright test
```

OpenAPI 계약을 수정한 경우 `frontend`에서 `npm run api:generate`를 실행해 생성물을 갱신한다. 벤치마크와 커밋 파일 검사는 Git 이력을 사용한다. Git으로 복제한 사본의 루트에서 `.venv/bin/python scripts/benchmark.py` 및 `.venv/bin/python scripts/audit_tree.py`를 실행한다. 이 벤치마크는 보존된 보상 예제 3개의 고정 계약을 다섯 번씩 재실행한다. 실제 보드게임 국면의 독립 검사는 [보드게임 검사 기록](docs/audit/BOARDGAME_TEST_REPORT.md)에 있다.

공개 예측·채점 668건을 다시 검사하려면 Git 복제본의 루트에서 아래 명령을 실행한다. 소스 ZIP에서는 Studio와 예제를 그대로 실행할 수 있다. Git 이력이 필요한 개발자 검사는 커밋 파일 감사, Git 판본을 지정하는 벤치마크 및 아래 대조 절차다.

```sh
out=$(mktemp -d)
PYTHON="$PWD/.venv/bin/python" sh docs/evidence/public-recall/run.sh HEAD "$out/official"
.venv/bin/python docs/evidence/public-recall/compare.py docs/evidence/c-deadline/fix-official "$out/official" > "$out/comparison.json"
.venv/bin/python - "$out/comparison.json" <<'PYTHON'
import json, sys
with open(sys.argv[1]) as source:
    result = json.load(source)
panels = result["panels"].values()
assert sum(p["rows"] for p in panels) == 668
assert all(p["identical_non_time_predictions"] == p["identical_non_time_grades"] == p["rows"] for p in panels)
assert not any(result["changes"].values())
print("668/668 predictions and 668/668 grades matched")
PYTHON
```

브라우저 테스트는 별도의 임시 데이터베이스와 8011/4173 포트를 사용한다. CI용 Linux에서는 Chromium 설치 명령에 `--with-deps`를 추가한다.

[요구사항](SPEC.md) · [작업 계획](PLAN.md) · [품질 기준](RUBRIC.md) · [개발 현황](PROGRESS.md) · [검증 기록](EVALUATION.md) · [기여 지침](AGENTS.md)

## 출처 및 배포 상태

직접 구현한 부분에는 규칙 언어의 실행 의미, 유한 상태 탐색, 기여도 비교, 원인 추적과 반례 재생이 있다. 외부 라이브러리의 버전, 출처, 라이선스와 사용 범위는 [의존성 고지](THIRD_PARTY_NOTICES.md)에 있다. RuleBreak가 직접 작성한 코드와 문서, 합성 예제에는 MIT License가 적용된다. 저작권자는 Junsuk Lee(2026)다. 복사·수정·배포할 때 저작권 문구와 허가 고지를 보존한다. 외부 구성 요소는 각각의 원래 조건을 따른다. [MIT 원문](LICENSE) · [구현 및 참고 출처](REFERENCES.md) · [원저작자 고지](LICENSES/)

이 제출판은 제품 수정 `3887749`와 측정 기록 `450668d`를 포함한다. [RuleBreak 제출본](https://github.com/biabio0503/rulebreaker/tree/submission/c-state-final)

상태 키, 다중 행위자 비교, 재현 축소와 계산 비용은 [알고리즘 설명](docs/algorithms.md)에서 확인할 수 있다.

의존성을 변경한 뒤에는 저장소 루트에서 `.venv/bin/python scripts/oss_inventory.py --check`를 실행한다. 소스 ZIP과 브라우저·Python 배포물의 고지를 검사하는 명령은 [라이선스 검증 절차](THIRD_PARTY_NOTICES.md#재생성-및-배포-검사)에 있다.
