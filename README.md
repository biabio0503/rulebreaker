# RuleBreak

[![MIT License](docs/third-party/mit-badge.svg)](LICENSE)

RuleBreak는 행사 운영자와 게임 설계자가 작성한 유한 규칙에서 조건이 깨지는 행동 순서를 찾아 재생하는 **오프라인 규칙 디버거**다. 설치 후에는 로컬 브라우저와 백엔드에서 규칙 작성, 시뮬레이션, 분석과 반례 재생을 진행한다. 같은 판본의 규칙서·원인 위치·보고서를 함께 확인할 수 있다.

A 모드는 현재 규칙의 선언과 실행 의미에서 확인할 수 있는 허점을 찾는다. B 모드는 별도로 명시한 설계 의도를 검사한다. 두 모드에서 반례의 발생 조건과 원인 규칙을 확인하고 행동열을 재생할 수 있다. [행사 환불 예제](docs/submission-preparation/PRODUCT_DIRECTION.md) · [지원 기능과 한계](docs/submission-preparation/PRODUCT_SCOPE.md)

Rule Studio의 빈 폼에서 소유자·대상·차례·행동 제한을 정하고, 저장한 판본을 Simulator에서 실행할 수 있다. YAML 가져오기와 폼 편집, 규칙서 미리보기, 지원하는 상태 자료형과 한계는 작성 가이드에 예시와 함께 설명한다. [규칙 작성 가이드](docs/rule-modeling.md)

## 설치 및 실행

제출 준비 브랜치 `feature/submission-polish`를 체크아웃하고, `pyproject.toml`이 있는 폴더에서 시작한다. Python 3.11과 Node.js 24, npm이 필요하다. 아래는 macOS 또는 Linux용 명령이다. 이미 uv가 있다면 처음 두 줄을 건너뛰고 `.bootstrap/bin/uv` 대신 `uv`를 사용할 수 있다.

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

탐색이 끝난 이유와 범위를 결과에서 확인한다. 제한에 도달하면 더 깊은 상태의 위반은 미확인이다. 행사 평가에서 규칙 단독은 결함 15/50개, 설계 계약 제공 시 41/50개를 찾았다. 공개 보드게임 V2는 각 모드에서 28/107개였다. [예제의 시작 위치와 공식 자료](examples/README.md) · [규칙 작성 가이드](docs/rule-modeling.md) · [분야별 평가와 한계](docs/optimization/2026-12-05/phase9-event-benchmark/DOMAIN_COMPARISON.md)

## 결함 중심 워크스페이스

환불 예제 또는 프로젝트에서 **분석 실행**을 누르면 오른쪽 **발견** 탭에 확정 결함과 잠재 위험이 구분되어 표시된다. 항목을 선택하면 기록된 설명·적용 조건·행동 순서·기대 판정과 실제 판정, 원인 후보를 확인할 수 있다. 아래 반례 디버거는 기록된 최초 위반 단계에서 열리며 단계 이동 시 관련 YAML 위치가 바뀐다. **관련 설계 계약 열기**와 **의존성 그래프에서 확인**으로 근거를 따라가고, 직접 규칙을 수정한 뒤 **동일 조건 재검증**으로 비교한다. 입력을 변경하면 이전 분석이라는 표시가 나타난다.

기대 판정과 상태 변화는 엔진이 기록한 값이며, 설명 계층은 없는 반례나 수치를 만들지 않는다. 표시된 원인 위치는 검토 후보이며 분석 결과만으로 원인이 확정되는 것은 아니다. 그래프는 저장 판본을 기준으로 하며 현재 편집본과 다르면 저장이 필요하다. 탐색 완료와 입력된 계약의 검사 범위는 모든 설계 의도의 완전한 검증을 뜻하지 않는다.

## 설계 계약의 검증 범위

