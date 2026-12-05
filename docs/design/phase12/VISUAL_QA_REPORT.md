# 실제 제품 화면 검토

로컬 FastAPI와 Vite에 연결한 Chromium의 전체 뷰포트를 캡처했다. 데스크톱 세 크기에서 같은 예제와 편집 시나리오를 사용했다. 시작 화면의 파일 선택, 그래프의 SVG 인접 관계, 커버리지·근거 탭, 디버거 표 및 편집기 자체 스크롤까지 실제 조작을 통해 확인했다.

| 관찰 대상 | 1280×800 | 1440×900 | 1920×1080 |
|---|---|---|---|
| Welcome | [1280](screens/welcome-1280.png) | [1440](screens/welcome-1440.png) | [1920](screens/welcome-1920.png) |
| 규칙 작성 폼 | [1280](screens/authoring-1280.png) | [1440](screens/authoring-1440.png) | [1920](screens/authoring-1920.png) |
| 탐색기와 YAML 편집기 | [1280](screens/workspace-yaml-1280.png) | [1440](screens/workspace-yaml-1440.png) | [1920](screens/workspace-yaml-1920.png) |
| 설계 계약 | [1280](screens/contracts-1280.png) | [1440](screens/contracts-1440.png) | [1920](screens/contracts-1920.png) |
| 확정 결함과 위반 수의 상태표 | [1280](screens/confirmed-state-1280.png) | [1440](screens/confirmed-state-1440.png) | [1920](screens/confirmed-state-1920.png) |
| 납부 수의 타임라인과 원문 | [1280](screens/replay-1280.png) | [1440](screens/replay-1440.png) | [1920](screens/replay-1920.png) |
| 추론한 잠재 위험 | [1280](screens/risk-1280.png) | [1440](screens/risk-1440.png) | [1920](screens/risk-1920.png) |
| 저장 판본의 규칙 그래프 | [1280](screens/graph-1280.png) | [1440](screens/graph-1440.png) | [1920](screens/graph-1920.png) |
| 수정 후 재검증 | [1280](screens/recheck-1280.png) | [1440](screens/recheck-1440.png) | [1920](screens/recheck-1920.png) |
| VIP 정상 결과 | [1280](screens/normal-1280.png) | [1440](screens/normal-1440.png) | [1920](screens/normal-1920.png) |
| 상태 한도 종료 | [1280](screens/partial-1280.png) | [1440](screens/partial-1440.png) | [1920](screens/partial-1920.png) |
| 잘못된 YAML | [1280](screens/invalid-yaml-1280.png) | [1440](screens/invalid-yaml-1440.png) | [1920](screens/invalid-yaml-1920.png) |
| API 연결 실패 | [1280](screens/api-error-1280.png) | [1440](screens/api-error-1440.png) | [1920](screens/api-error-1920.png) |
| 커넥트 포 차례 위반 | [1280](screens/game-1280.png) | [1440](screens/game-1440.png) | [1920](screens/game-1920.png) |

## 이전 제품과 비교

| 같은 과제 | 기존 실화면 | 이번 실화면과 차이 |
|---|---|---|
| 예제 열기 | [이전 Dashboard](../phase11/evidence/current/dashboard.png) | 시작 직후 대표 계약의 식과 실행할 행동을 읽고 예제를 열 수 있다. [Welcome](screens/welcome-1440.png) |
| 위반 위치 조사 | [이전 결과](../phase11/evidence/current/finding.png) · [이전 재생](../phase11/evidence/current/replay.png) | Explorer, 현재 행동의 원문, 해당 수의 전후 값, 선택한 계약의 판정이 한 화면에 있다. [환불 3수](screens/confirmed-state-1440.png) |
| 같은 조건 재검증 | [이전 재검사](../phase11/evidence/current/rechecked.png) | 수정 전후 실행 번호·계약별 이전 위반·이번 검사 횟수·탐색 범위를 함께 읽는다. [직접 수정 결과](screens/recheck-1440.png) |

## 독립 검토에서 바뀐 점

- 첫 실행의 확정 화면에서 Explorer와 제목은 `cancel`을 가리켰으나 원문은 1행을 보였다. 실제 원문 위치로 뷰포트와 행 번호 표식을 이동하도록 수정했다. 환불 3수에서 `cancel` 58행, 납부 수에서 `pay` 41행을 검증했다. 키보드 이동 후 선택된 타임라인 버튼에 초점이 유지됐다. [세 번째 수](screens/confirmed-state-1440.png) · [두 번째 수](screens/replay-1440.png)
- 첫 버전의 검사기는 확정 결함 바로 아래에 적용된 적 없는 별도 조건을 사유로 표시했다. 전체 실행의 엔진 판정 사유라는 라벨을 붙여 선택한 계약의 위반 식과 구별했다. [수정 후 결과](screens/recheck-1440.png)
- 분석 전 빈 디버거가 편집 영역의 약 3분의 1을 썼다. 대기 상태의 패널을 접고 첫 반례에 자동으로 펼치게 했다. 독립 계약 식과 폼을 읽을 수 있는 면적이 늘었다. 이어서 YAML 입력 높이를 문서 패널의 실제 높이에 맞췄다. [YAML 편집](screens/workspace-yaml-1440.png) · [계약 편집](screens/contracts-1440.png)
- 분석 패널과 디버거의 긴 근거는 개별 스크롤 영역에 있다. 390px에서는 서랍을 열고 닫는 방식으로 결과와 에디터를 번갈아 사용했다. 이 환경의 키보드 조작 결과는 브라우저 시험에 기록했다.

입력 오류 일부와 공개 독립 계약의 근거 문장은 영어다. 긴 설명을 읽을 때는 모델의 해당 입력 또는 Inspector를 사용해야 한다. 커버리지와 계약 제안의 전문 용어는 1회 사용자의 독립적인 과제 수행 실험이 남는다.
