# 원인 규칙과 발생 조건 설명 개선 결과

2026-12-04 KST. 비교 기준은 재현율 개선을 마친 `aabf566`이다. 같은 공개 개발·검증 입력 132개에서 V1 120회와 V2 396회를 새로 실행했다. A는 후보 규칙, B는 후보 규칙과 독립 의무, C는 두 판본과 비교 정책을 받았다. 제품은 실행과 DSL 평가로 설명을 생성한다. 평가자는 예측을 동결한 뒤 등록 편집과 표적을 열어 독립 실행기로 채점했다. [기존 실패 분석](FAILURE_ANALYSIS.md) · [설명 과제](EXPLANATION_BACKLOG.md) · [정밀도 기준](PRECISION_RESULT.md) · [직전 재현율 기준](RECALL_RESULT.md)

## 원인 식별

**공개 V2에서 등록 원인 집합을 정확히 식별한 비율은 탐지 성공 기준 37.21%에서 51.16%로 올랐다. 목표 90%에는 미달했다.** 기준 판본을 받은 C에서는 탐지한 32건 모두 맞았다. 관측된 발생 조건의 화면·보고서 설명은 78.15%에서 100%로 올랐다. 측정한 최종 백엔드 SHA-256은 `9ee4db5b8b2fe1e662383a9f0167cb3c7ed5ca0a96369c7d5857ccb3e779e3f5`다. [예측 동결 지문](../evidence/explanation-result/crosswalk-dev/freeze.json)

| 모드 | 탐지 성공 사례 중 원인 정확, 전 → 후 | 전체 양성 중 원인 정확, 전 → 후 |
|---|---:|---:|
| A 규칙 단독 | 1/27 → 2/27 (7.41%) | 1/87 → 2/87 (2.30%) |
| B 독립 설계 의도 | 10/27 → 10/27 (37.04%) | 10/87 → 10/87 (11.49%) |
| C 기준 판본 | 21/32 → 32/32 (100%) | 21/87 → 32/87 (36.78%) |
| **사례×모드 합계** | **32/86 → 44/86 (51.16%)** | **32/261 → 44/261 (16.86%, 이전 12.26%)** |
| **고유 결함, 세 모드 중 하나 이상** | **25/59 → 36/59 (61.02%)** | **25/87 → 36/87 (41.38%, 이전 28.74%)** |

직전 재현율 개선 전 실패 대장의 32/84와 현재 기준선 32/86 사이에는 새로 탐지한 사례×모드 두 건이 있다. 기존 정확 집합 적중 손실은 0건이며, 추가 적중은 A 1건과 C 11건이다. 44건 가운데 32건은 판본 치환으로 검증한 경로 집합, 12건은 A/B에서 출력한 후보가 사후에 등록 경로와 정확히 일치한 경우다.

한 사례의 모든 등록 표적을 재현한 뒤, 적중한 경고들이 지목한 후보 YAML 경로의 합집합을 등록 편집 집합과 정확히 비교했다. 여분 경로, 누락, 상위·하위 경로의 차이도 실패로 센다. 아래 경로 단위 비교에서 적중·여분·누락은 각각 그 두 집합의 교집합과 양방향 차집합 크기의 합이다. 관련 위치에는 의무를 읽거나 상태를 전달한 정상 규칙도 들어갈 수 있다. [개선 전 채점](../evidence/explanation-result/public-before.json) · [개선 후 채점](../evidence/explanation-result/public-after.json) · [고정 채점 코드](../../benchmarks/v2/adjudicate.py)

| 등록 편집 경로와 비교한 출력 | 적중 / 여분 / 누락, 전 → 후 | 경로 정밀도, 전 → 후 | 경로 재현율, 전 → 후 |
|---|---|---:|---:|
| 원인 후보 또는 검증된 원인 | 54 / 69 / 42 → 63 / 46 / 33 | 43.90% → 57.80% | 56.25% → 65.63% |
| 관련 위치 전체 | 78 / 762 / 18 → 90 / 726 / 6 | 9.29% → 11.03% | 81.25% → 93.75% |

C의 345개 증인에서 제시한 치환 집합 **348/348**이 독립 실행에서도 같은 종점 값을 복원했다. 각 집합의 진부분집합 356개로는 복원되지 않았다. 159개 집합은 필수 정책 위반, 189개는 의도 확인이 필요한 판본 차이에 귀속된다. 정상적으로 작동한 선행 규칙이 관련 위치에 포함돼도 등록 변경점으로 적중시키지 않았다.