Rule Studio에서 **규칙 검증 V2 → 설계 의도**를 선택해 독립 의도를 입력하고 **현재 규칙 검사**를 실행한다. **설계 계약 커버리지**에서 실제로 검사한 행동·상태 변수, 추가 계약을 검토할 영역, 탐색 한도로 남은 의무를 확인한다. 각 의무를 펼치면 전제 성립·적용·실제 검사·위반 횟수와 정적 참조 관계를 볼 수 있다. 동일한 정보가 Markdown과 JSON 보고서, `POST /api/v1/semantic/analyze` 응답의 `contract_coverage`, `POST /api/v1/semantic/result?explanation_version=2` 응답의 `analysis.contract_coverage`에 담긴다.

서버 없이 모델 YAML과 Studio에서 내보낸 설계 의도 파일로도 실행할 수 있다. 설계 의도 YAML 또는 JSON은 최상위 `properties` 배열을 갖는다. 선택적으로 `bounds`에서 Studio와 같은 탐색 한도를 지정할 수 있다.

```sh
.venv/bin/python -m rulebreak.verify model.yaml --contract intent.yaml
```

검증 목록은 해당 행동·변수에 대한 계약 조건을 한 번 이상 검사한 범위다. 높은 커버리지에서도 계약이 명시하지 않은 결함이나 탐색하지 못한 조건이 남을 수 있다.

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

공개 벤치마크는 Git 사본에서 새 결과 디렉터리를 지정해 실행한다. 기존 150개와 교체 전 32개를 포함한 V1, 기존 교차 입력과 공개 신규 입력을 포함한 V2 A·B를 합쳐 506회다. [평가 계약](BENCHMARK_V2.md) · [실행 환경 및 결과](docs/optimization/2026-12-05/BASELINE.md)

```sh
.venv/bin/python scripts/run_public_baseline.py all --out /tmp/rulebreak-public-fresh --revision HEAD --jobs 1
```

브라우저 테스트는 별도의 임시 데이터베이스와 8011/4173 포트를 사용한다. CI용 Linux에서는 Chromium 설치 명령에 `--with-deps`를 추가한다.

[기술·검증 자료 안내](docs/submission-preparation/DOCUMENTATION_POLICY.md) · [기여 방법](CONTRIBUTING.md) · [변경 이력](CHANGELOG.md)

## 출처 및 배포 상태

직접 구현한 부분에는 규칙 언어의 실행 의미, 유한 상태 탐색, 기여도 비교, 원인 추적과 반례 재생이 있다. 외부 라이브러리의 버전, 출처, 라이선스와 사용 범위는 [의존성 고지](THIRD_PARTY_NOTICES.md)에 있다. RuleBreak가 직접 작성한 코드와 문서, 합성 예제에는 MIT License가 적용된다. 저작권자는 Junsuk Lee(2026)다. 복사·수정·배포할 때 저작권 문구와 허가 고지를 보존한다. 외부 구성 요소는 각각의 원래 조건을 따른다. [MIT 원문](LICENSE) · [구현 및 참고 출처](REFERENCES.md) · [원저작자 고지](LICENSES/)


상태 키, 다중 행위자 비교, 재현 축소와 계산 비용은 [알고리즘 설명](docs/algorithms.md)에서 확인할 수 있다.

의존성을 변경한 뒤에는 저장소 루트에서 `.venv/bin/python scripts/oss_inventory.py --check`를 실행한다. 소스 ZIP과 브라우저·Python 배포물의 고지를 검사하는 명령은 [라이선스 검증 절차](THIRD_PARTY_NOTICES.md#재생성-및-배포-검사)에 있다.

파일 CLI에서 규칙 단독 검사는 `python -m rulebreak.verify model.yaml`로 실행한다. `--contract intent.yaml`은 Studio와 같은 명시 의무 문서를 받는다. 두 모드에서 `--symmetry`는 도달 가능한 형제 행동을 비교하고, `--cause-index 0`은 첫 번째 발견의 원인 후보와 개입 근거를 출력한다. 예제 폴더의 `contract.json`에는 보존할 정상 플레이 수순(goldens)이 들어 있다.
