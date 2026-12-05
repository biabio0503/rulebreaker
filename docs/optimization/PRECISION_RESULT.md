# 확정 경고 정밀도 개선 결과

공개 V2에서 확정 경고 235/235개가 실제 의무 위반이었고, 정상 규칙 오탐은 세 모드 각각 0/45였다. 이 두 지표는 기준선과 같았다. 개선량은 공개 패널에 없던 조건 바인딩 오류에서 측정했다. 합성 대조군에서는 A와 B 각각 오탐 4건과 미탐 4건을 모두 해소했다. C에서는 확정 증인 115개에 판정을 바꾼 입력과 그 값이 달라진 단계를 연결했다. [개선 전 기준선](BASELINE.md) · [최종 공개 실측](../evidence/precision-result/metrics.json)

## 공개 패널의 전후 비교

2026-12-04 KST. 시작 커밋은 `491e931`, 최종 측정의 Python 소스 SHA-256은 `8d43aed24b4a818d501d79bfe1718779d87a6faa73d4c09fac95213a9c0ec323`이다. 기존 공개 개발·검증의 132개 입력에 V1 120회, V2 396회를 실행했다. 채점은 모드별 예측 동결 후 진행했다. 모드별 원시 증인을 의무·위치·행동열뿐 아니라 확실성, 출처, 원인, 양쪽 프레임까지 포함해 다중집합으로 비교했다. 추가·누락된 V2 증인은 각각 0개였고, 고정 채점 키가 중복된 확정도 0개였다. [고정 계약](../../BENCHMARK_V2.md) · [증인 보존 대조](../evidence/precision-result/preservation.json)

| 공개 V2 모드 | 실제 확정 정밀도 전 → 후 | 표적 적중 경고/확정 전 → 후 | 계약 사례 정밀도 전 → 후 | 표적 사례 재현율 전 → 후 | 정상 오탐률 전 → 후 |
|---|---:|---:|---:|---:|---:|
| A 규칙 단독 | 41/41 → 41/41 | 30/41 → 30/41 | 26/33 → 26/33 (78.79%) | 26/87 → 26/87 (29.89%) | 0/45 → 0/45 |
| B 독립 의도 | 37/37 → 37/37 | 31/37 → 31/37 | 27/32 → 27/32 (84.38%) | 27/87 → 27/87 (31.03%) | 0/45 → 0/45 |
| C 정상 판본 | 157/157 → 157/157 | 43/157 → 43/157 | 31/69 → 31/69 (44.93%) | 31/87 → 31/87 (35.63%) | 0/45 → 0/45 |

다음 표의 각 셀은 **표적 적중 경고/확정 · 계약 사례 정밀도 · 전체 양성 재현율**이다. 각 분할의 전후 분자·분모가 일치했다. A의 사전 판별 가능 사례는 전체 26/27, 원인 식별은 전체 양성 기준 A 1/87, B 10/87, C 21/87이었다. V1 역사 패널에서도 경고 자체의 실행 판정 45/45, 표적 경고 37/45, 사례 정밀도 32/34, 재현율 32/80, 정상 오탐 0/40이 유지됐다. [분할별 전체 집계 및 실행 비용](../evidence/precision-result/metrics.json)

| 분할 | A | B | C |
|---|---|---|---|
| 교차 개발 | 24/29 · 21/26 · 21/60 | 17/20 · 16/19 · 16/60 | 20/116 · 17/46 · 17/60 |
| 교차 검증 | 3/9 · 3/5 · 3/20 | 4/7 · 4/6 · 4/20 | 12/30 · 7/16 · 7/20 |
| 신규 개발 | 1/1 · 1/1 · 1/4 | 7/7 · 4/4 · 4/4 | 7/7 · 4/4 · 4/4 |
| 신규 검증 | 2/2 · 1/1 · 1/3 | 3/3 · 3/3 · 3/3 | 4/4 · 3/3 · 3/3 |

## 재현한 실패와 채택한 판정

