# 최적화 전 공개 성능 기준선

2026-12-04 KST. 공개 보드게임 사례 132개를 사용했다. V1의 120건에 고정 V1 채점과 V2 세 모드의 교차 채점을 각각 적용하고, V2 신규 체스·잉글리시 드래프츠 12건도 세 모드로 실행했다. 예측은 총 516회다. 독립 미사용 게임 일반화 성능은 미측정이다.

제품 Python 소스 SHA-256은 `c783bbcbcff911aa670170836f00eb0f736b7d4dc9e2759cc9979880b725b23c`이다. 제품 기준 커밋은 `ce93dcc279edabe67888292865c6b9bc862d988b`이다. 화면 수정 `93f8205`와 예제 벤치마크 복구 `35d8005`에서도 backend 트리는 이 커밋과 동일하다. 각 분할의 압축 원시 예측과 입력 지문, 채점 결과를 보존했다. [측정 파일](../../docs/evidence/pre-optimization-baseline/metrics.json) · [사례별 실패 분류](../../docs/evidence/pre-optimization-baseline/failures.json.gz)

감사 시작 커밋 `c11a04d`와 기능 수정 커밋을 같은 조건으로 각각 측정했다. 시간·RSS를 제외한 V2 예측 396/396건과 V1 탐지 결과·방문 수 120/120건이 같았다. 기존 stage 5가 기록한 V2 체스 개발 패널의 세 모드 점수도 재현했다. [수정 전후 비교](../../docs/evidence/pre-optimization-baseline/comparison.json) · [stage 5 기록](../../docs/evidence/stage5-integration/README.md)

## 판정 분모와 입력

V1은 깊이 8·12,000상태·3초의 네 경고 계약과 기존 채점기를 그대로 실행했다. 과거 전체 100개 결함에서 33건을 재현했고 상한은 37/100, 정밀도를 100%로 가정한 F1 상한은 54.01%다. 이번 공개 개발·검증의 80개 결함은 이 역사적 모집단의 부분집합이다. V1의 근거 식별은 유형과 변경 위치의 동시 일치를 뜻한다. 기존 worker에서 호출하는 보존용 수정 루틴은 측정 도구 내부에만 있고 이 보고서의 평가 대상은 탐지다. [상한 증명](historical-ceiling.md)

V2는 깊이 24, 12,000상태, 전이 1,000,000회, 탐색 3초, worker 18초·RSS 512 MiB의 고정 입력을 사용했다. A에는 후보 YAML, B에는 같은 판본의 모든 사례에 공통인 설계 의도, C에는 기준 판본 및 해당 판본의 필수·허용 관측 정책을 제공했다. 블라인드 워커가 결과를 고정하면 별도 프로세스가 독립 실행기로 채점했다. [사전등록 계약](../../BENCHMARK_V2.md)

아래 경고 정밀도는 지정한 결함을 재현한 경고/제출된 확정 경고다. 사례 재현율은 지정한 모든 결함을 재현한 양성/전체 양성이다. V1 사례 정밀도의 분모는 경고가 나온 사례 수, V2 분모는 참 탐지 사례 수와 잘못된 확정이 하나 이상 있는 사례 수의 합이다. V2 한 사례가 두 항에 모두 들어갈 수 있다. 오탐률은 확정이 나온 정상/전체 정상이다. V2 원인 식별은 모든 표적을 재현하고 지정 원인 집합까지 정확히 맞춘 양성/전체 양성이다.

