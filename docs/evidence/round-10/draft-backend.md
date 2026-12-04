# T-10 초안 및 해석 비교 백엔드

- 기준 시스템은 CPython 3.11.18, httpx 0.29.0, 기존 T-02 컴파일러와 T-03 엔진이다. 구현은 backend/rulebreak/drafts/ 및 backend/rulebreak/api/drafts.py에 있다. [입력 문법과 옵션](../../drafting.md)
- 개발 전 5개 문형과 모호성/수동 경로의 검사가 라우트 부재로 실패했다. [초기 결과](before.log)
- 독립적으로 고정한 한국어·영어 다섯 입력의 엔진 결과는 14, 44, 21, 16, 12였다. 출석 보너스 두 후보의 정상 경로는 30/30이었고, 가입·출석·탈퇴·가입·출석에서는 5번째 행동에서 60/40으로 갈렸다. 반환한 원문 구간과 후보 해시를 확인했다. 단순 초안·비교·공급자 실패 뒤 프로젝트 수는 0이었다.
- 초기 검사에서는 동일 후보를 두 번 전달해 보상을 확인했다. FR-012는 해석이 하나일 때 비교 불가를 요구한다. 별도 재현 검사에서 동일 AST가 비교 가능으로 응답하는 문제를 발견했다. 컴파일 해시가 같은 비교를 거부하도록 고치고, 기존 5개 보상 검사는 엔진을 독립 호출하도록 변경했다. 기존 지급액 기준을 그대로 유지했다. [문제 재현](single-interpretation-before.log)
- 로컬 모델 API의 구조화된 응답을 검사했다. 유효한 JSON/DSL, 잘못된 JSON·DSL, 초과 크기, 타임아웃, 연결 거절, 리디렉션 거절, 미동의, 원격 URL과 클라우드 별칭 거절, 입력 최소화, 원문 보존을 검증했다. Ollama 서버가 원격 모델로 포워딩할 수 있어 모델 메타데이터를 먼저 확인한다. 원문 대신 제한된 분류·숫자만 전달한다. [Ollama ShowResponse](https://github.com/ollama/ollama/blob/main/api/types.go) · [Ollama 서버 동작](https://github.com/ollama/ollama/blob/main/server/routes.go)
- `.venv/bin/python tests/smoke_local_model.py`의 첫 실행은 샌드박스에서 로컬 포트 열기 권한 오류였다. 루프백 승인 후 임시 프로토콜 서버에서 /api/show와 /api/generate가 차례로 HTTP 200이었고, 원문 표식 미전송과 결과의 컴파일 성공을 확인했다. 이 서버는 테스트용 합성 공급자다. 실제 가중치 추론은 측정하지 않았다.
- `.venv/bin/python -m pytest -q tests/test_draft.py tests/test_interpretations.py tests/test_local_model.py`의 회귀 결과는 [테스트 로그](backend.log)에 있다. Ruff check/format과 mypy가 통과했다. 브라우저 흐름은 프런트엔드 E2E 증거와 함께 확인한다.
