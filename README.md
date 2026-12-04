# RuleBreak

[![MIT License](docs/third-party/mit-badge.svg)](LICENSE)

동아리 운영자나 게임 디자이너가 자신이 설계한 규칙에서 **같은 기여에 서로 다른 보상이 지급되는 행동 경로**를 찾아 재생하고, 정상 보상을 지키는 수정을 검증하는 로컬 IDE다. 샘플 3개와 기본 분석 전체가 네트워크 연결이나 API 키 없이 동작한다. 첫 설치에는 의존성 다운로드가 필요하다.

![RuleBreak의 동아리·퀘스트·봉사 예제가 표시된 워크스페이스](docs/evidence/round-9/dashboard-1280.png)

## 설치 및 실행

소스 ZIP을 풀거나 개발 브랜치의 사본을 연 뒤, `pyproject.toml`이 있는 폴더에서 시작한다. Python 3.11과 Node.js 24, npm이 필요하다. 아래는 macOS 또는 Linux용 명령이다. 이미 uv가 있다면 처음 두 줄을 건너뛰고 `.bootstrap/bin/uv` 대신 `uv`를 사용할 수 있다.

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

## 첫 분석

1. Dashboard에서 **동아리 출석** 예제를 연다. Rule Studio에서 가입, 탈퇴, 출석 행동 및 보호 시나리오를 확인한다. 변경한 초안은 명시적으로 저장해야 새 버전이 된다.
2. Simulator에서 가입 후 출석을 세 번 실행한다. 출석 점수 30과 보너스 20을 합해 50점이 된다.
3. Exploit Hunter에서 기본 깊이 8로 탐색한다. 출석 횟수 3회와 최종 가입 상태가 같은 경로에서 정상 50점, 재가입을 포함한 경로 90점이 나온다. Replay에서 한 번의 행동 삭제로 더 줄일 수 없는 경로와 지급 규칙별 차액을 확인한다.
4. Rule Graph에서 보상을 지급하는 규칙과 상태 변수를 선택해 원문으로 이동한다. Patch Lab에서 후보별 잔여 격차, 정상 실패, 보상 손실, 편집 비용을 비교한다. 동아리 예제의 평생 1회 조건은 3회 출석 50점을 보존한다.
5. Verification에서 고정 시나리오와 기존 반례 재생, 같은 범위의 새 탐색 결과를 확인한다. PASS 후보에서 명시적으로 적용하면 새 revision이 생긴다. Version History에서 이전 버전과 비교하거나 복원할 수 있다.
6. Report에서 실행을 선택해 JSON이나 Markdown을 다운로드한다. 규칙·결과 해시, 엔진 버전, 탐색 범위와 연결된 검증 기록이 포함된다.

![실제 탐색에서 관측된 보상 격차와 경로](docs/evidence/round-11/hunter-1440.png)

| 합성 모델 | 정상 / 대안 보상 | 같은 기여를 고정하는 기준 | 설계자가 검토할 수정 |
| --- | --- | --- | --- |
| 동아리 출석 | 50 / 90 | 출석 3회 | 환영 보너스를 평생 1회로 제한 |
| 퀘스트 영수증 | 15 / 105 | 퀘스트 1회 완료 | 영수증 재발급 시 중복 지급 제거 |
| 봉사 포인트 | 13 / 13인 대표 경로, 범위 내 최대 차이 0 | 서가 정리와 멘토링을 별도 집계 | 28개 비교 가능한 기여 조합에서 격차 없음 |

기본값은 깊이 8, 고유 상태 50,000개, 탐색 시간 10초다. 범위 안에서도 최고 정상 보상을 계산할 비교군이 없거나 예산에 도달하면 미확인으로 남는다. PASS는 명시한 규칙·정상 시나리오·탐색 범위에만 적용된다. [세 예제의 기대값](examples/README.md)과 [독립 전수 열거·Z3 대조](docs/evidence/round-1/comparison/README.md)를 함께 볼 수 있다.