| 패널 | 분할 | 모드 | 경고 정밀도 | 사례 정밀도 | 사례 재현율 | F1 | 정상 오탐률 | 원인 식별 | A 사전 판별 가능 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | 개발 | A | 32/36 | 28/30 | 28/60 | 62.2% | 0/30 | 2/60 | — |
| V1 | 검증 | A | 5/9 | 4/4 | 4/20 | 33.3% | 0/10 | 0/20 | — |
| V2 교차 | 개발 | A | 24/29 | 21/26 | 21/60 | 48.8% | 0/30 | 0/60 | 21/22 |
| V2 교차 | 개발 | B | 17/20 | 16/19 | 16/60 | 40.5% | 0/30 | 2/60 | — |
| V2 교차 | 개발 | C | 20/116 | 17/46 | 17/60 | 32.1% | 0/30 | 9/60 | — |
| V2 교차 | 검증 | A | 3/9 | 3/5 | 3/20 | 24.0% | 0/10 | 1/20 | 3/3 |
| V2 교차 | 검증 | B | 4/7 | 4/6 | 4/20 | 30.8% | 0/10 | 1/20 | — |
| V2 교차 | 검증 | C | 12/30 | 7/16 | 7/20 | 38.9% | 0/10 | 5/20 | — |
| V2 신규 | 개발 | A | 1/1 | 1/1 | 1/4 | 40.0% | 0/3 | 0/4 | 1/1 |
| V2 신규 | 개발 | B | 7/7 | 4/4 | 4/4 | 100.0% | 0/3 | 4/4 | — |
| V2 신규 | 개발 | C | 7/7 | 4/4 | 4/4 | 100.0% | 0/3 | 4/4 | — |
| V2 신규 | 검증 | A | 2/2 | 1/1 | 1/3 | 50.0% | 0/2 | 0/3 | 1/1 |
| V2 신규 | 검증 | B | 3/3 | 3/3 | 3/3 | 100.0% | 0/2 | 3/3 | — |
| V2 신규 | 검증 | C | 4/4 | 3/3 | 3/3 | 100.0% | 0/2 | 3/3 | — |

교차 패널 A의 사전 판별 가능 인증에는 개발·검증 합계 3개 미판정 양성이 있다. 해당 사례는 전체 재현율 분모에 포함된다. 체스·드래프츠 각 판본의 지정 행동과 종료를 담은 소규모 공개 국면은 [공개 패널 설계](../v2/README.md)에 있다.

## 독립 재생 및 발생 조건

행동열은 유보된 관측까지 제품이 내보낸 모든 증인을 대상으로 외부 실행기가 행위자·행동·인자를 적용해 허용·거부를 대조했다. 마지막 거부는 시도 자체를 비교했다. 단계 일치는 V2의 후보·기준 각 프레임 전후의 모든 역할 상태 및 종료 값, V1의 수별 상태·기여·보상 스냅샷을 대조했다. 첫 상태는 별도 분모다. 확정 설명 지표는 조건 출처, 기대·실제·관측값, 독립 실행 프레임, 명시된 YAML 좌표의 일치를 함께 요구한다. 행동열이 올바르게 재생돼도 독립 표적 판정이 성립해야 표적 경고 점수를 얻는다. 화면 문장의 전수 독자 평가는 별도 미측정이다.

| 패널 | 분할 | 모드 | 행동열 | 초기 상태 | 중간 프레임 | 확정 설명 | 표적 경고 재현 | 교착·순환 독립 검사 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | 개발 | A | 36/36 | 36/36 | 118/118 | 미제공 | 32/36 | 7/7 |
| V1 | 검증 | A | 9/9 | 9/9 | 44/44 | 미제공 | 5/9 | N/A |
| V2 교차 | 개발 | A | 36/36 | 36/36 | 118/118 | 29/29 | 24/29 | 7/7 |
| V2 교차 | 개발 | B | 20/20 | 20/20 | 61/61 | 20/20 | 17/20 | N/A |
| V2 교차 | 개발 | C | 311/311 | 622/622 | 1508/1508 | 116/116 | 20/116 | N/A |
| V2 교차 | 검증 | A | 9/9 | 9/9 | 44/44 | 9/9 | 3/9 | N/A |
| V2 교차 | 검증 | B | 7/7 | 7/7 | 24/24 | 7/7 | 4/7 | N/A |
| V2 교차 | 검증 | C | 67/67 | 134/134 | 468/468 | 30/30 | 12/30 | N/A |
| V2 신규 | 개발 | A | 2/2 | 2/2 | 2/2 | 1/1 | 1/1 | 1/1 |
| V2 신규 | 개발 | B | 7/7 | 7/7 | 7/7 | 7/7 | 7/7 | N/A |
| V2 신규 | 개발 | C | 7/7 | 14/14 | 14/14 | 7/7 | 7/7 | N/A |
| V2 신규 | 검증 | A | 3/3 | 3/3 | 3/3 | 2/2 | 2/2 | 1/1 |
| V2 신규 | 검증 | B | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | N/A |
| V2 신규 | 검증 | C | 4/4 | 8/8 | 8/8 | 4/4 | 4/4 | N/A |