## 설명의 네 가지 측면

| 평가 질문 | 개선 전 | 개선 후 |
|---|---:|---:|
| 관측된 주체의 기대·실제 종점 값이 독립 실행과 일치하는가 | 238/238 | 238/238 |
| 입력 의무의 적용 범위와 해당 위반을 독립적으로 확인했는가 | 238/238 | 238/238 |
| 적중 표적의 관련 원인을 정확한 최소 등록 집합으로 식별했는가 | 32/86 | 44/86 |
| 확정 경고의 관측된 발생 조건을 화면·Markdown에서 빠짐없이 바르게 설명했는가 | **186/238 (78.15%)** | **238/238 (100%)** |
| 종점의 주체·값을 올바른 시점에 붙였는가 | 237/238 | 238/238 |
| 불변식 본문에서 실제 피연산값을 확인할 수 있는가 | 0/52 | 52/52 |

발생 조건의 95% 목표는 공개 확정 경고에 대한 위 표의 네 번째 검사로 평가했다. 같은 경고에서 화면과 보고서의 관측 문장이 일치하고, 재생기의 최초 시점·종점 주체와 값·해당 의무의 조건/행동/인자·불변식의 관측 변수값이 모두 맞아야 성공이다. 이전에도 펼친 상세 보기에는 원시값이 있었다. 불변식 본문의 누락과 시점 오류는 겹칠 수 있으므로 실패 건수를 단순 합산하지 않았다. [이전 화면·보고서 렌더](../evidence/explanation-result/checks/frontend-before-render.json) · [최종 렌더](../evidence/explanation-result/checks/frontend-after-render.json) · [화면 검사 코드](../../frontend/scripts/check-explanation.mjs)

초기 실패 분석의 **235/235**와 재현율 단계의 **238/238**은 확정 경고의 관측값·입력 의무와 실행이 맞은 건수다. 등록 편집을 정확히 식별했다는 판정에는 위 원인 집합 검사가 추가로 필요하다. 합성 36개에서는 동일 행동열의 주체·기대값·실젯값·조건 바인딩·최초 위반 시점이 양성 **12/19 → 19/19**, 정상 경고는 전후 **0/17**이었다. 복합 권한 위반 11개의 가능한 최소 치환 집합을 모두 맞힌 수는 **0/11 → 11/11**이다. 네 경우에는 대안이 여러 개였고 두 경우에는 함께 바꿔야 하는 위치가 있었다. [합성 입력과 독립 판정](../evidence/explanation-result/trace_panel.py) · [이전](../evidence/explanation-result/trace-panel-before.json) · [이후](../evidence/explanation-result/trace-panel-after.json)

## 어떤 규칙과 시점을 지목하는가