동아리 사례의 실제 검증 보고서에는 수정 전 최대 격차 40점, 이전 반례 네 쌍의 재생, 보호 시나리오 다섯 건의 결과와 수정 후 탐색 범위가 담겨 있다. [Markdown 보고서](docs/evidence/round-13/club-verification.md) · [같은 실행의 JSON](docs/evidence/round-13/club-verification.json) · [패치 후보 비교 화면](docs/evidence/round-12/patch-1440.png)

## 실제 보드게임 검증 결과

Rule Studio에서 **자연어 초안**을 열고 “공용 창고에는 돌 7개가 있다. 한 번에 돌을 1개 또는 3개 가져간다. 남은 돌보다 많이 가져갈 수 없다. 마지막 돌을 가져가면 게임이 끝난다.”를 입력한다. 후보의 동작을 확인해 편집기에 반영한다. **보드게임 의미 검증**에서 입력 규칙만 분석하거나, 설계 의도(불변조건·권한·전이·응답 기한·종료 가능성) 또는 별도의 정상 기준 YAML을 제공한다. 경고의 **반례 재생**에서 행동별 상태와 소스 위치를 확인한다. 수정 후보에는 사용자 시나리오 수와 재검증 범위가 표시된다. 수정안을 편집기에 적용한 다음 재분석하고 버전을 저장한다. [지원 문형과 한계](docs/board-language.md) · [실제 수정 화면](docs/evidence/round-18/board-repair-1440.png)

공식 규칙에서 모델링한 10게임·결함 100건·정상 50건의 **규칙 단독 분석**은 원인 재현 33/100, 경고 정밀도 38/52(73.1%), 사례 정밀도 33/38(86.8%), F1 47.8%, 정상 오탐 0/50이었다. 자동 수정은 11/100이다. 제안한 후보 전체의 정상 행동 검사는 98/115였고, 기준과 동작이 일치한 후보 11개는 55/55였다. 기존 최종 게임 2종은 후속 회귀에 편입했다. 고정 채점기의 네 경고와 깊이 8에서 원인 재현이 가능한 최대치는 37/100이다. [기준 측정](benchmarks/reports/iteration-baseline.md) · [독립 상한 감사](benchmarks/reports/historical-ceiling.md) · [규칙 단독 수정의 원본 측정](benchmarks/results/board-iteration3/strict-summary.json)

**자연어 변환**은 주평가의 한국어·영어 단일 절 20개 중 8개에서 실행 의미가 일치했다. 12개는 미지원이다. 강제 버림에서는 원인과 대상의 원문 이름이 각각 실행 매개변수에 저장된다. Simulator와 보호 시나리오 편집기에서 해당 이름으로 선택할 수 있다. 별도로 동결한 자유 서술 24개의 의미 변환은 0/24였다. [원문 20건 채점](benchmarks/results/board-round22/original-language/summary.json) · [명사 대응과 사용 예](docs/board-language.md) · [독립 자유 서술 시험](benchmarks/experiments/prose-paraphrases/README.md)

참가자별 자원, 선공, 수량 범위와 승리 조건을 명시한 국면을 한국어·영어로 작성할 수 있다. 설계 의도가 깨지면 Studio가 판정에 사용한 실제 값과 그 값을 만든 이전 행동을 보여준다. 별도로 동결한 자유 서술 시험에서는 명세가 충분한 24문장 모두 실행 후보를 만들지 못했다. 문형 예시와 독립 시험의 분모를 따로 공개한다. [참가자별 자원 예제](docs/board-language.md) · [32문장 독립 평가](benchmarks/experiments/prose-paraphrases/README.md)

**정상 기준 비교**에서는 128개의 최단 행동 차이를 독립적으로 재생했다. 정상 50건 중 28건에도 차이가 있었다. 기준을 제공한 자동 수정은 92/100건이 성공했고, 그 후보에서 정상 경로 460/460개를 보존했다. **설계 의도 검증**에서 응답 기한을 조사한 독립 합성 국면의 판정과 최단 반례 길이는 30/30 일치했다. 새로운 실제 게임 3종은 최종 평가를 위해 봉인돼 있다. [기준 비교](benchmarks/reports/reference-mode.md) · [기준 제공 수정](benchmarks/reports/reference-repair.md) · [시간 의도](benchmarks/reports/intent-temporal.md) · [최종 평가 절차](benchmarks/reports/heldout-protocol.md)

