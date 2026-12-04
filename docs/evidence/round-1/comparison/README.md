# 출석 포인트 사례의 독립 대조

2026-12-04 KST에 고정된 동아리 출석 모델을 두 방식으로 계산했다. 출석 세 번에서 가입 기수별 보너스 규칙의 정상 최고 보상은 50점, 탈퇴를 포함한 경로의 최고 보상은 90점이었다. 보너스를 평생 한 번으로 제한하면 양쪽 모두 50점이었다. 이 라운드에서 실행한 대상은 독립 전수 계산기와 Z3다. 제품 엔진·브라우저와의 대조는 후속 검증 항목이다. [출석 fixture](../../../../examples/club-attendance/model.yaml)

## 비교 방법과 결과

- 원본 YAML의 SHA-256은 `0b7163f7cc1b8f9f7e4945ba0b075e244ac94c3ba4f91a96c96dce83736de503`이다. 동작 세 개, 한 명의 회원, 초기 상태 전부 false, 가입 중인 종점, 최대 8단계를 고정했다. 탈퇴를 한 번도 포함하지 않은 경로를 정상군으로 삼았다. 검색 범위에서는 기여 상한 10회와 보상 상한 1,000점에 도달할 수 없다.
- 독립 오라클은 빈 경로를 포함한 행동열 9,841개를 생성해 각 가입 기간을 `가입 → 출석 0회 이상`이라는 문법으로 확인했다. 합법 경로는 88개, 마지막 상태가 가입 중인 경로는 54개였다. 기여당 10점과 보너스를 받을 수 있는 기간 수로 보상을 계산했다. 최댓값이 같으면 길이, 행동 ID 사전순으로 대표 경로를 정했다. 전체 결과에는 양쪽 대표 경로가 들어 있다. [전수 계산 코드](club_oracle.py) · [전체 실행 출력](enumerated.json)
- Z3에는 가입 상태, 기수 내 출석 여부, 평생 출석 여부와 보상 전이를 직접 수식으로 작성했다. 8칸보다 짧은 경로는 종료 뒤에만 허용되는 빈 칸으로 표현했다. 기여 0~8, 해석 2개, 정상 여부 2개로 나눈 총 36개 최적화 문제가 전수 결과와 일치했다. 경로가 존재하면 최적화 하한=상한을 확인했다. 출력의 null은 해당 제약에서 가능한 경로가 없어 solver가 UNSAT를 반환한 경우다. UNKNOWN은 실행 오류로 처리한다. [솔버 모델](club_z3.py) · [전체 실행 출력](z3.json)
- 스코프 해석, 유효 및 무효 경로, 모든 기여 그룹의 격차, D=7에서 최대 격차 20을 확인하는 독립 회귀 검사 4개가 모두 통과했다. [검사 코드](check_club.py) · [검사 로그](check.log)

| 출석 횟수 | 기수별 정상 최고 | 기수별 탈퇴 포함 최고 | 평생 정상 최고 | 평생 탈퇴 포함 최고 |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 |
| 1 | 30 | 30 | 30 | 30 |
| 2 | 40 | 60 | 40 | 40 |
| 3 | 50 | 90 | 50 | 50 |
| 4 | 60 | 80 | 60 | 60 |
| 5 | 70 | 90 | 70 | 70 |
| 6 | 80 | 경로 없음 | 80 | 경로 없음 |
| 7 | 90 | 경로 없음 | 90 | 경로 없음 |
| 8 | 경로 없음 | 경로 없음 | 경로 없음 | 경로 없음 |

## 재현 방법과 출처