교착은 비종료와 가능한 모든 선택의 거부를 확인했다. 닫힌 순환은 진입 상태로 복귀한 뒤 후속 그래프를 독립 전개해 모든 상태가 비종료이고 동일 SCC로 복귀하며 외부 출구가 없음을 확인했다. 제공된 인증서의 멤버·간선 수도 비교했다. 이 공개 성능 패널에는 도달 불가능성 인증 사례가 없어 해당 지표의 분모는 0이다. V2 C의 원문 노드가 없는 선택적 기본값 경로와 외부 의도 JSON은 YAML 좌표 분모에서 제외했다.

V2 전체에서 독립 실행기는 476/476개 증인과 2,260/2,260개 전후 프레임을 재현했다. 확정 경고 235개 모두에서 구조화된 발생 조건은 실행과 일치했고, 이 중 채점 대상 결함을 실제로 재현한 경고는 104개였다. 인간이 설명을 읽고 이해한 정도는 미측정이다.

Studio의 실제 result 처리 함수에도 같은 모드별 입력을 보내 396/396회에서 동결 엔진의 판정·근거·탐색 종료 및 상태 수를 재현했다. 독립 실행기로 각 행동열의 모든 접두부를 대조한 최초 위반 또는 관측 차이 단계는 473/473건에서 표시값과 같았다. 닫힌 순환의 그래프 단위 판정은 3/3건에서 단계 값이 없었다. 이 별도 대조는 처리 함수를 직접 호출해 측정했다. [Studio 대조 기록](../../docs/evidence/pre-optimization-baseline/studio-parity.json)

## 비용 및 미확정

V1 시간은 컴파일·탐색, RSS는 기존 worker 전체 최고값이다. V2 시간은 격리 worker의 제품 import·검증·컴파일·분석, RSS는 해당 worker 최고값이다. p95는 nearest-rank다. 호스트 부하에 따라 달라진다. 넓은 유보율은 계약의 NEEDS_INTENT, POTENTIAL_RISK, INCONCLUSIVE, UNSUPPORTED, BOUNDED_NO_FINDING 합계다. 확인된 양성 증인이 있어도 별도 탐색 종료 사유가 cutoff일 수 있다. 시간 초과는 상태 문자열과 독립적으로 전체 입력 중 시간 제한으로 멈춘 사례를 센다.

| 패널 | 분할 | 모드 | 중앙값 ms | p95 ms | 상태 합계/최대 | 최대 RSS MiB | 시간 초과 | INCONCLUSIVE | 넓은 유보 | 미지원 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | 개발 | A | 22.6 | 63.8 | 5,347/403 | 41.1 | 0/90 | 0/90 | — | 0/90 |
| V1 | 검증 | A | 22.7 | 46.2 | 1,589/192 | 40.3 | 0/30 | 0/30 | — | 0/30 |
| V2 교차 | 개발 | A | 207.7 | 482.8 | 15,576/3,863 | 42.5 | 0/90 | 0/90 | 13/90 | 0/90 |
| V2 교차 | 개발 | B | 207.6 | 417.1 | 15,576/3,863 | 41.9 | 0/90 | 5/90 | 15/90 | 0/90 |
| V2 교차 | 개발 | C | 229.5 | 524.5 | 13,862/2,594 | 42.6 | 0/90 | 0/90 | 41/90 | 0/90 |
| V2 교차 | 검증 | A | 282.9 | 386.2 | 2,879/1,099 | 40.1 | 0/30 | 0/30 | 0/30 | 0/30 |
| V2 교차 | 검증 | B | 286.4 | 428.4 | 1,852/135 | 39.7 | 0/30 | 0/30 | 0/30 | 0/30 |
| V2 교차 | 검증 | C | 303.5 | 406.7 | 1,622/88 | 40.3 | 0/30 | 0/30 | 12/30 | 0/30 |
| V2 신규 | 개발 | A | 246.2 | 387.1 | 27/5 | 39.2 | 0/7 | 0/7 | 1/7 | 0/7 |
| V2 신규 | 개발 | B | 253.0 | 406.2 | 27/5 | 39.2 | 0/7 | 1/7 | 1/7 | 0/7 |
| V2 신규 | 개발 | C | 264.5 | 312.6 | 28/5 | 39.4 | 0/7 | 0/7 | 0/7 | 0/7 |
| V2 신규 | 검증 | A | 213.7 | 269.3 | 14/3 | 39.1 | 0/5 | 0/5 | 0/5 | 0/5 |
| V2 신규 | 검증 | B | 209.6 | 275.0 | 14/3 | 39.2 | 0/5 | 0/5 | 0/5 | 0/5 |
| V2 신규 | 검증 | C | 224.2 | 274.6 | 14/3 | 39.3 | 0/5 | 0/5 | 0/5 | 0/5 |

