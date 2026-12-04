# 한국어·영어 자연어 개발 실험

기준 제품은 `9a7eed9`다. 이 폴더의 공개 코퍼스 측정은 이미 독립 시험에 사용한 문장과 당시의 실행 의미 판정기를 재사용한다. 새 V2 독립 평가 점수는 별도로 보관한다. 제품은 원문만 받고, 채점 과정이 고정 후보와 기대 행동을 대조한다. Git에서 추출한 제품의 HTTP 초안 응답, 재생과 명사 원문 위치를 확인한다.

| 공개 패널 | 기준 | 역할 연결 2316568 | 능동·수동 조건 895d8c5 | 게임 내 보상 b2d8dc4 | 정수 상태 ee57784 |
|---|---:|---:|---:|---:|---:|
| 공식 규칙 한 절 | 8/20 | 8/20 | 8/20 | 8/20 | 8/20 |
| 완전 명세 자유 서술 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 |
| 별도 버림의 명사 및 반사실 검증 | 0/8 | 미측정 | 2/8 | 2/8 | 2/8 |

마지막 제품의 공식 절은 한국어 4/10, 영어 4/10이다. 자유 서술은 한국어 0/12, 영어 0/12다. 버림은 한국어 0/4, 영어 2/4이며 두 후보의 원인·대상·강제 여부 16가지 조합이 모두 맞았다. 8개 불완전 명세에서는 후보를 모두 보류했으며 질문을 내놓은 사례는 없었다. 신규 개발 테스트의 초기값·출발지·경계 확인 기능은 별도 사례로 검증했다. [언어별 집계와 지문](public-ee57784.json)

세 가지 구현 변경은 각각 효과를 다르게 냈다. 선언한 장소·객체로 행동의 인자를 결합하는 방식은 여러 절에 걸친 자원 이동에서 정확한 전이를 만들었다. 능동·수동 조건의 역할을 원문 위치에 연결하자 공개 버림 패널에서 영어 두 문장이 개선됐다. 자원 행동에 보상을 결합하거나 별도 유한 정수 상태 언어를 추가한 뒤에도 공개 자유 서술의 전체 실행 의미 일치는 0건이었다. 새 상태 언어는 명시된 도메인에서 경계 밖으로 나가는 행동이 실제로 도달 가능한지 전수 조사한다. 잘 정의된 두 언어의 규칙, 임의로 추가된 미지원 조건, 초기값 또는 경계를 확인한 후의 행동을 각각 검사한다. [국면별 재생 테스트](../../tests/test_grounded_prose.py) · [수치 전이 테스트](../../tests/test_counter_draft.py)

공개 실험은 다음과 같이 재실행한다. 출력 경로에 원본 응답, 개별 성적, 언어별 집계와 SHA-256이 생성된다.

```sh
.venv/bin/python benchmarks/nlp_v2_dev/public_regression.py --revision ee57784 --out /tmp/rb-prose-public
.venv/bin/pytest -q tests/test_board_language.py tests/test_grounded_prose.py tests/test_counter_draft.py
```

## 온디바이스 구조화 추출 비교

