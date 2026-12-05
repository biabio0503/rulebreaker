# 화면에 사용하는 분석 자료

제품 엔진 `4dd5ba2`, 제출 준비 트리 `60e7386`에서 FastAPI `TestClient`와 임시 SQLite를 사용했다. 6회 모두 Studio가 쓰는 `POST /api/v1/semantic/result?include_violation_step=true&explanation_version=2`를 호출했다. 아래 값은 저장한 응답의 표시용 투영이다. 발표자가 프로토타입에서 실행하는 시나리오와 실시간 제품 분석을 구분한다.

| 화면 자료 | 실제 입력과 의무 | 결과 | 상태 / 행동 검사 |
|---|---|---|---:|
| 행사 환불 | 공개 행사 `p25092fcbf8` 모델과 별도 계약 3개, B | `CONFIRMED` · `refund_amount` 위반 | 7 / 35 |
| 수정 후 재검사 | 같은 계약과 예산, `cancel`의 `cash + 3`을 `cash + 1`로 수동 변경 | `INCONCLUSIVE` · 환불 검사 2회, 위반 0회. `large_bib_deposit` 전제 성립 0회 | 7 / 35 |
| 탐색 미완료 | 원래 환불 모델과 계약, 상태 한도 2 | `INCONCLUSIVE` · `partial/state_limit` | 2 / 9 |
| 추론 위험 | 공개 테스트 `tests/test_action_symmetry.py`의 `source(["count > 0", "count > 0", True])` · A + 대칭성 | `POTENTIAL_RISK` · 첫 수에서 `turn` 허용, 유사 행동 `weave` 거절. 두 행동의 권한이 같다는 가정이 필요 | 2 / 7 |
| 정상 VIP 입장 | 공개 행사 `p6f38a4f2e4` 모델과 계약 2개, B | `PROVEN` · 해당 모델·계약의 도달 공간 탐색 완료. 별도 시뮬레이션에서 초대 제시 → 입장 둘 다 허용, 입장 시 티켓 없음 | 8 / 32 |
| 커넥트 포 끝내기 | 내장 예제 `examples/connect-four-endgame/model.yaml` 자체 의무 · A | `CONFIRMED` · 빨강 차례에 금색의 첫 수 허용 | 85 / 680 |

행사 원본과 의무의 저장소 경로는 `docs/optimization/2026-12-05/phase9-event-benchmark/inputs/{models,contracts}/<ID>.json`이다. 환불·VIP는 공개 평가용 모델이다. 카탈로그 수록과 예제 편집은 별도 제품 단계에서 다룬다. 환불 모델과 수정본 모두 모든 도달 상태를 탐색했지만 세 번째 계약의 전제는 한 번도 참이 되지 않았다. 반례의 기대 판정은 `true`, 관측은 `false`다. 엔진이 기록한 잔액 1 → 4와 계약식 `post_cash == pre_cash + 1`에서 기대 잔액 2를 읽는다.

## 표시 필드의 출처

| 필드 | 원본 또는 변환 |
|---|---|
| `origin`, `title` | 입력 파일 경로와 사람이 붙인 화면 이름. 수정본의 원본 경로는 수정 전 모델을 가리킨다. |
| `source`, `model`, `contracts` | API에 보낸 원문, 그 원문을 파싱한 객체, 제출한 추가 의무 배열. 행사 JSON은 YAML로 직렬화 후 분석해서 모든 소스 줄이 화면과 일치한다. |
| `budget`, `hash`, `sourceHash`, `contractHash` | 실제 반환 예산, 컴파일된 후보의 해시, 정확한 YAML 바이트의 SHA-256, 요청 `contract` 전체를 정렬·압축 JSON으로 직렬화한 표시용 SHA-256. 마지막 값에는 모드·예산·옵션도 들어간다. |
| `status`, `extent`, `reason`, `complete`, `states`, `transitions` | `analysis`의 총평·탐색 범위·종료 이유·계수. `complete`는 `search_extent == exhaustive`의 파생값이다. 계약 위반 여부와 적용 기회는 별도로 읽는다. 경과 시간은 이 응답에 없다. |
| `coverage`, `initial` | `analysis.contract_coverage.dynamic`, `candidate.initial`. 계약별 실제 검사·위반·전제·상태를 보존한다. |
| `findings[].step/steps` | `finding_details[].violation_step`, 증인의 `moves/trace`, `candidate_steps`를 순서대로 결합. 표시용 전후값은 각 수를 둔 참여자의 `state` 필드이다. 단계 0은 초기 상태다. |
| `expected/observed/observations` | 증인 원본의 `expected/actual/observed`. 조건의 참·거짓과 실제 잔액 등 관측값의 형식을 유지한다. |
| `causes/causeAnalysis`, `matched` | 같은 입력·후보 해시·증인으로 `/semantic/causes`, `/semantic/replay` 호출. `causes`는 조사 후보 배열이다. 환불 실행의 보호 수순은 0건, 지지된 최소 집합은 0건이다. |
| `graph` | 동일 원문을 임시 프로젝트 판본에 저장한 뒤 `GET /revisions/{id}/graph`로 받은 정적 노드·간선·위치. 증인 없이 얻은 그래프의 읽기 참조는 실제 수에서 평가한 피연산자를 뜻하지 않는다. |
| `vip.normalPath` | 같은 판본에서 `POST /simulate`로 실행한 `present_invite`, `enter`의 허용 여부와 최종 상태. 정상 실행 예시는 반례 개수에 포함되지 않는다. |

## 다시 캡처하기

저장소 루트에서 프로젝트 개발 의존성이 설치된 Python으로 `PYTHONPATH=backend .venv/bin/python docs/design/phase11/evidence/capture.py /tmp/rulebreak-design-fixtures.json`을 실행한다. 인자는 출력 파일 경로다. 제품 DB와 평가 파일은 읽고 쓸 대상에서 제외되며, 캡처 전용 DB는 임시 디렉터리에서 자동 정리된다.

모든 사례에서 기본 예산은 깊이 24, 상태 12,000, 행동 검사 1,000,000, 3초다. 미완료 예시는 상태 한도만 2로 바꾼다. 세 발견 모두 동일 입력에서 증인 재생 일치를 확인했다. 스크립트가 환불 수정, 제한 종료, VIP 예외와 게임 위반을 검사한다. 두 차례 독립 프로세스에서 같은 출력 바이트를 얻었다. 원본 JSON SHA-256은 `1046177fcc0a4d26443ec1eb7aa033f88831476ae1c2276fe4f9c232476a5d3e`다.

오프라인 HTML은 이 JSON 앞에 `window.RULEBREAK_CAPTURES = `를, 끝에 세미콜론을 붙인 [로컬 스크립트](../prototype/captures.js)를 읽는다. 데이터는 현재 문서의 브라우저 메모리 안에서 사용한다.

## 화면 자료의 제작과 권리

current/의 PNG는 Phase 10 실제 로컬 제품을, workspace/의 PNG는 이 브랜치의 자체 제작 프로토타입을 Chromium으로 캡처했다. review-before는 수정 전 디자인이다. 외부 서비스 화면·개인 참가자 데이터·다운로드한 글꼴을 포함하지 않는다. 코드 아이콘은 기존 프로젝트의 브랜드와 선 도형 어휘를 재사용하고 새 조작 도형을 직접 작성했다. 프로젝트의 MIT 조건과 기존 구성 요소 원장을 따른다. [프로젝트 라이선스](../../../../LICENSE) · [의존성 및 도구](../../../third-party/tools.json)
