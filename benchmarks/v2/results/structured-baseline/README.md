# 구조화 입력 개발 재개 시점 측정

2026-12-04 KST, macOS arm64, Python 3.11.18. 파일에 있는 모든 점수는 새 출력 디렉터리에서 재측정했다. V1 주평가 및 V2 제품은 ed42483d4a55bbadd94514487870497171680885의 backend 소스를 추출해 실행했다. V1 기준 제공 비교·수정 및 시한 검사는 재개 당시의 작업 디렉터리에서 실행했다. 사용자가 남긴 V2 채점기 작업 사본으로 채점했고 입력·계약·작업자·예측 해시를 저장했다. 새 구조화 UI 점수 및 봉인 게임은 이 측정에 포함되지 않는다. “legacy final”은 이미 공개된 V1 최종 결과를 회귀용으로 재평가한 분할이다. [전체 집계와 해시](aggregates.json)

| V2 분할·모드 | 모든 결함 재현 | A 판별 가능 재현 | 사례 정밀도 | 정상 오탐 | 원인 | 엄격 수정 | 재생 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 신규 공개 개발 A | 1/4 | 1/1 | 1/1 | 0/3 | 0/4 | 0/4 | 1/1 |
| 신규 공개 개발 B | 4/4 | — | 4/4 | 0/3 | 4/4 | 0/4 | 7/7 |
| 신규 공개 개발 C | 4/4 | — | 4/4 | 0/3 | 4/4 | 4/4 | 7/7 |
| 신규 공개 검증 A | 1/3 | 1/1 | 1/1 | 0/2 | 0/3 | 0/3 | 2/2 |
| 신규 공개 검증 B | 3/3 | — | 3/3 | 0/2 | 2/3 | 0/3 | 3/3 |
| 신규 공개 검증 C | 3/3 | — | 3/3 | 0/2 | 3/3 | 3/3 | 4/4 |
| 기존 150건 A | 25/100 | 25/28 | 25/36 | 0/50 | 1/100 | 0/100 | 44/44 |
| 기존 150건 B | 21/100 | — | 21/28 | 0/50 | 3/100 | 1/100 | 30/30 |
| 기존 150건 C | 30/100 | — | 30/78 | 0/50 | 15/100 | 10/100 | 199/199 |

V2 C에서 제품이 승인한 수정의 정상 행동 보존은 신규 공개 7/7, 기존 12/16이다. 기존 B의 보존은 1/1, 기존 A는 0/1이다. 신규 A·B에 엄격히 인정된 수정은 없었다. 2개의 공개 게임과 소수의 판별 가능 사례에서 나온 비율이므로 새 최종 게임에 대한 일반화는 미검증이다.

V1은 150건 전부를 검사했다. 개별 경고 38/52, 사례 정밀도 33/38, 원인 재현 33/100, F1 47.83%, 정상 오탐 0/50, 재생 52/52, 엄격 수정 11/100, 전체 후보의 보호 경로 98/115가 역사적 결과와 일치했다. 이미 공개된 최종 두 게임 원인 재현은 1/20이었다. 정상 기준 비교는 최단 증인 128/128, 기준 제공 엄격 수정 92/100 및 보호 경로 460/460, 응답 기한 독립 판정·거리 일치는 30/30이다.

저장소 루트에서 재실행할 수 있다. 별도 임시 디렉터리를 사용한다.

```sh
out=$(mktemp -d)
benchmarks/run_benchmark --split primary --revision ed42483 --out "$out/v1"
.venv/bin/python benchmarks/rules_repair_audit.py --directory "$out/v1" --out "$out/v1-strict.json"
.venv/bin/python benchmarks/reference_run.py --out "$out/v1-reference"
.venv/bin/python benchmarks/reference_repair_run.py --out "$out/v1-reference-repair"
.venv/bin/python benchmarks/intent_temporal.py --out "$out/v1-temporal.json"
for panel in new legacy; do
  .venv/bin/python benchmarks/v2/run.py collect --panel "$panel" --revision ed42483 --jobs 2 --repair --out "$out/v2-$panel" &&
    .venv/bin/python benchmarks/v2/run.py grade --out "$out/v2-$panel"
done
```
