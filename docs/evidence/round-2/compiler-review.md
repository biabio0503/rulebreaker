# 독립 컴파일러 검토

2026-12-04 KST, macOS arm64, Python 3.11.18. 별도 검토 에이전트가 컴파일러 개발 중인 작업 사본에서 입력 경계와 진단을 수동 재현했다. 수정 후 커밋 `ebe5810`의 DSL 소스로 재검증했다. 검토자가 추가한 회귀 테스트 파일의 SHA-256은 `b0a56bec08be3da2aa3ecba5857fea649fcdf7a2d71f1420923ce81c250dddd4`다. [검토 테스트](../../../tests/test_compiler_review.py)

| 항목 | 수정 전 관찰 | 수정 후 확인 |
|---|---|---|
| 명시적 스칼라 태그 | 잘못된 명시적 boolean이 YAML 생성자에서 `KeyError`를 발생시켰다. | 컴파일러가 구조화된 오류를 반환한다. 이스케이프한 단독 대리 코드 포인트와 원문 제어 문자도 오류로 반환한다. |
| 상태 타입 진단 | boolean 필드의 잘못된 `initial: 7`은 내부 타입 이름을 경로에 넣고 7행 5열로 안내했다. | 실제 값 위치 8행 14열과 경로 `state.joined.initial`을 확인했다. 중복 이름은 두 번째 선언을 가리킨다. |
| 효과 진단 | 잘못된 `add_reward` 값에 존재하지 않는 `set` 키를 채우라고 안내했다. | 실제 효과 값의 경로와 열을 확인했다. |
| 기여 증가량 | YAML 정수 -1을 거부하면서 표현식 문자열로 쓴 -1을 받아들였다. | `-1`, `"-1"`, `"-(1)"` 세 표기가 모두 해당 value 위치에서 거부된다. |
| enum 비교 | 같은 멤버를 다른 순서로 선언한 두 필드가 호환되지 않았다. | 순서를 바꿔 선언한 매개변수와 상태를 비교했다. 멤버 집합이 다른 경우는 거부됐다. |

한국어·이모지 주석과 표현식 공백 및 괄호 변경에서 의미 해시를 비교했다. 정상 행동 정책, actor/shared scope, 보상, 초기 상태, 종점을 각각 바꾸면 해시가 변했다. actor 수와 매개변수 조합은 4,096개 경계값을 통과시켰고 그 초과를 거부했다. 매개변수 이름의 범위와 충돌, 정수와 boolean의 비교, enum 키워드형 멤버도 검사했다.

| 명령 | 결과 |
|---|---|
| `.venv/bin/pytest -q tests/test_compiler_review.py` | exit 0, 28 passed, 0 skipped, 0.17s |
| `.venv/bin/pytest -q tests/test_schema.py tests/test_dsl.py tests/test_expressions.py tests/test_compiler_review.py` | exit 0, 106 passed, 0 skipped, 0.26s |
| `.venv/bin/ruff check tests/test_compiler_review.py` | exit 0 |

**다음 단계에서 확인할 항목.** `Compiled`의 외부 레코드는 frozen이지만 내부 Pydantic 모델과 컬렉션은 가변이다. 검토 시 컴파일 결과의 action.effects 목록을 직접 변경해도 이미 만든 digest가 유지됐다. 저장 어댑터와 패치 생성기가 기준 모델을 복제하고 원본 hash 및 재생 결과를 보존하는지 T-04·T-07 통합 검증에서 확인할 필요가 있다. 이번 검토 범위는 T-02의 컴파일 및 입력 진단이다.
