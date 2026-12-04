# 규칙 문장에서 검토용 초안 만들기

Rule Studio의 내장 문형은 전체 문장을 읽어 실제 DSL을 만들고 컴파일한다. 한국어와 영어 모두 지원한다. 원문에 해석하지 못한 조건이 더 있으면 폼 또는 YAML 편집 안내와 함께 원문을 반환한다. 점수는 0~9,999, 횟수 제한은 1~128의 정수로 쓸 수 있다.

| 의미 | 한국어 입력 예 | 영어 입력 예 |
| --- | --- | --- |
| 매번 출석 | 출석할 때마다 7점 | Award 7 points per attendance. |
| 출석과 첫 보너스 | 출석할 때마다 10점, 첫 출석에 보너스 20점 | Award 10 points per attendance, plus 20 points for the first attendance. |
| 최초 퀘스트 완료 | 퀘스트를 처음 완료하면 21점 | Award 21 points for the first quest completion. |
| 매회 봉사 | 봉사 1회마다 8점 | Award 8 points per volunteer session. |
| 제한 횟수 봉사 | 처음 2회 봉사에 회당 6점 | Award 6 points for each of the first 2 volunteer sessions. |

첫 출석 범위는 두 가지 규칙을 만든다. 가입 기간 기준을 명시하려면 “가입 기간마다 첫 출석에 보너스 20점” 또는 “for the first attendance in each membership”라고 쓴다. 평생 기준은 “평생 첫 출석에 보너스 20점” 또는 “for the first attendance in a lifetime”을 사용한다. 출석 보너스 모델에서는 가입 후 출석이 가능하다. 퀘스트 모델은 이미 완료한 퀘스트의 두 번째 완료를 거부한다. 제한 횟수 봉사 모델에서는 한도 뒤에도 봉사 활동과 기여가 허용되고 지급액만 0이 된다.

두 해석에 같은 행동열을 입력하면 엔진이 각 단계의 허용 여부, 상태, 보상과 기여를 비교한다. 최초 차이는 1부터 시작하는 행동 번호다. 비교 가능한 양쪽 추적에는 실제 규칙 평가와 전후 상태가 들어 있다. 초안 선택과 리비전 저장은 사용자가 따로 실행한다.

## 선택적 로컬 Ollama

기본 문형은 네트워크나 모델 설치 없이 작동한다. Ollama를 쓰려면 사용자가 설치한 로컬 모델 이름을 RULEBREAK_OLLAMA_MODEL로 지정하고 API를 실행한다. OLLAMA_BASE_URL의 기본값은 `http://127.0.0.1:11434`다. 서버가 실행 중인 컴퓨터의 루프백 HTTP 주소만 허용한다. 화면에서 로컬 모델 사용에 동의한 요청만 연결을 시도한다.

연결 시 모델 이름으로 `/api/show`의 모델 메타데이터를 확인한다. 원격 호스트나 모델 이름이 응답에 있으면 초안 생성을 중단한다. 모델에 전달하는 입력은 미리 정한 활동 분류와 문장에서 인식한 지급 점수, 공개 DSL 스키마다. 사용자 원문과 나머지 단어는 RuleBreak 안에 보관한다. 시스템 프록시와 HTTP 리디렉션을 사용하지 않는다. 응답 상한은 256 KiB, 전체 시간 한도는 30초, 동시 모델 요청은 한 개다. 올바른 JSON을 받고 DSL 컴파일까지 성공해야 검토 목록에 후보가 생긴다. 연결·시간·형식 오류가 나면 원문을 사용해 수동으로 계속 작성할 수 있다. [Ollama API](https://docs.ollama.com/api/generate) · [로컬 전용 서버 설정](https://docs.ollama.com/faq)
