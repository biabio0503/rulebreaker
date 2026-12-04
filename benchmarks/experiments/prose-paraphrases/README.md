# 자유 서술 규칙의 독립 한·영 평가

**충분히 명세된 새 규칙 24개에서 실행 동작이 원문과 일치한 비율은 두 버전 모두 0/24였다.** 24개 모두 실행 가능한 후보를 생성하지 않았다. 두 버전 모두 자세한 문법에 맞춘 기존 공개 대조 문장에서는 정확한 모델을 생성했다. 공개 대조는 아래의 새 평가에 포함하지 않았다.

| 동일 입력·채점 기준 | 기준 `1fd3c69` | 후보 `dbb731a` |
|---|---:|---:|
| 새 입력 HTTP 200 | 32/32 | 32/32 |
| 충분한 명세에서 소스가 있는 입력 | 0/24 | 0/24 |
| 충분한 명세에서 행동·값·종료가 모두 일치 | 0/24 | 0/24 |
| 한국어 / 영어 의미 재현 | 0/12 · 0/12 | 0/12 · 0/12 |
| 직접 표현 / 바꿔쓰기 의미 재현 | 0/12 · 0/12 | 0/12 · 0/12 |
| 충분한 명세의 4가지 표현이 모두 일치한 메커니즘 | 0/6 | 0/6 |
| 불완전 명세에서 임의 모델 보류 | 8/8 | 8/8 |
| 불완전 명세에서 `questions`에 질문 제공 | 0/8 | 0/8 |
| 기존 공개 한국어 8개 회귀의 후보 및 기대 경로 일치 | 0/8 | 0/8 |
| 별도 공개 양성 대조의 실제 의미 일치 | 1/1 | 1/1 |

2026-12-04 평가자가 제품 파서와 분리해 신규 32문장과 기대 행동을 작성해 동결한 뒤 두 버전을 비교했다. 충분한 규칙은 자원 선택·점수 종료·교환·초과 이동 예외·턴 권한·첫 행동 보너스를 포함한다. 두 정보 부족 조건은 누락한 수치나 외부 결정을 임의 생성하지 않고 질문할 수 있는지 평가한다. 후보 제품을 고정할 때까지 개별 입력, 기대값 및 예상 실패는 제품 개발자에게 제공하지 않았다. 각 버전에서 기존 사례 8개를 포함하여 실제 HTTP 요청 40회를 실행하고 응답 전체를 동결한 뒤 독립 채점했다. 기본 오프라인 템플릿을 사용했으며 외부 보드게임 최종 봉인 자료의 제품 실행 횟수는 0이다.

새 문장을 받은 두 제품은 후보 없이 검토 안내를 반환했다. 잘못된 실행 모델을 제공한 사례도 0건이므로 **생성된 후보 중 정확도는 분모가 0인 N/A**다. 표현을 다르게 한 24문장의 모델 생성 실패가 사라지는 것은 아니다. 정보가 부족한 8문장은 양쪽 모두 보류했으나, 확인해야 할 사항을 질문 배열에 넣지 않았다. 합성된 작은 게임·표현의 임의표본이며 모든 게임 또는 한국어·영어 사용자의 번역 성공률을 추정하지 않는다.

실행 경로 점검을 위해 이미 공개돼 있던 돌 7개, 한 번에 1개 또는 3개 가져가기 문장도 별도로 실행했다. 각 버전은 실제 컴파일 가능한 모델 하나를 생성했다. 독립 인터프리터가 전체 8개 도달 상태에서 2개 행동의 허용·거부, 16개의 다음 상태, 각 국면의 종료 여부를 모두 확인했다. 돌이 1개나 2개 남은 상태에서 3개 가져가기는 거부되고, 더미가 비었을 때는 이후 모든 수가 거부됐다. 채점기 자체의 양성·음성 검사는 19/19였다. [공개 대조 문장](calibration-input.json) · [독립 실행 대조](calibration.py)

## 지문과 자료

| 항목 | 기준 | 후보 |
|---|---|---|
| 전체 제품 Git 커밋 | `1fd3c69e4ce7e4145cbfa1e547017cb8c1501b4f` | `dbb731a42da173d75561933e4381b2dcb2d0b681` |
| 신규 32개·기존 8개 원본 응답 SHA-256 | `ca5bdd4c019bc52aedec30693f6d68224a4eeb0188e31542c4c8d6e00402c2e8` | `6a4e56f01cbe9a3e7680462c445d1db60017428c9c6b93db47cb022e664f6564` |

[평가 계약과 동결 지문](PROTOCOL.md) · [공개된 입력](cases.json) · [동결한 원본 전이 함수](design-oracle-seal.txt) · [실행용 전이 함수](design_oracle.py) · [개별·집계 채점, 기준](baseline-grades.json) · [개별·집계 채점, 후보](candidate-grades.json) · [원본 응답, 기준](baseline.json.gz) · [원본 응답, 후보](candidate.json.gz)