## 게임·유형·난이도

| 분할 | 게임 | V1 | V2 A | V2 B | V2 C |
| --- | --- | --- | --- | --- | --- |
| 개발 | catan | 5/10 | 3/10 | 3/10 | 2/10 |
| 개발 | connect-four | 2/10 | 1/10 | 1/10 | 5/10 |
| 개발 | monopoly | 7/10 | 7/10 | 5/10 | 1/10 |
| 개발 | othello | 6/10 | 3/10 | 3/10 | 4/10 |
| 개발 | splendor | 5/10 | 5/10 | 3/10 | 3/10 |
| 개발 | uno | 3/10 | 2/10 | 1/10 | 2/10 |
| 검증 | coup | 0/10 | 0/10 | 2/10 | 4/10 |
| 검증 | love-letter | 4/10 | 3/10 | 2/10 | 3/10 |
| 개발 | chess | — | 1/4 | 4/4 | 4/4 |
| 검증 | draughts | — | 1/3 | 3/3 | 3/3 |

| 분할 | V1 A–G 유형 | V1 | V2 A | V2 B | V2 C |
| --- | --- | --- | --- | --- | --- |
| 개발 | A | 2/5 | 0/5 | 0/5 | 3/5 |
| 개발 | B | 6/9 | 6/9 | 8/9 | 0/9 |
| 개발 | C | 2/4 | 2/4 | 2/4 | 1/4 |
| 개발 | D | 3/9 | 3/9 | 1/9 | 3/9 |
| 개발 | E | 4/7 | 1/7 | 1/7 | 0/7 |
| 개발 | F | 1/7 | 0/7 | 0/7 | 4/7 |
| 개발 | G | 10/19 | 9/19 | 4/19 | 6/19 |
| 검증 | A | 1/1 | 0/1 | 0/1 | 1/1 |
| 검증 | B | 0/1 | 0/1 | 1/1 | 0/1 |
| 검증 | C | 1/3 | 1/3 | 2/3 | 1/3 |
| 검증 | D | 0/5 | 0/5 | 0/5 | 3/5 |
| 검증 | E | 0/1 | 0/1 | 0/1 | 1/1 |
| 검증 | F | 1/1 | 1/1 | 0/1 | 0/1 |
| 검증 | G | 1/8 | 1/8 | 1/8 | 1/8 |

| 분할 | 등록 난이도 | V1 | V2 A | V2 B | V2 C |
| --- | --- | --- | --- | --- | --- |
| 개발 | 1 | 4/9 | 3/9 | 5/9 | 3/9 |
| 개발 | 2 | 6/13 | 4/13 | 3/13 | 2/13 |
| 개발 | 3 | 5/16 | 4/16 | 3/16 | 5/16 |
| 개발 | 4 | 10/16 | 7/16 | 3/16 | 5/16 |
| 개발 | 5 | 3/6 | 3/6 | 2/6 | 2/6 |
| 검증 | 1 | 0/2 | 0/2 | 1/2 | 1/2 |
| 검증 | 2 | 0/2 | 0/2 | 0/2 | 1/2 |
| 검증 | 3 | 2/5 | 2/5 | 2/5 | 2/5 |
| 검증 | 4 | 1/8 | 0/8 | 0/8 | 3/8 |
| 검증 | 5 | 1/3 | 1/3 | 1/3 | 0/3 |

신규 V2 패널에는 사례별 난이도와 20종 결함 분류가 사전 등록되지 않았다. 이 항목은 미측정이다. 교차 패널은 독립적으로 고정된 V1 A–G 등급·난이도를 사용했다. 20종 기능별 회귀 검사는 별도 기능 보고서에 기록했다. [기능 감사](../../docs/audit/FUNCTIONAL_TEST_REPORT.md)

