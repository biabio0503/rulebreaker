# 서로 다른 교착 국면과 강제 순환의 경고 실험

**제품 반영을 기각했다.** 주평가에서 재현된 결함은 33/100에서 34/100으로 늘었다. 그러나 경고 단위 정밀도는 개발군에서 88.89%→82.61%, 주평가에서 73.08%→66.67%로 낮아졌다. 주평가에서 추가한 경고 17개는 모두 실제로 재생됐고 그중 고정 채점의 원인·증인 조건에 맞는 경고는 8개였다.

## 실험 대상

기준은 `9e254b8d0b7d207c4db0de49fc48737a08273f0c`이다. 규칙 단독 탐색은 종료 조건을 선언한 유한 국면에서 허용 행동이 없는 미종료 상태와 탈출할 수 없는 단일 후속 상태의 순환을 찾는다. 기준 버전은 종류별 첫 경고를 반환한다.

실험 후보는 서로 다른 상태의 교착과 서로 떨어진 순환 각각에서 가장 짧은 재생 하나를 보존한다. 길이가 같으면 행동의 사전순을 쓴다. 탐색 경계에서 후속 행동을 확인하지 않은 자리는 교착으로 세지 않는다. 순환은 모든 선택이 같은 후속 상태에 도달하고, 진입 경로와 한 바퀴 전체가 깊이 한도 안에 있을 때만 보고한다. 기존의 첫 교착과 첫 순환을 앞에 유지한다. 실험에서 정한 응답 상한은 종류당 8개다. 추가 경고를 생략하면 코어 결과의 `progress_truncated`가 참이 된다.

패치는 백엔드의 `search/hunt.py`와 `search/progress.py`만 변경한다. 실험용 독자 테스트는 별도 파일이다. 같은 동결 채점기·워커·데이터로 기준 사본과 후보 사본을 각각 실행했다. 개발자는 개별 평가 답안이나 실패 라벨을 열지 않았다. 아래 주평가는 반복 사용한 기존 주평가다. 새 봉인 시험은 실시하지 않았다.

## 독자 보드에서의 재현

등산객이 갈림길에서 봉쇄된 방 두 곳, 강제 왕복로, 제자리 회전판, 우회로, 정상 출구 중 한 곳으로 이동한다. 지도에 적힌 간선을 직접 따라 가능한 행동열을 별도로 열거한다. 깊이 0~4에서 끝 상태 또는 순환 구성 상태를 기준으로 경고를 구별하고 최단·사전순 경로와 실제 엔진 재생을 대조한다. 다른 국면에서는 교착과 순환을 각각 12개 만들어 출력 상한을 검사한다. 시간 취소, 상태 한도, 검색 취소도 검사한다.

- 기준 버전에서 새 시험 3개 중 2개가 실패하고 1개가 통과했다. 두 번째 봉쇄 장소와 별도 순환이 누락됐고, 12개 분기 중 종류별 1개만 반환했다.
- 후보에서 같은 시험 3개가 모두 통과했다. 기존 탐색·독립 그래프 오라클을 포함한 선별 회귀는 27개, 임시 사본의 전체 pytest는 364개가 통과했다. Ruff와 mypy 검사가 통과했다.

## 고정 측정

각 칸은 기준 → 후보의 실제 분자/분모다. 개발군 90개는 주평가 150개에 포함된다. 두 사본 모두 모든 사례가 COMPLETE였다.

| 지표 | 개발군 | 주평가 |
| --- | --- | --- |
| 사례 단위 정밀도 | 28/30 → 28/30 | 33/38 → 34/38 |
| 결함 재현율 | 28/60 → 28/60 | 33/100 → 34/100 |
| 경고 단위 정밀도 | 32/36 → 38/46 | 38/52 → 46/69 |
| 경고 재생 성공 | 36/36 → 46/46 | 52/52 → 69/69 |
| 정상 대조군 오탐 | 0/30 → 0/30 | 0/50 → 0/50 |
| 유형·원인 위치 동시 재현 | 2/60 → 2/60 | 2/100 → 2/100 |
| 탐색 방문 상태 합계 | 5,347 → 5,347 | 11,384 → 11,384 |

입력 해시, 기준·후보의 백엔드 해시, 탐색 한도, 수치와 환경은 [전체 집계](aggregate.json)에 있다. 복사한 외부 구현이나 평가용 원문은 연구 산출물에 포함하지 않았다.

## 재현

저장소 루트에서 실행한다. 아래 명령은 기준 버전과 후보 버전을 임시 worktree 두 곳에 분리한다. 제품 작업 트리에 패치를 적용하지 않는다. `PY`는 README로 설치한 Python 개발 환경의 인터프리터다.

```bash
REPO=$(pwd)
LAB=$(mktemp -d)
BASE=9e254b8d0b7d207c4db0de49fc48737a08273f0c
EXPERIMENT="$REPO/benchmarks/experiments/board-progress-alternatives"
PY="$REPO/.venv/bin/python"
git worktree add --detach "$LAB/control" "$BASE"
git worktree add --detach "$LAB/candidate" "$BASE"
for variant in control candidate; do
  cp "$EXPERIMENT/test_distinct_progress.py" "$LAB/$variant/tests/regression/"
done
git -C "$LAB/candidate" apply --check "$EXPERIMENT/alternatives.patch"
git -C "$LAB/candidate" apply "$EXPERIMENT/alternatives.patch"
```

첫 명령은 의도한 두 실패를 재현하고 두 번째 명령은 후보를 검증한다.

```bash
(cd "$LAB/control" && PYTHONPATH="$PWD/backend" "$PY" -m pytest -q tests/regression/test_distinct_progress.py)
(cd "$LAB/candidate" && PYTHONPATH="$PWD/backend" "$PY" -m pytest -q tests/regression/test_distinct_progress.py)
for variant in control candidate; do
  for split in dev primary; do
    (cd "$LAB/$variant" && "$PY" benchmarks/run.py --split "$split" --out "$LAB/$variant-$split")
  done
done
```

제품 반영 없이 검토할 수 있도록 [실험 패치](alternatives.patch)와 [독자 회귀 시험](test_distinct_progress.py)을 보관한다.