macOS 26.7.3 arm64, Python 3.14.7, z3-solver 4.15.4.0(Z3 4.15.4)에서 실행했다. 이 디렉터리에서 아래 명령을 실행한다. 프로젝트 런타임과 별개인 임시 가상환경에만 Z3가 필요하다. 입력과 솔버 식은 이 비교를 위해 직접 작성했다. Z3는 수정하지 않았으며 배포 파일에 솔버를 포함하지 않는다. 공식 PyPI 휠을 비교용으로 설치했다. [릴리스 메타데이터](https://pypi.org/project/z3-solver/4.15.4.0/) · [Microsoft MIT 라이선스](https://github.com/Z3Prover/z3/blob/z3-4.15.4/LICENSE.txt)

```sh
python3 -B check_club.py
python3 -B club_oracle.py > /tmp/rulebreak-enumerated.json
diff -u enumerated.json /tmp/rulebreak-enumerated.json
comparison_env=$(mktemp -d)
python3 -m venv "$comparison_env/venv"
"$comparison_env/venv/bin/python" -m pip install --only-binary=:all: z3-solver==4.15.4.0
"$comparison_env/venv/bin/python" -B club_z3.py > /tmp/rulebreak-z3.json
diff -u z3.json /tmp/rulebreak-z3.json
```

## 경쟁 도구와 선행 연구

| 도구·자료 | 확인한 기능 | 이번 비교에서 확인한 범위 |
|---|---|---|
| Alloy | 유한 스코프의 모델에 대해 assertion 반례 또는 predicate 만족 인스턴스를 찾는다. | 공식 문서 확인. [언어 명세의 Commands](https://alloytools.org/spec.html#commands) |
| TLA+ TLC | 명시 상태를 탐색해 safety와 liveness를 검사한다. | 공식 문서 확인. [TLA+ 도구 설명](https://lamport.azurewebsites.net/tla/tools.html) |
| OPA | 작성한 Rego 정책을 테스트 규칙 및 입력과 함께 실행한다. | 공식 문서 확인. [정책 테스트](https://www.openpolicyagent.org/docs/policy-testing) |
| Z3 | 제약식과 목적 함수를 받아 최적화한다. 여러 목적의 사전식 또는 Pareto 순서를 지원한다. | 기여도와 정상 여부를 직접 수식화해 양 군의 최댓값을 실제 계산했다. 이번 예제는 각 군을 고정한 단일 목적 최적화를 사용했다. [공식 최적화 설명](https://microsoft.github.io/z3guide/docs/optimization/combiningobjectives/) |
| GEEvo | 그래프형 게임 경제를 생성하고 자원량의 표본 분포로 적합도를 계산해 진화 알고리즘으로 균형을 조정한다. | 직접 경쟁 후보 문헌 검색 및 저자 구현 문서 확인. [Rupp와 Eckert의 GEEvo](https://github.com/FlorianRupp/GEEvo-game-economies/blob/master/README.md) |
| Abstract Model Repair | CTL 속성을 만족시키도록 Kripke 구조의 변화를 최소화하는 수리 문제를 다룬다. | 모델 수리·최소 변경에 대한 선행 연구 검토. [Chatzieleftheriou 외, 원문](https://cs.uwaterloo.ca/~bbonakda/Publications/NFM12/NFM12.pdf) |

이 비교에서 Z3가 수치 결과를 도출하려면 보너스 상태, 종점, 기여도, 정상 분류, 두 군의 최적화 문제를 모델 작성자가 지정해야 했다. RuleBreak가 보여 주어야 할 차별점은 기여도를 명시한 규칙 하나에서 두 군의 최고 보상과 경로를 찾고, 정상 시나리오 보존 및 수정 뒤 새 탐색까지 사용자 흐름으로 연결하는 것이다. 현재 비교로 도구 간 속도 우위, 제품 독창성 점수, 제품 엔진의 정확성을 확정할 수 없다.

## 다른 fixture의 독립 검토

- 퀘스트는 `complete, claim`으로 기여 1건에 15점을 지급한다. 깊이 8이면 영수증 재발행을 6회 더 할 수 있어 최고 105점, 차이는 90점이다. 지급 뒤에는 수정된 조건 `not reward_paid`가 거짓이어서 재발행 행동은 계속 허용되면서 추가 점수는 0점이다. [모델과 기댓값](../../../../examples/quest-receipt/contract.json)
- 봉사 포인트는 모든 유효 경로에서 `4 × books + 9 × sessions`다. 따라서 두 기여 항목이 각각 같은 경로끼리는 격차가 0이다. 두 항목을 합으로만 묶으면 1권 정리와 멘토링 1회가 섞여 5점의 가짜 차이가 생긴다. [모델과 기댓값](../../../../examples/volunteer-points/contract.json)
- 검토 시점에 `.venv/bin/python -m pytest -q tests/test_examples.py`로 계약 테스트 9개가 통과했다. 이 테스트는 예제에 한해 독립 인터프리터를 사용한다. 정식 엔진 통합 결과는 별도로 확인해야 한다.