## 분할별 원시 예측과 판정

| 패널·분할 | 원시 결과 | 독립 채점 | 분할 집계 | 재현 지문 |
| --- | --- | --- | --- | --- |
| v1-dev | [개별 예측](../../docs/evidence/pre-optimization-baseline/v1-dev/evidence.json.gz) | [사례별 판정](../../docs/evidence/pre-optimization-baseline/v1-dev/cases.json) | [집계](../../docs/evidence/pre-optimization-baseline/v1-dev/summary.json) | [제품·입력 지문](../../docs/evidence/pre-optimization-baseline/v1-dev/summary.json) |
| v1-validation | [개별 예측](../../docs/evidence/pre-optimization-baseline/v1-validation/evidence.json.gz) | [사례별 판정](../../docs/evidence/pre-optimization-baseline/v1-validation/cases.json) | [집계](../../docs/evidence/pre-optimization-baseline/v1-validation/summary.json) | [제품·입력 지문](../../docs/evidence/pre-optimization-baseline/v1-validation/summary.json) |
| crosswalk-dev | [개별 예측](../../docs/evidence/pre-optimization-baseline/crosswalk-dev/raw.json.gz) | [사례별 판정](../../docs/evidence/pre-optimization-baseline/crosswalk-dev/rows.json.gz) | [집계](../../docs/evidence/pre-optimization-baseline/crosswalk-dev/summary.json) | [제품·입력 지문](../../docs/evidence/pre-optimization-baseline/crosswalk-dev/freeze.json) |
| crosswalk-validation | [개별 예측](../../docs/evidence/pre-optimization-baseline/crosswalk-validation/raw.json.gz) | [사례별 판정](../../docs/evidence/pre-optimization-baseline/crosswalk-validation/rows.json.gz) | [집계](../../docs/evidence/pre-optimization-baseline/crosswalk-validation/summary.json) | [제품·입력 지문](../../docs/evidence/pre-optimization-baseline/crosswalk-validation/freeze.json) |
| v2-dev | [개별 예측](../../docs/evidence/pre-optimization-baseline/v2-dev/raw.json.gz) | [사례별 판정](../../docs/evidence/pre-optimization-baseline/v2-dev/rows.json.gz) | [집계](../../docs/evidence/pre-optimization-baseline/v2-dev/summary.json) | [제품·입력 지문](../../docs/evidence/pre-optimization-baseline/v2-dev/freeze.json) |
| v2-validation | [개별 예측](../../docs/evidence/pre-optimization-baseline/v2-validation/raw.json.gz) | [사례별 판정](../../docs/evidence/pre-optimization-baseline/v2-validation/rows.json.gz) | [집계](../../docs/evidence/pre-optimization-baseline/v2-validation/summary.json) | [제품·입력 지문](../../docs/evidence/pre-optimization-baseline/v2-validation/freeze.json) |

실패 대장의 각 항목에 원시 예측 파일 경로와 JSON 키, 채점 파일 경로를 기록했다. 측정 시 macOS 26.7.3 arm64, Python 3.11.18 환경에서 여섯 수집기를 병행 실행했다. 각 V2 수집기는 worker 한 개를 사용했다. [실패 대장](../../docs/evidence/pre-optimization-baseline/failures.json.gz)

## 재현

저장소 루트의 설치된 Python 환경에서 새 출력 경로를 선택한다. 제품 커밋을 재현하려면 각 collect에 `--revision <검증한 SHA>`를 추가한다. 그 인자를 생략하면 실행 시점 Python 소스의 지문을 남긴다. 평가기는 규칙 파일을 열기 전에 개발·검증 분할을 제한한다. C의 정상 모델은 익명화한 입력에 포함하며 모든 모드에서 정답·변이 위치를 평가기에 둔다. Studio 대조는 측정한 커밋의 백엔드 지문을 확인한다.

```sh
out=$(mktemp -d)
for split in dev validation; do
  .venv/bin/python scripts/run_public_baseline.py v1 "$split" collect --revision ce93dcc --out "$out"
  for panel in crosswalk v2; do
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" collect --revision ce93dcc --jobs 1 --out "$out"
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" grade --out "$out"
  done
done
.venv/bin/python scripts/summarize_public_baseline.py --out "$out"
.venv/bin/python scripts/check_public_packets.py --out "$out"
```