오델로에서 흰색의 유일한 패스가 턴을 넘기지 않는 변이를 입력하면 Hunter가 같은 국면으로 돌아오는 한 수를 찾아낸다. **상태 변화 재생**을 눌러 단계별 상태와 효과를 확인할 수 있다. 모노폴리에서는 세 부지에 집을 지은 뒤 호텔로 교환할 때 은행의 집 네 채가 사라지는 결함을 재현했다. [대표 사례와 화면](benchmarks/reports/boardgames.md) · [공식 판본](benchmarks/SOURCES.md) · [재실행 방법](benchmarks/README.md)

## 구성과 테스트

`backend/rulebreak/dsl`은 YAML을 타입이 있는 유한 모델로 변환한다. `engine`은 한 행동의 조건과 효과를 동일한 이전 상태에서 평가한다. `search`, `blame`, `patch`, `verify`, `graph`가 도메인 알고리즘을 구현한다. FastAPI, SQLite, 별도 worker 프로세스는 이 코어를 호출한다. React/TypeScript 화면은 로컬 API를 사용한다.

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy backend/rulebreak
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:/tmp/rulebreak-coverage.json
.venv/bin/python scripts/check_core_coverage.py /tmp/rulebreak-coverage.json
cd frontend
npm run lint
npm run typecheck
npm test -- --run
npm run build
npx playwright install chromium
npx playwright test
```

OpenAPI 계약을 수정한 경우 `frontend`에서 `npm ci --prefix scripts/contracts` 후 `npm run api:generate`를 실행한다. `npm run api:check`는 생성물의 동기화를 검사한다. 벤치마크와 커밋 파일 검사는 Git 이력을 사용한다. Git으로 복제한 사본의 루트에서 `.venv/bin/python scripts/benchmark.py` 및 `.venv/bin/python scripts/audit_tree.py`를 실행한다. 상세 측정은 [검증 기록](EVALUATION.md)에 있다.

브라우저 테스트는 별도의 임시 데이터베이스와 8011/4173 포트를 사용한다. CI용 Linux에서는 Chromium 설치 명령에 `--with-deps`를 추가한다.

[요구사항](SPEC.md) · [작업 계획](PLAN.md) · [품질 기준](RUBRIC.md) · [개발 현황](PROGRESS.md) · [검증 기록](EVALUATION.md) · [기여 지침](AGENTS.md)

## 출처 및 배포 상태

직접 구현한 부분은 규칙 언어의 의미, 기여도 비교 탐색, 재현 축소, 후보 생성과 보존 검증이다. 외부 라이브러리의 버전, 출처, 라이선스와 사용 범위는 [의존성 고지](THIRD_PARTY_NOTICES.md)에 있다. RuleBreak가 직접 작성한 코드와 문서, 합성 예제에는 MIT License가 적용된다. 저작권자는 Junsuk Lee(2026)다. 복사·수정·배포할 때 저작권 문구와 허가 고지를 보존한다. 외부 구성 요소는 각각의 원래 조건을 따른다. [MIT 원문](LICENSE) · [구현 및 참고 출처](REFERENCES.md) · [원저작자 고지](LICENSES/)

검증한 구현은 GitHub 개발 브랜치에 있다. [biabio0503/rulebreaker · codex/dev](https://github.com/biabio0503/rulebreaker/tree/codex/dev). 자연어 문형과 선택적 로컬 모델 설정은 [초안 작성 안내](docs/drafting.md)에 있다.

상태 키, 다중 행위자 비교, 1-minimal 재현, Pareto 순위와 계산 비용은 [알고리즘 설명](docs/algorithms.md)에서 확인할 수 있다.

의존성을 변경한 뒤에는 저장소 루트에서 `.venv/bin/python scripts/oss_inventory.py --check`를 실행한다. 소스 ZIP과 브라우저·Python 배포물의 고지를 검사하는 명령은 [라이선스 검증 절차](THIRD_PARTY_NOTICES.md#재생성-및-배포-검사)에 있다.