1. **판본 비교.** 같은 이름으로 대응되는 두 모델의 상태·효과·허용·종료 규칙을 비교한다. 실행한 행동과 관계없는 다른 행동의 차이를 제외하고, 후보 규칙 일부를 기준값으로 치환해 모델을 다시 컴파일한다. 원래 주체와 인자를 그대로 재생해 모든 접두부가 합법이고 종점의 기준 관측값이 복원되는지 검사한다. 권한은 거부 사유까지 일치해야 한다. 집합을 작은 크기부터 검사해 한 집합의 진부분집합으로도 복원되는 경우를 제외한다. UI는 서로 다른 성공 집합을 별도로 표시한다. 각 집합은 **이 수순의 이 관측**을 설명한다. [치환과 재실행](https://github.com/biabio0503/rulebreaker/blob/f8d8d4ed4697beb0943f9d72ed0e8463327dcaca/backend/rulebreak/verify/edition_attribution.py)
2. **규칙 단독·독립 의무.** 실패한 논리곱의 조건과 위반을 뒷받침한 피연산자, 모든 선택지에서 필요한 값을 추린다. 허용 범위 안의 이전 값 하나로 되돌렸을 때 의무가 여전히 적용되면서 다시 성립하는지 확인한다. 조건부 대입이 건너뛰어진 경우, 그 효과식을 실제 행동 직전 값·인자로 평가해 의무가 충족될 수 있는지 조사한다. 자원 합계에서는 실제 효과별 증감과 가중치를 사용한다. 이 검사로 좁힌 위치는 후보로 표시한다. 거부 판단은 그 가드가 실제로 읽은 값의 선행 생산자와 연결한다. [값·효과 추적](../../backend/rulebreak/verify/semantic_causes.py) · [행동열 역추적](../../backend/rulebreak/blame/invariant.py) · [실패 재현과 회귀](../../tests/test_witness_attribution.py)
3. **최초 위반과 종점.** 별도의 모니터 상태로 해당 주체와 의무를 초기 상태부터 검사해 횟수·기한·초기화·선행 행동을 보존한다. 두 판본을 비교할 때는 각각 정렬된 상태를 사용한다. 반례의 관측값은 실제 종점에 붙이고 더 이른 위반은 재생기에 따로 표시한다. 도달 불가와 닫힌 순환은 그래프 인증서를 표시한다. 명시되지 않은 원문 키는 확인된 상위 절에 연결하거나 좌표를 비워 둔다. [시점 계산](../../backend/rulebreak/verify/witness_timing.py) · [실행 근거 문장](../../frontend/src/components/explanation/evidence.ts) · [규칙 그래프](../../frontend/src/components/explanation/dependencies.ts)
4. **예전 결과 재생.** 전체 회귀 중 기존 패킷·영수증 검사 6개가 실패했다. 원인 목록이나 새 필드 하나가 달라져도 증인 전체의 해시가 달라지기 때문이다. Studio는 `/api/v1/semantic/result?include_violation_step=true&explanation_version=2`로 새 설명을 요청한다. 이 API의 기본 v1 응답은 같은 실행에서 당시 증거 형식을 재구성한다. 이전 해시로 재생할 때도 행동열·프레임·그래프 인증서까지 다시 검증한다. 공개 396개 패킷의 기본 분석·상세 직렬화, 479개 증인과 영수증이 모두 일치했다. [호환성 실패 기록](../evidence/explanation-result/checks/legacy-before.log.gz) · [기존 영수증 재생 결과](../evidence/explanation-result/checks/legacy-receipts.json)

**공개 사례 `3cf3155ede93dc19`.** 주체 `table`이 `reserve_deck → next_turn → pay_joker → final_response`를 실행했다. 네 번째 수에서 기준판은 `stage=2`이고 계속 진행됐고, 후보판은 `stage=3`이 돼 종료됐다. 다섯 번째 `rival_purchase`는 기준판에서 허용됐고 후보판에서 `TERMINAL`로 거부됐다. 이전 두 설명은 147행 11열의 종료식을 지목했다. 실제로 후보 YAML 134행 3열의 `actions[6].effects`를 기준판의 효과 목록으로 바꾸어 같은 수순을 재생하자 종료 차이와 후속 권한 차이가 각각 사라졌다. 네 번째 수의 경고는 등록 표적에 적중했다. 다섯 번째 수의 권한 경고는 입력 의무 위반으로만 집계했다. 교차 개발 원시 결과의 해당 ID, `reference.findings[0]`과 `[1]`로 확인할 수 있다. [후보·기준 프레임](../evidence/explanation-result/crosswalk-dev/raw.json.gz) · [경고 단위 독립 재검산](../evidence/explanation-result/public-after.jsonl.gz)

합성 사례에서 입장권을 발행한 뒤 준비 상태로 복사하고 마지막에 입장을 시도했다. 입장 가드는 두 판본에서 같았다. 발행 단계의 입장권 대입만 기준값으로 바꾸자 세 번째 행동의 허용 차이가 사라졌다. 발행 단계에서 함께 변한 색상은 치환 집합에서 빠졌다. 또 다른 합성 사례는 수량을 세 번 올리는 수순이었다. `post_x <= 1`은 두 번째 수에서 처음 깨지고 세 번째 수의 관측량은 3이다. 두 값과 시점을 구분하는 검사가 통과했다. [해당 회귀](../../tests/test_witness_attribution.py) · [최초 실패 7건](../evidence/explanation-result/checks/backend-before.log.gz) · [추가 실패 3건](../evidence/explanation-result/checks/backend-refinement-before.log.gz) · [미실행 효과·권한 입력·자원 가중치 실패 3건](../evidence/explanation-result/checks/conditional-before.log.gz)

## 반례 독립 실행과 최소화

- **실행 정합성.** V2 반례 **479/479**, 양쪽 판본의 초기 상태 **870/870**, 모든 주체의 전후 상태·허용·거부 사유를 담은 프레임 **2,341/2,341**이 일치했다. 교착과 폐쇄 판정 **9/9**도 독립 검사했다. V1은 반례 **45/45**, 프레임 **163/163**이었다. [독립 검증기](../../scripts/audit_public_explanations.py) · [공개 측정](../evidence/explanation-result/metrics.json)
- **실제 등록 표적.** 확정 238개 중 후보만 종점에서 등록 표적을 충족한 경고는 **156개**였다. 고정 채점의 관측 필드 연결까지 충족한 경고는 **106개**, 이전 접두부에서만 표적을 충족한 경고는 **46개**, 어느 접두부에서도 후보만 표적을 충족하지 않은 경고는 **36개**였다. 각각의 종점 의무 위반은 독립적으로 유효했다. [경고별 접두부·채점 결과](../evidence/explanation-result/public-after.jsonl.gz)
- **의미 반례의 길이.** 같은 의무·주체·기대/실제 관측과 종점의 등록 표적 집합을 유지하며 한 수를 지워 재생한 **889개** 삭제 후보 중 성립한 경우는 0이었다. 여러 수를 함께 제거할 수 있게 계산하자 원래 수순의 순서 유지 부분수열 중 최단인 경우는 **237/238**이었다. 보조 증인 하나는 20수에서 9수로 줄어 총 889수가 878수가 됐다. 이 축약 목적은 전체 게임에서의 최단 경로나 왕복 후 출발 상태 복귀까지 요구하지 않는다. 제품에는 원래 탐지 증인을 보존했다. [최단 부분수열 판정과 보존된 수 인덱스](../evidence/explanation-result/public-after.jsonl.gz)
- **제품의 보상쌍 최소화.** 동아리 출석·퀘스트 영수증 예제의 5쌍 중 실제로 줄어든 것은 2쌍이었다. 독립 실행기로 깊이 8까지 정상 최대 보상을 구하고, 5/5쌍에서 같은 비교 조건과 양의 보상 차이, 단일 삭제 49개가 모두 그 조건을 잃음을 확인했다. [독립 계산](../../scripts/audit_reward_minimization.py) · [원본·축약 행동열](../evidence/explanation-result/reward-minimization.json)

## 탐지 회귀와 남은 한계

공개 V2의 모드별 **사례 정밀도**는 A 27/34, B 27/32, C 32/70이고 **표적 재현율**은 A 27/87, B 27/87, C 32/87이다. 정상 오탐은 세 모드 모두 0/45였다. 전후 경고별 표적 귀속과 기존 증인·탐색 판정을 대조했다. V1 역사 계약은 표적 탐지 33/80을 유지했다. [판정별 보존 검사](../evidence/explanation-result/checks/detection-preservation.json) · [모드별 측정과 비용](../evidence/explanation-result/metrics.json)

- **남은 원인 오류 42건.** A의 25건 중 6건은 등록 원인을 전부 포함했으나 여분이 있었고 19건은 정확 경로 교집합이 없었다. B의 17건은 각각 4건과 13건이었다. 교집합이 없는 사례 중 A 1건, B 2건에서는 상위·하위 YAML 노드가 대응했다. 놓친 등록 경로 33개는 효과 값 19개, 효과 조건 4개, 대입 대상 1개, 효과 목록 4개, 가드 5개였다. 경로 단위로는 이전 적중 중 A 1개와 B 2개가 후보를 좁히면서 빠졌다. 90% 도달에는 현재 탐지 분모에서 78/86건이 필요하며 34건이 더 남는다. [실패 유형과 모드별 집계](../evidence/explanation-result/public-after.json)
- **반복 결과.** 최초 개발 분할에서 C는 13/22에서 22/22로 개선됐다. 다음 전체 측정에서는 43/86이었다. 조건부 효과가 건너뛰어진 경우와 자원 가중치, 거부의 선행 상태를 다룬 뒤 최종 전체 측정은 44/86이었다. 분할·예산·채점 규칙은 유지했다. [개발 시안](../evidence/explanation-trial/checks/development-summary.json) · [마지막 보완 전 측정](../evidence/explanation-trial/before-conditional/public-after.json)

- **변경 이력의 모호성.** 동일한 후보에서 `mark` 후 두 값이 `(true, false)`가 돼 동등성 의무가 깨지는 예를 만들었다. 기준판이 `(false, false)`라면 첫 대입, `(true, true)`라면 둘째 대입이 바뀐 것이다. 두 기준판 모두 자신의 도달 상태 전체에서 의무를 지킨다. 후보와 의무만 받으면 두 이력을 구별할 수 없다. 공개 양성 모드당 87개에서는 입력이 동일하고 정답 편집이 다른 쌍을 발견하지 못했다. 이 합성 예로 공개 패널의 달성 가능한 최고 점수를 추정할 수는 없다. [독립 실행과 입력 충돌 조사](../evidence/explanation-result/ambiguous-history.json)
- **치환 범위.** C의 정확성은 제공된 두 판본의 의미 비교에 의존한다. 구조가 달라진 목록은 목록 단위로 치환한다. 명시적으로 이름을 바꿔 대응시킨 판본, 검사할 차이가 4개를 넘거나 단일 증인의 수순 길이와 조합 수의 곱이 1,024를 넘는 경우에는 원인 후보가 남는다. 여러 대안 중 역사적으로 어떤 편집이 실제 이뤄졌는지는 한 수순으로 결정할 수 없다. 이 평가에서는 공개 게임의 관측 조건을 검사했다. 사람의 설명 이해도, 일반적인 필요충분조건, 새 봉인 게임 성능은 측정하지 않았다.

## 전체 관련 검사와 재현

| 검사 | 결과 |
|---|---|
| Python 전체 및 고정 채점기 | 846/846, 핵심 분기 2,521/2,870 (87.84%), 고정 채점기 3/3. [전체 로그](../evidence/explanation-result/checks/python.log) · [분기](../evidence/explanation-result/checks/coverage.log) · [채점기](../evidence/explanation-result/checks/frozen-grader.log) |
| Python 정적 검사 및 고지 | Ruff 검사·포맷, mypy 통과. 심사한 의존성 고지와 지문 272개 일치. [정적 검사](../evidence/explanation-result/checks/static.log) · [고지](../evidence/explanation-result/checks/licenses.log) |
| Studio 패킷과 YAML 위치 | 396/396개 패킷, 유한 접두부 476/476, 그래프 단위 판정 3/3. 최종 경로·좌표 2,814/2,814개가 실제 YAML 노드와 일치했다. 이전에는 실제 좌표 2,651개, 좌표가 없는 암묵 노드 112개였다. [Studio 대조](../evidence/explanation-result/studio-parity.json) · [좌표 대조](../evidence/explanation-result/public-after.json) |
| UI·브라우저·보고서 | Vitest 44/44, 폼 왕복 8/8, ESLint·Prettier·OpenAPI 대조·TypeScript/Vite 통과. 오프라인 Chromium 1280×800·1440×900 전체 144/144. [프런트 검사](../evidence/explanation-result/checks/frontend-static.log.gz) · [왕복](../evidence/explanation-result/checks/frontend-roundtrip.json) · [브라우저](../evidence/explanation-result/checks/frontend-chromium.log) · [원인과 원문 위치 화면](../evidence/explanation-result/checks/frontend-verified-cause-1280.png) |
| 기존 정밀도·재현율 경계 실험 | A/B 각각 8 TP·8 TN·0 FP·0 FN, 양성 8/8 재생. 판본 입력 교환 117개와 시작 접두부 138개 재검산. 불변식 686식·12,348개 배정과 권한 왕복 4 TP·28 TN 재확인. [바인딩](../evidence/explanation-result/checks/precision-binding.json) · [교환](../evidence/explanation-result/checks/precision-context.json) · [불변식](../evidence/explanation-result/checks/invariant-domain.json) · [왕복](../evidence/explanation-result/checks/permission-cycle.json) |
| 오프라인 설치 | macOS arm64 임시 설치에서 서버와 저장소를 다시 열고 영수증을 재생했다. 외부 연결 시도 0건. [설치·재시작·재생](../evidence/explanation-result/checks/offline-install.log.gz) |

저장소 루트에서 아래와 같이 새 출력 디렉터리를 사용한다. 원시 예측을 먼저 동결하고 공개 채점과 독립 대조를 수행한다.

```sh
out=$(mktemp -d)
for split in dev validation; do
  .venv/bin/python scripts/run_public_baseline.py v1 "$split" collect --out "$out"
  for panel in crosswalk v2; do
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" collect --jobs 1 --out "$out"
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" grade --out "$out"
  done
done
.venv/bin/python scripts/summarize_public_baseline.py --out "$out"
.venv/bin/python docs/evidence/explanation-result/compare_detection.py docs/evidence/recall-result "$out"
.venv/bin/python scripts/audit_public_explanations.py "$out" "$out/public-after.json"
.venv/bin/python scripts/check_public_packets.py --out "$out" --packets-out "$out/packets.ndjson.gz"
NODE_ENV=production node frontend/scripts/check-explanation.mjs "$out/packets.ndjson.gz"
.venv/bin/python docs/evidence/explanation-result/trace_panel.py
.venv/bin/python scripts/audit_reward_minimization.py
```