1. **전체 행동에 적용되는 의무가 다른 주체에게 적용됐다.** 바인더는 전체 행동의 자원 조건을 상태 이름에 연결했지만 실행기는 행동 인자와 합성 `pre_` 이름을 덧씌웠다. 행동의 선택값이 같은 이름의 주체를 대신하거나 실제 상태 필드 `pre_x`가 가려져 정상 예외를 확정하고 진짜 위반을 놓쳤다. 게임 전체 의무는 실제 주체의 스냅숏을 읽고, 선언된 행동을 지정한 의무에서만 그 행동의 인자를 읽도록 맞췄다.
2. **미선언 행동의 인자가 발동 조건을 위조했다.** 필수 행동이 모델에 없을 때도 주체와 인자를 담은 실제 시도를 만들고 거부를 재생할 수 있다. 그 인자는 시도를 선택하는 데 사용하고, 의무의 전제는 바인더가 허용한 상태와 사전 값으로 평가한다. 조건이 참이면 누락된 행동의 권한 결함을 계속 확정한다. 한 번도 적용되지 않은 조건은 미확정으로 돌려준다. 두 문제의 첫 회귀 12건 중 8건이 기존 코드에서 실패했고 수정 후 12/12가 통과했다. [판정 코드](../../backend/rulebreak/verify/semantic_checks.py) · [짝지은 양성·정상 회귀](../../tests/test_semantic_precision.py)
3. **판본의 동반 변화가 종료·권한 차이의 근거에 섞였다.** 종료식·승패식·거부를 결정한 단계에서 읽을 수 있는 상태, 인자 가림, 효과가 누적하는 보상·기여 잔액을 구분했다. 해당 주체의 지역값과 전역 승패식이 읽을 수 있는 다른 주체의 값도 구별한다. 두 판본의 허용 범위 안에서 해당 값을 함께 교환하고 양쪽 판정이 서로 바뀔 때만 연결한다. 권한은 허용 여부와 거부 사유까지 확인한다. 증인에서 권한은 마지막 시도 직전, 종료는 관측 직후를 기준으로 현재의 연속된 값 차이가 시작된 접두부를 찾는다. 초기 차이는 0수다. [판본 비교 코드](https://github.com/biabio0503/rulebreaker/blob/f8d8d4ed4697beb0943f9d72ed0e8463327dcaca/backend/rulebreak/verify/semantic_reference.py)
4. **원인을 묶는 과정에서 별개 증인이 사라질 수 있었다.** 합성 규칙에서 먼저 방문한 분기가 다른 분기의 단독 재생을 바꾸는 시안을 기각했다. 묶음의 필드 집합은 같은 판정 단계와 정책에서 일관되게 선택한다. 필수 관측 전체를 양방향으로 교환할 수 있고 같은 판정이 재현될 때 기존 묶음을 사용한다. 좁은 필드 교환만 가능한 경우에는 원래 확정 증인과 경로별 설명을 함께 반환한다. `allowed` 필드가 후속 필수 권한 차이를 설명할 수 있어도 그 필드 자체에 결함 점수를 주지 않는다. 판단 정책이 없는 판본 차이는 계속 `NEEDS_INTENT`, 추정 관례는 `POTENTIAL_RISK`로 남는다. [최초 개발 캡처](../evidence/precision-binding/v2-dev/summary.json) · [도메인 보존 보완 전 공개 시안](../evidence/precision-projection-trial/crosswalk-dev/freeze.json)

독립 합성 실험은 자원 보존·증가 두 종류, 실제 주체 두 명, 허용된 인자 두 값, 의무 주체 두 명을 교차한 16건이다. A·B 각각 **TP/FP/FN/TN 4/4/4/4 → 8/0/0/8**, 정밀도 50% → 100%, 재현율 50% → 100%, 정상 오탐률 4/8 → 0/8이었다. 별도 검토자가 B의 16건과 최종 양성의 한 수·허용 여부·주체·전후 보상 8/8을 대조했다. 이 표본은 수정한 조건의 경계 시험이다. [실험 코드](../evidence/precision-result/binding_probe.py) · [기준판 실행](../evidence/precision-result/binding-before.json) · [수정판 실행](../evidence/precision-result/binding-after.json)

C에서 기존 표적 불일치 114건 중 **102건**에 상태 입력과 연결된 설명이 생겼다. 표적 적중 경고 중에도 13건에서 같은 관계를 확인했다. 공개 개발 96건·검증 19건의 양방향 판정과 값 차이의 시작점 136개를 독립 스칼라 실행기로 재검산했다. 같은 값에서도 판본 자체의 판단이 달라졌던 나머지 불일치 12건은 별도 근거로 남겼다. 공동 교환은 그 반례에서 해당 값들의 영향이 있음을 보인다. 집합 내 각 필드의 필요성, 도달 가능한 대체 상태, 최소 편집 원인은 별도 검증이 필요하다. [재검산 코드](../../scripts/compare_public_precision.py) · [검산 결과](../evidence/precision-result/preservation.json)

## 남은 한계와 재현율 단계

실제 확정 정밀도 95%와 정상 규칙 오탐률 2% 목표는 공개 표본의 모든 모드에서 충족했다. 고정 계약의 **표적 사례 정밀도**는 교차 패널에서 미달했다. 계약은 모든 표적을 재현한 사례 수 T와 표적에 귀속되지 않은 확정이 하나라도 있는 사례 수 W로 T/(T+W)를 계산한다. 기존 확정을 같은 경로와 귀속으로 보존하면 W는 A 7, B 5, C 38 이상이다. 각 모드에서 양성 87개를 전부 재현한다 해도 이 전제에서 사례 정밀도 상한은 A 87/94 (92.55%), B 87/92 (94.57%), C 87/125 (69.60%)다. 한 사례가 T와 W에 모두 포함된 수는 A 2, B 0, C 11이다. 이 상한은 이번 공개 표본과 증인 보존 전제에 한정된다. [고정 채점 구현](../../benchmarks/v2/adjudicate.py) · [사례 대조](../evidence/precision-result/preservation.json)

다음 단계는 같은 의무에 이르는 서로 다른 합법 접두부와 직접 쓰기 위치를 비교해 대표 증인 선택으로 놓친 표적을 회수하는 것이다. 기존 분석에서 수락 가능한 다른 경로를 확인한 고유 입력은 2개였다. 추가 탐지는 모든 기존 증인을 다시 채점하고 모드별 전체 양성 재현율과 사례 정밀도로 평가한다. 판본 입력·독립 의도 없이 구별할 수 없는 사례는 해당 분모에 유지한다. 미사용 게임에서의 성능은 미측정이다. [탐색 과제](SEARCH_BACKLOG.md) · [재현율 과제](RECALL_BACKLOG.md)

## 회귀, 실행 비용 및 재현

| 검사 | 최종 측정 |
|---|---|
| 독립 반례 실행 | V2 확정 235/235, 모든 등급의 증인 476/476, 양쪽 전후 프레임 2,260/2,260. V1은 45/45 및 162/162 |
| 편집기 결과와 동결 엔진 출력 | 396/396 일치. 확정 위반 접두부 235/235 일치. [대조 기록](../evidence/precision-result/studio-parity.json) |
| Python 전체·고정 채점기 | 826/826, 별도 채점기 3/3. 핵심 분기 2,318/2,634 (88.00%). [전체 로그](../evidence/precision-result/pytest.log.gz) · [핵심 분기](../evidence/precision-result/core-branches.log.gz) · [채점기](../evidence/precision-result/scoring.log.gz) |
| 프런트엔드·폼 | Vitest 37/37, UI–YAML 왕복 8/8. Ruff, mypy, ESLint, Prettier, API 스키마 대조, TypeScript 및 Vite 빌드 통과. [단위 검사](../evidence/precision-result/vitest.log.gz) · [폼 왕복](../evidence/precision-result/form-roundtrip.json) · [빌드](../evidence/precision-result/frontend-build.log.gz) |
| 오프라인 Chromium | 확정한 서버와 UI로 두 화면 크기 142/142, 3.7분. 중간 실행은 139/142로 퀘스트 격차 표시 1건과 님 판본 결과 표시 2건이 제한 시간 안에 나타나지 않았다. 최종 전체 재실행에서 세 건 모두 통과했다. [첫 실행](../evidence/precision-result/offline-browser-first-run.log.gz) · [최종 실행](../evidence/precision-result/offline-browser.log.gz) |

실행 환경은 macOS arm64, Python 3.11.18, Node 24.22.0이다. 최종 V2 worker의 중앙값/p95는 A 174.6/329.2 ms, B 171.5/287.4 ms, C 180.9/292.3 ms였다. 기준선은 각각 241.4/469.9, 242.4/417.1, 255.3/465.4 ms였다. 최종 V2 worker 실측 합계는 75.73초, 시간 초과는 0/396이었다. 병행 작업 부하가 달라 시간 차이를 알고리즘의 속도 개선량으로 계산하지 않았다. 목표 시작부터 최종 검사와 로그 보존 직후까지 목표 도구가 보고한 경과 시간은 **20분 20초**, 누적 사용량은 **316,243토큰**이었다. 문서 마감과 커밋 직전의 스냅숏이다.

기준선과 같은 공개 수집 명령을 쓰고, 새 출력 경로와 현재 체크아웃의 제품을 지정한다. 아래에서 `before`와 `out`은 비교할 두 경로다. `grade`는 동결된 출력을 읽는다. V1 실행기는 수집 직후 채점한다. [공개 수집기](../../scripts/run_public_baseline.py)

```sh
before=docs/evidence/pre-optimization-baseline
out=$(mktemp -d)
for split in dev validation; do
  .venv/bin/python scripts/run_public_baseline.py v1 "$split" collect --out "$out"
  for panel in crosswalk v2; do
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" collect --jobs 1 --out "$out"
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" grade --out "$out"
  done
done
.venv/bin/python scripts/summarize_public_baseline.py --out "$out"
.venv/bin/python scripts/check_public_packets.py --out "$out"
.venv/bin/python scripts/compare_public_precision.py "$before" "$out"
PYTHONPATH=backend .venv/bin/python -B docs/evidence/precision-result/binding_probe.py
```
