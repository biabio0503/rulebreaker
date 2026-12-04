# 정상 행동을 복구하는 단일 필드 수정

두 사람이 공급처의 말 두 개를 판에 놓고 다시 회수하는 작은 게임을 작성했다. 공급량과 판 위의 말 수의 합이 2라는 불변식이 있다. 놓기 규칙에서 공급량만 줄어들어 실제 반례가 생긴다. 이 실험은 별도 평가 패널의 데이터를 읽지 않는다.

| 독립 통제 | d33cf65 | ed42483 | 2d30410 | 360a671 |
| --- | --- | --- | --- | --- |
| 공용 공급처, 정상 행동으로 등록한 놓기 | 수락 | 보류 | 보류 | 수락 |
| 개인별 공급처, 정상 행동으로 등록한 놓기 | 수락 | 보류 | 보류 | 수락 |
| 놓기와 함께 영수증 표시도 바뀜 | 수락 | 보류 | 보류 | 보류 |
| 정상 행동으로 등록하지 않은 놓기 | 수락 | 보류 | 보류 | 보류 |

첫 두 게임에서는 공급량을 되돌리면 허용된 놓기가 실행 전과 완전히 같은 상태로 끝난다. 제품의 보존 검사는 이 수정을 거부한다. 만족 가능한 단일 필드 변경을 전수 검사하면 판 위의 말 수를 1 늘리는 방법만 남는다. 공용 공급처에서 수정된 전이 4개, 개인별 공급처에서 12개가 이 조건을 충족했다. 두 게임 모두 시작점부터 완전히 동일한 상태 변화를 유지하는 정상 진행 횟수는 0이었다.

영수증이 있는 게임에서 공급량을 되돌려도 표시가 바뀌므로 동작을 지우지 않는 대안이 남는다. 마지막 게임에는 놓기를 정상 행동으로 취급하라는 선언이 없다. 두 경우에 수정 제안은 보류된다.

구현 이력상 `7207bb0`부터 공유 시작점에서 이전과 같은 경로로 도달한 정상 진행 횟수를 검증한다. 그 전에는 수정 뒤 새롭게 열린 위치에서 보이는 같은 전이도 충분한 근거로 집계됐다. `360a671`에서는 기존 시작점 보호를 유지하면서 선언된 정상 행동에 대한 별도 증명을 계산한다. 이 증명은 도달 범위, 기재된 불변식, 한 필드 변경 및 실행 가능한 선택에 한정된다.

저장소 루트에서 아래 명령으로 네 제품 리비전의 실행 기록과 현재 회귀 검사를 재현할 수 있다. [원시 집계](controls.json) · [통제 게임과 기대값](../../../tests/test_semantic_progress_evidence.py)

```sh
.venv/bin/python benchmarks/experiments/finite-transfer-proof/compare.py > /tmp/rulebreak-transfer.json
diff -u benchmarks/experiments/finite-transfer-proof/controls.json /tmp/rulebreak-transfer.json
.venv/bin/pytest -q tests/test_semantic_progress_evidence.py
```

## 동결한 기존 평가 패널

동일한 외부 채점기가 판정한 전체 양성 100건에서 규칙 단독 수정은 `d33cf65`의 3/100에서 `360a671`의 0/100으로 남았다. 후자의 분할별 수치는 개발 0/60, 검증 0/20, 이전에 공개된 기존 최종 세트 0/20이다. 제안 11건 중 제품 수락은 2건이며 독립 정상 행동 보존은 1/2이다. 독립적으로 집계한 탐지율은 25/100이고, 식별 가능성이 확인된 항목은 25/28이며 3건의 판정이 열려 있다. 위 통제 게임의 기능 복구는 이 집계의 상승으로 이어지지 않았다. [동결 예측·수집 해시·오프라인 집계](legacy-360a671.tar.gz) · [과거 예측 재채점](../../v2/results/structured-integrated-7e1d7d3/old-prediction-regrade.json)

수집 리비전은 `360a6717d1e75c5e14a99c60ded63092579df4c6`이다. 정식 수집기는 세 모드의 입력을 함께 동결한다. 이 비교에는 결과 JSON의 `rules` 모드를 사용했다. 저장된 예측을 새 출력 디렉터리에 풀어 재채점하거나 빈 디렉터리에서 같은 커밋을 다시 실행할 수 있다.

```sh
capture_dir=$(mktemp -d)
tar -xzf benchmarks/experiments/finite-transfer-proof/legacy-360a671.tar.gz -C "$capture_dir"
.venv/bin/python benchmarks/v2/run.py grade --out "$capture_dir" --grades "$capture_dir/regrade"
diff -u "$capture_dir/summary.json" "$capture_dir/regrade/summary.json"

fresh_dir=$(mktemp -d)
.venv/bin/python benchmarks/v2/run.py collect --panel legacy --revision 360a671 --repair --jobs 3 --out "$fresh_dir"
.venv/bin/python benchmarks/v2/run.py grade --out "$fresh_dir"
```