채점기가 봉인 원본 함수와 저장소 형식으로 정리한 실행 함수의 Python 구문 트리 일치를 확인한다. [동결된 채점 함수](score-protocol-seal.txt)도 실행 함수와 선언이 같고 최상위 import 정렬만 바뀌었는지 검사한다. 측정 뒤 공개한 **이 32개는 이후 개발에서 회귀용으로만 사용**한다. 이후 제품을 해당 문장으로 조정하더라도 새 독립 평가의 일반화 성과로 집계하지 않는다.

## 재실행

저장소 루트에서 동결된 응답을 재채점하고 실제 대조 입출력을 재생할 수 있다.

```sh
P=benchmarks/experiments/prose-paraphrases
PYTHONPATH=benchmarks .venv/bin/python -B "$P/selfcheck.py"
PYTHONPATH=benchmarks .venv/bin/python -B "$P/calibration.py"
for v in baseline candidate; do
  PYTHONPATH=benchmarks .venv/bin/python -B "$P/grade_predictions.py" \
    --inputs "$P/cases.json" --historical benchmarks/reports/independent-prose-inputs.json \
    --outputs "$P/$v.json.gz" --report "/tmp/rulebreak-prose-$v-grades.json"
done
```

원시 제품 응답을 새로 생성할 때는 대상 Git 커밋이 로컬에 있어야 한다. 공개 후의 재실행은 회귀 확인이다.

```sh
P=benchmarks/experiments/prose-paraphrases
for rev in 1fd3c69 dbb731a; do
  .venv/bin/python -B "$P/freeze_predictions.py" --revision "$rev" \
    --inputs "$P/cases.json" --out "/tmp/rulebreak-prose-$rev.json.gz"
  .venv/bin/python -B "$P/freeze_predictions.py" --revision "$rev" --only-new \
    --inputs "$P/calibration-input.json" --out "/tmp/rulebreak-control-$rev.json.gz"
done
```

## 공개 후 회귀와 별도 트랙 질문 시험

`79ffe3e599419e61a9d0a54bb753056b5f476cd4`에서 위 32개와 과거 8개를 동일 수집기·동결 채점기로 다시 측정했다. **공개 후 회귀**이므로 최초 두 버전의 독립 결과와 구분한다. HTTP는 40/40 성공했다. 충분한 명세 24개는 후보 및 의미 일치 0/24(한국어 0/12, 영어 0/12), 불충분한 명세 8개는 모델 보류 8/8·질문 배열 제공 0/8, 과거 8개는 후보 및 기대 경로 일치 0/8이었다. 동결 원시 응답 SHA-256은 `e4ae6650d481827bd7ad8c1cf65b56bbbe04ae69d53501b30886154cb3c4a3e3`이다. [회귀 응답](published-regression-79ffe3e.json.gz) · [회귀 채점](published-regression-79ffe3e-grades.json)

독립 평가자는 지원 문법 내에서 기존 자료와 다른 트랙을 별도로 작성했다. 출발점 2, 도착점 11, 선택 가능한 전진량은 4 또는 5다. 초과 이동 규칙을 쓰지 않은 원문은 실제 초안 API에서 **후보 0개, 질문 1개, 서로 다른 선택지 2개**를 반환했다. 초과 금지와 도착점 정지를 각각 선택한 뒤 얻은 모델을 임시 프로젝트에 별도로 저장하고 실제 시뮬레이션 API로 실행했다.

| 선택 | 5칸 전진해 7에 도달한 뒤 다시 5칸 시도 | 후속 4칸 이동 |
|---|---|---|
| 초과 금지 | 거부, 위치 7 유지, 미종료 | 11 도착·승리. 이후 수는 `TERMINAL`로 거부 |
| 초과하면 목표에서 정지 | 허용, 11 도착·즉시 승리 | `TERMINAL`로 거부, 위치 11 유지 |

두 모델 모두 정확히 맞게 이동하는 2→7→11에서는 둘 다 허용하고 11에서 승리했다. 추가로 비공개 심판표가 이동량을 바꾼다는 미정 조항을 넣으면 선택 전과 두 선택 후 세 경우 모두 후보 0개·제시 선택지 0개였다. 확인 질문 한 사례의 검증은 공개 24개 자유 서술의 번역 성공률을 바꾸지 않는다. [새 트랙 원문과 기대값](track-question-input.json) · [전체 초안과 시뮬레이션 응답 요약](track-question-79ffe3e.json) · [API 재현 코드](track_question_audit.py)

```sh
P=benchmarks/experiments/prose-paraphrases
.venv/bin/python -B "$P/freeze_predictions.py" --revision 79ffe3e \
  --inputs "$P/cases.json" --out /tmp/rulebreak-prose-79ffe3e.json.gz
PYTHONPATH=benchmarks .venv/bin/python -B "$P/grade_predictions.py" \
  --inputs "$P/cases.json" --historical benchmarks/reports/independent-prose-inputs.json \
  --outputs /tmp/rulebreak-prose-79ffe3e.json.gz --report /tmp/rulebreak-prose-79ffe3e-grades.json
.venv/bin/python -I -B "$P/track_question_audit.py" --out /tmp/rulebreak-track-79ffe3e.json
```