Stanza는 토큰화, 품사, 형태, 구문 관계를 제공한다. 게임에서 어느 선택이 합법인지, 경계를 넘을 때 종료할지 정지할지에 대한 의미 표현과 전이 검증은 별도로 구현해야 한다. 설치 환경에서 Stanza, spaCy, Kiwi, PyTorch, Transformers, llama.cpp 및 Ollama 실행 파일·기본 모델 저장소를 찾지 못했다. Stanza 모델이나 외부 언어 모델을 다운로드하지 않았다. [Stanford Stanza의 모델 구성](https://stanfordnlp.github.io/stanza/download_models.html)

구조화 출력을 제한하는 PICARD 연구는 SQL 생성에서 문법 검사를 디코딩 과정에 적용했다. 여기서는 기존 macOS 26.7.3의 온디바이스 Foundation Models와 SDK 26.5를 사용해 게임의 정수 상태, 변화량, 경계, 종료와 원문 근거를 추출하는 방식을 구현했다. 제품과 분리된 연구 실행기다. 사용자의 문서나 봉인 자료를 전달하지 않았으며, 저장소에는 자체 작성 Swift 소스만 들어 있다. Swift 컴파일러·프레임워크·모델 가중치·바이너리는 배포물에 포함하지 않는다. SDK가 보고한 가용성 외에 OS 모델의 정확한 가중치 digest는 확인할 수 없었다. [PICARD 연구](https://aclanthology.org/2021.emnlp-main.779/) · [Apple 시스템 모델 가용성](https://developer.apple.com/documentation/foundationmodels/systemlanguagemodel/availability-swift.property)

`a11ca53`에서 추출 스키마와 판정 절차를 고정했다. 샘플 한 건에서 수량 5와 행동 remove를 추출했다. 더 복잡한 개발 샘플에서는 지원 표시와 확인 질문이 동시에 나오고 최대 2인 상태의 종료값을 7로 제시했다. 검증기는 미완료·질문, 원문 밖의 인용, 양과 출처의 불일치, 비정상 범위, 누락된 문장 및 DSL 전이 불일치를 보류한다. Swift 프로그램은 표준 입력으로 규칙 하나만 받는다. 각 모델 호출에는 17초 한도를 둔다.

| 공개 40문장 실험 | 한국어 | 영어 |
|---|---:|---:|
| 충분한 24개 중 전체 의미 일치 | 0/12 | 0/12 |
| 불완전 8개 중 질문 배열에 응답 | 2/4 | 4/4 |
| 충분한 24개 중 불필요한 질문 | 10/12 | 9/12 |

총 172.05초가 걸렸다. 31건은 질문이 포함된 응답을 보류했고 9건은 모델 프로세스가 실패했다. 공개 8개 과거 회귀도 실행 의미 일치 0/8이다. 질문의 정답 여부와 응답 뒤 의미 복원은 이 실험에서 채점하지 않았다. 후보가 0건이므로 자동 변환을 위한 제품 도입 근거가 없다. [지문·실행 시간](results/direct/collection-summary.json) · [분리 채점](results/direct/grades.json) · [원본 응답](results/direct/responses.json.gz)

재현에는 모델이 사용 가능한 macOS 26 이상, Xcode의 FoundationModels SDK 및 로컬 모델 서비스 접근이 필요하다. Linux와 기본 RuleBreak는 이 실험에 의존하지 않는다.

```sh
swiftc benchmarks/nlp_v2_dev/finite_position.swift -o /tmp/rb-fm-position
.venv/bin/python benchmarks/nlp_v2_dev/public_regression.py --revision b2d8dc4 --out /tmp/rb-prose-b2
.venv/bin/python benchmarks/nlp_v2_dev/foundation_panel.py --architecture direct --binary /tmp/rb-fm-position --frozen-templates /tmp/rb-prose-b2/prose.json.gz --out /tmp/rb-fm-direct
PYTHONPATH=benchmarks .venv/bin/python benchmarks/experiments/prose-paraphrases/grade_predictions.py --inputs benchmarks/experiments/prose-paraphrases/cases.json --historical benchmarks/reports/independent-prose-inputs.json --outputs /tmp/rb-fm-direct/responses.json.gz --report /tmp/rb-fm-direct/grades.json
```

## 통제 문장 재서술 실험

Shin 등의 실험은 자연어를 한정된 문법의 문장으로 다시 서술한 다음 의미 표현으로 변환한다. `40be088`에서는 같은 아이디어를 원문별로 따로 시험한다. 모델은 각 원문 문장과 그에 대응하는 통제 영어 문장을 출력한다. 원문 전체와 발췌문이 일치하는지, 재서술 문장의 숫자가 해당 원문에 있는지, 결정적 변환기가 하나의 확인 가능한 후보를 만드는지 검사한다. 출처·문법 검사는 최종 의미 점수와 구분한다. 의미 점수는 별도 전이 판정기가 준다. [통제 자연어 의미 파싱 연구](https://aclanthology.org/2021.emnlp-main.608/)

```sh
swiftc benchmarks/nlp_v2_dev/canonical_rewrite.swift -o /tmp/rb-fm-rewrite
.venv/bin/python benchmarks/nlp_v2_dev/foundation_panel.py --architecture rewrite --binary /tmp/rb-fm-rewrite --frozen-templates /tmp/rb-prose-public/prose.json.gz --out /tmp/rb-fm-rewrite-results
PYTHONPATH=benchmarks .venv/bin/python benchmarks/experiments/prose-paraphrases/grade_predictions.py --inputs benchmarks/experiments/prose-paraphrases/cases.json --historical benchmarks/reports/independent-prose-inputs.json --outputs /tmp/rb-fm-rewrite-results/responses.json.gz --report /tmp/rb-fm-rewrite-results/grades.json
```

재서술 실험의 40건은 88.14초가 걸렸다. 25건은 재서술을 실행 문법으로 해석할 수 없었고, 7건은 인용한 원문에서 수치를 뒷받침할 수 없었으며, 8건은 원문 전체 대응에 실패했다. 충분한 자유 서술의 전체 의미 재현은 한국어 0/12와 영어 0/12다. 이 방식도 제품 경로에 포함하지 않았다. [실험 집계](results/rewrite/collection-summary.json) · [채점](results/rewrite/grades.json)

자체 변환기는 `317067d`에서 동결했다. 이 커밋은 범위를 명시하지 않은 수치 국면에 대해 초기값·변화량·종료식으로 도달 집합을 계산한다. 실험 한계를 넘는 최초 전이가 있으면 범위를 질문한다. 공개 성적은 이전 제품과 같다. 추가로 독립 V2 자유 서술에서 `ee57784`는 한국어·영어 각각 기본 0/2, 바꿔쓰기 0/2, 확인 응답 후 0/1이었다. [공개 제품 성적](public-317067d.json)
