# 로컬 분석 API

기본 경로는 `/api/v1`이다. `GET /openapi.json`에서 실행 중인 서버의 타입과 제한을 읽을 수 있다.

| 엔드포인트 | 입력 및 결과 |
|---|---|
| `POST /semantic/analyze` | 단일 YAML과 탐색 계약을 받아 중단 사유, 사용 예산, 발견 및 근거를 반환한다. `rules`는 내장 의무를, `intent`는 별도 설계 조건을 검사한다. |
| `POST /semantic/intent-file` | 후보 규칙에 대해 별도 의도 YAML의 필드와 검증 조건을 검증한다. |
| `POST /semantic/result` | 원문·규칙 지문과 수별 설명을 분석 결과와 묶는다. |
| `POST /semantic/causes` | 같은 모델·계약·실행 지문에서 선택한 전체 증인을 재생하고, 지정한 보호 시나리오(`goldens`) 아래에서 원인 후보와 개입 결과를 조사한다. 응답의 `scope`는 최소성 주장이 적용되는 개입 범위다. |
| `POST /semantic/replay` | 같은 입력과 규칙 지문으로 제출된 증인 또는 영수증을 재검증한다. |
| `POST /simulate` | 저장한 판본에서 지정한 참여자·행동을 실행해 허용·거부, 조건, 효과 및 전후 값을 확인한다. |
| `POST /runs/hunt` | 동일 모델의 보상·불변식 탐색을 예약한다. `GET /runs/{id}`에서 상태·한도·결과를 읽는다. |
| `GET /runs/{id}/pairs/{index}` | 해당 모델에서 정상·대안 행동열, 축소 경로와 보상 원인을 재생한다. |
| `GET /revisions/{id}/graph` | 읽기·쓰기·실행 관계를 저장 판본의 규칙 위치에 연결한다. |
| `GET /runs/{id}/report` | 저장한 실행의 JSON 또는 Markdown 보고서를 반환한다. |

[결과 패킷](parallel/CONTRACT.md) · [로컬 API와 오류 처리](api-v1.md)
