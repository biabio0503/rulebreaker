# 패널 배치와 고해상도 설계

모든 화면은 같은 [오프라인 프로토타입](prototype/index.html)에서 열린다. 아래 상태 이름을 누르면 마우스·키보드로 조작할 수 있고, 해상도를 누르면 실제 브라우저에서 캡처한 정지 화면이 열린다. 앱 상단 **화면 목록**으로도 상태를 고를 수 있다.

## 공간 배분

| 영역 | 1440 × 900 기준 | 내용이 넘칠 때 |
|---|---|---|
| 툴바 / 상태바 | 위 56px, 아래 27px. 실행은 우상단에 고정 | 좁은 폭에서 모드 부제·프로젝트 축약. 설정/실행은 접근 가능 |
| 활동 표시줄 / Explorer | 48px / 최초 208px. 1920에서 244px | 트리 세로 스크롤, 그룹 접기. 경계에서 가로 드래그 또는 화살표 |
| 중앙 편집기 | 나머지 폭. 1440에서 약 838px | 편집 도구 탭 고정, 긴 원문은 코드 영역 내부에서 스크롤. 집중 모드 제공 |
| Analysis Inspector | 처음에는 폭의 24%, 306~410px. 1180 이하 별도 축소 | 상단 고정, 세부 결과만 세로 스크롤. 접은 뒤 활동 표시줄로 복귀 |
| Debug Panel | 중앙 아래, 처음 36vh(292~410px). 사이드 패널의 높이 유지 | 경계 드래그/키보드, 집중 모드 최대 약 62vh. 긴 반례는 타임라인 안 가로 스크롤 |
| 좁은 화면 | 930px 이하 좌우 패널을 서랍으로 변경. 620px 이하 툴바 높이 50px | 중앙 한 칸 유지. 보조 패널은 한 번에 하나. Escape로 닫고 호출 도구에 복귀 |

원문 선택과 결과의 관계가 중요한 화면은 좌우 패널을 펼친다. 초안과 계약 작성은 하단 재생을 접는다. 검색·설정은 작은 대화상자이고 전체 맥락을 교체하지 않는다. 상태표는 기본으로 변경된 값만 보이며 전체 변수를 켜면 변하지 않은 값도 볼 수 있다.

## 화면 색인

| 와이어프레임 / 조작 가능한 화면 | 1440 × 900 | 1920 × 1080 | 검토 지점 |
|---|---|---|---|
| [시작](prototype/index.html#welcome) | [화면](evidence/workspace/welcome-1440.png) | [화면](evidence/workspace/welcome-1920.png) | 첫 예제와 반례 미리보기 |
| [규칙 작성](prototype/index.html#author) | [화면](evidence/workspace/author-1440.png) | [화면](evidence/workspace/author-1920.png) | 행동·조건·여러 효과의 원자적 적용 |
| [YAML 편집](prototype/index.html#yaml) | [화면](evidence/workspace/yaml-1440.png) | [화면](evidence/workspace/yaml-1920.png) | 현재 원문과 적용·가져오기 |
| [설계 계약](prototype/index.html#contracts) | [화면](evidence/workspace/contracts-1440.png) | [화면](evidence/workspace/contracts-1920.png) | 사람의 설명과 실제 전후 조건 |
| [분석 대기](prototype/index.html#running) | [화면](evidence/workspace/running-1440.png) | [화면](evidence/workspace/running-1920.png) | 진행률 없는 요청과 응답 대기 취소 |
| [확정 결함](prototype/index.html#confirmed) | [화면](evidence/workspace/confirmed-1440.png) | [화면](evidence/workspace/confirmed-1920.png) | 원문 64행·위반 판정·잔액 차이 |
| [잠재 위험](prototype/index.html#risk) | [화면](evidence/workspace/risk-1440.png) | [화면](evidence/workspace/risk-1920.png) | 추정 가정·검토 필요·유사 행동의 거절 |
| [반례 재생](prototype/index.html#replay) | [화면](evidence/workspace/replay-1440.png) | [화면](evidence/workspace/replay-1920.png) | 1수에서 시작해 3수까지 이동 |
| [규칙 그래프](prototype/index.html#graph) | [화면](evidence/workspace/graph-1440.png) | [화면](evidence/workspace/graph-1920.png) | 정적 읽기·실행·쓰기와 원문 위치 |
| [수정 직후](prototype/index.html#edit) | [화면](evidence/workspace/edit-1440.png) | [화면](evidence/workspace/edit-1920.png) | 이전 원문·편집본·이전 실행 열람 |
| [재검증](prototype/index.html#compare) | [화면](evidence/workspace/compare-1440.png) | [화면](evidence/workspace/compare-1920.png) | 환불 위반 미재현과 미적용 계약 |
| [정상 모델](prototype/index.html#normal) | [화면](evidence/workspace/normal-1440.png) | [화면](evidence/workspace/normal-1920.png) | VIP 정상 행동·도달 범위·커버리지 |
| [탐색 미완료](prototype/index.html#partial) | [화면](evidence/workspace/partial-1440.png) | [화면](evidence/workspace/partial-1920.png) | 상태 한도 2와 재설정 |
| [구문 오류](prototype/index.html#invalid) | [화면](evidence/workspace/invalid-1440.png) | [화면](evidence/workspace/invalid-1920.png) | 입력 유지와 진단 상태 예시 |
| [빈 프로젝트](prototype/index.html#empty) | [화면](evidence/workspace/empty-1440.png) | [화면](evidence/workspace/empty-1920.png) | 입력 없음과 시작 경로 |
| [연결 실패](prototype/index.html#offline) | [화면](evidence/workspace/offline-1440.png) | [화면](evidence/workspace/offline-1920.png) | 오류·재시도 상태 예시 |
| [커넥트 포](prototype/index.html#game) | [화면](evidence/workspace/game-1440.png) | [화면](evidence/workspace/game-1920.png) | 모델 자체 의무와 차례의 반례 |

## 기존 화면과 같은 과제 비교

| 작업 | 기존 실화면 | 새 설계 | 바뀐 경험 |
|---|---|---|---|
| 첫 실행 찾기 | [Dashboard](evidence/current/dashboard.png) · [Studio](evidence/current/studio.png) | [대표 예제와 상시 실행](evidence/workspace/author-1440.png) | 접힌 장문의 분석 폼을 찾는 단계 제거 |
| 최초 위반 조사 | [결과 첫 화면](evidence/current/finding.png) · [재생 위치](evidence/current/replay.png) | [발견·위반 수·원문](evidence/workspace/confirmed-1440.png) | 선택된 수와 같은 화면에서 증인·값·행 확인 |
| 고친 후 결과 해석 | [기존 재검사](evidence/current/rechecked.png) | [계약별 재검증](evidence/workspace/compare-1440.png) | 전체 탐색, 환불 계약의 실제 검사, 미적용 계약을 각각 확인 |
| API 복구 | [기존 연결 메시지](evidence/current/connection.png) | [연결 실패 설계](evidence/workspace/offline-1440.png) | 원문을 유지하며 연결을 다시 확인할 위치 제공 |


[같은 작업의 기존·새 화면 나란히 보기](evidence/comparison.html)
