# 기존 UI 실사용 감사

2026-12-05에 제출 준비 브랜치 `feature/submission-polish`의 `60e7386`을 열었다. 제품 엔진은 `4dd5ba2`, 행사 평가 보고서는 `74fdb46`이다. 이 판본의 빌드와 FastAPI 앱을 같은 로컬 출처에서 실행하고 별도 SQLite DB에서 프로젝트를 만들었다. Playwright 1.64.1, Chromium revision 1248, 1440 × 900에서 일반 사용자가 누르는 버튼·입력·다운로드를 조작했다. 다음 링크는 실제 제품의 뷰포트 캡처다.

## 어떤 일을 어디서 할 수 있는가

화면 선택은 해시 라우팅이다. 프로젝트가 열리면 `#/{project}/{view}`를 사용한다. 빈 DB의 첫 진입은 `/`이다. 제품 기능과 지원 조건의 공식 기준은 [제품 범위](../../submission-preparation/PRODUCT_SCOPE.md)에서 확인한다.

| 화면 / view | 직접 실행한 동작과 관찰 | 보존할 요소 |
|---|---|---|
| Dashboard / dashboard | 새 프로젝트 만들기, 저장 프로젝트·예제 목록 보기, 동아리와 커넥트 포 예제 열기. 내장 4종 가운데 행사 환불과 VIP 예외는 없다. | 예제 선택 한 번으로 새 프로젝트 진입. [첫 화면](evidence/current/dashboard.png) |
| Rule Studio / studio | 동아리 ID를 폼에서 변경·반영하고 YAML에서 확인, 잘못된 YAML의 진단 선택 후 키보드 포커스 복귀, 정상 소스로 복구·판본 저장. B의 JSON 형식 모델도 YAML 입력으로 수용. | 폼/YAML 공통 검증, 잘못된 소스 저장 차단, 행 번호·문법 강조, 구조 검색. [편집기](evidence/current/studio.png) · [폼](evidence/current/form.png) · [오류](evidence/current/invalid.png) |
| Simulator / simulator | 동아리 regular 시나리오를 불러와 전체 실행. 컨텍스트 검사기 누적 보상 50점. | 행동 단위 실행 기록과 선택 상태. [시뮬레이터](evidence/current/simulator.png) |
| Exploit Hunter / hunter | 같은 동아리 판본에서 탐색 시작. 완료된 동일 기여 경로의 보상 차이 +40을 선택. | 저장된 보상 탐색 작업과 상태. [탐색](evidence/current/hunter.png) |
| Exploit Replay / replay | 실행 전에는 탐색 목록으로 안내. Hunter의 ‘1번 경로 재현’에서 정상/대안 결과를 열고 단일 삭제 최소 재현을 확인. | 비교 경로와 근거의 소속 판본. [보상 비교 재생](evidence/current/hunt-replay.png) |
| Rule Graph / graph | 저장한 규칙의 읽기·쓰기·실행 관계와 노드 선택기 확인. Studio 발견 그래프는 해당 증인에 한정된다. | 관계 종류·원문 위치·선택된 수순. [판본 그래프](evidence/current/graph.png) · [발견 그래프](evidence/current/finding-graph.png) |
| Report / report | 보상 탐색 전후로 화면을 열어 빈 상태와 다운로드 링크 확인. Studio A/B 실행을 마친 새 게임 프로젝트에서 Report를 열어도 ‘저장된 실행이 없습니다’로 표시. | 저장 작업의 보고서와 Studio 내보내기의 대상 구분. [빈 상태](evidence/current/report-after-analysis.png) · [보상 보고서](evidence/current/report.png) |
| Version History / history | 변경한 동아리 모델의 새 판본을 저장한 뒤 이력과 비교용 판본 선택기를 열었다. 복원 경로는 이번 조작에 포함하지 않았다. | 부모 판본과 새 판본의 소스 비교. [이력](evidence/current/history.png) |

## 환불 규칙에서 본 증거

1. 새 프로젝트에서 공개 행사 입력 `p25092fcbf8`의 모델을 YAML에 넣었다. ‘규칙 검증 V2’를 펼쳐 설계 의도를 선택하고, 함께 제공된 계약 세 개를 `properties`에 넣어 ‘의도 검증 및 반영’을 눌렀다. 예산은 깊이 24, 상태 12,000, 전이 100,000, 시간 3초였다. [예제와 출처](../../submission-preparation/PRODUCT_DIRECTION.md) · [계약 입력](evidence/current/intent.png)
2. 실행 결과는 `CONFIRMED` 한 건이다. `refund_amount`의 증인을 다시 실행하고 세 번째 단계인 `cancel`을 선택했다. `apply → pay → cancel`에서 잔액이 1에서 4로 바뀐다. 계약이 요구한 잔액은 2다. 전후 상태표에는 바뀐 `returned`, `terminal`과 그대로인 변수도 보인다. [발견](evidence/current/finding.png) · [상태표](evidence/current/replay.png)
3. 커버리지에서 환불 계약을 펼치고 원인 검산을 실행했다. 위반 관측은 3수, 직접 행동은 cancel이다. 이 실행에는 검증된 최소 집합과 보호 시나리오가 없었다. 후보 소스 위치, 검산 범위, 이 제한을 함께 보존해야 한다. JSON과 Markdown 다운로드가 발생했고 JSON의 원문과 판정이 화면 입력과 일치했다. [원인 후보](evidence/current/cause.png) · [계약 적용](evidence/current/coverage.png)
4. `cash + 3`을 직접 `cash + 1`로 고치면 기존 결과가 사라진다. 동일 조건으로 다시 검사하자 7상태·35행동 검사, 발견 0건, 전체 탐색 완료였다. `refund_amount`, `paid_bib`는 각각 실제 검사 2회, 위반 0회다. `large_bib_deposit`의 전제가 성립한 적이 없어 최종 상태는 `INCONCLUSIVE`다. 깊이만 0으로 바꾸면 `BOUNDED_NO_FINDING`이고 도달성 도구에서도 불완전 탐색을 표시했다. [편집 직후](evidence/current/edited.png) · [재검사](evidence/current/rechecked.png) · [깊이 제한](evidence/current/partial.png) · [도달성](evidence/current/liveness.png)

## 검토 우선순위

| 등급 | 재현 및 영향 | Phase 12 수용 기준 |
|---|---|---|
| P0 | 점검한 핵심 경로의 차단 0건. 환불의 분석·재생·수정·재검사와 커넥트 포의 올바른 가드로 재검사를 완료했다. | 두 모델에서 동일 과정을 새 UI로 재실행. |
| P1-1 | Dashboard에서 동아리 예제를 연다. 주 탐색의 실행 영역은 Simulator·Hunter·Replay·Graph다. Studio의 실제 A/B 진입은 y=803px 지점의 접힌 ‘규칙 검증 V2’다. 우측 첫 화면 설명도 보상 탐색으로 안내한다. 처음 온 사람은 ‘검증’이 DSL 검사인지 A/B 분석인지 결정해야 한다. [첫 화면](evidence/current/dashboard.png) · [Studio](evidence/current/studio.png) | 모델과 모드를 확인한 자리에서 주 실행을 찾고 DSL 오류와 분석 결과를 구별. |
| P1-2 | 커넥트 포에서 A 실행·재생 후 Report 클릭 → 저장 실행 0. Studio로 돌아와 검증 V2를 다시 열어도 방금 결과가 없다. 환불에서는 소스 한 줄 변경만으로 이전 결과가 사라진다. 수정 전 비교 근거를 미리 내보내야 한다. [보고서](evidence/current/report-after-analysis.png) · [편집 직후](evidence/current/edited.png) | 직전 실행에 모델/계약/예산을 고정해 한 세션 안에서 다시 열고 비교. 내보내기 대상의 판본 표시. |
| P1-3 | 환불을 고친 뒤 전체 탐색을 다시 실행한다. ‘분석 불가 또는 미완료’와 ‘도달 가능한 상태 전체를 검사함’이 인접한다. 적용된 환불 조건의 결과와 공허한 세 번째 계약의 역할은 아래에서 해석해야 한다. 탐색 예산 부족으로 오해하면 한도를 올려 재실행한다. [재검사](evidence/current/rechecked.png) · [실제 제한](evidence/current/partial.png) | 발견·탐색 완결성·계약 적용 여부를 독립 라벨로 표시. 미적용 사유가 있는 계약으로 바로 이동. |
| P2-1 | 환불 결과의 시작으로 이동하면 요약 다음에 커버리지 전반과 내보내기 버튼 세 개가 이어진다. 첫 결함의 설명이 화면 하단에 밀리고 상태표는 더 내려가야 한다. [결과 첫 뷰포트](evidence/current/finding.png) · [재생 위치](evidence/current/replay.png) | 결과 선택 시 판정 단계·관련 코드·전후 값이 같은 선택을 공유. 커버리지는 필요할 때 확장. |
| P2-2 | 일시적으로 브라우저의 API 요청을 연결 거부하면 실패 복구 메시지와 툴바의 ‘연결 확인 중’이 함께 남는다. 연결을 복구하고 다시 열면 ‘API 연결됨’. [오프라인](evidence/current/connection.png) | 확인 중·실패·복구 완료를 구별하고 재시도 경로 유지. |
| P3-1 | 시작 화면의 규칙 분야별 카드 머리 장식과 상시 Inspector가 넓은 영역을 차지한다. 오른쪽 안내를 따라가면 일반 규칙/설계 계약 분석의 작업명이 드러나지 않는다. [Dashboard](evidence/current/dashboard.png) | 대표 예제의 검증할 조건과 진입 동작을 먼저 노출하고 보조 예제는 라이브러리에서 찾을 수 있게 구성. |

## 예외·고급 기능과 검증 경계

- 선택 대칭성의 실제 `POTENTIAL_RISK`를 재생했다. 별도 제안 모델에서 계약 검토, 제안 1건, 채택 이유 입력, B 계약 채택, 명시적 재실행을 확인했다. [위험](evidence/current/risk.png) · [채택 전 제안](evidence/current/suggestion.png)
- 커넥트 포의 누락된 차례 가드를 수동으로 복구한 A 실행은 `PROVEN`이었다. 환불처럼 공허한 조건을 포함한 실행, 깊이 제한으로 중단한 실행과 서로 다른 결과다. [전체 범위에서 조건 충족](evidence/current/complete.png)
- 대기 상태는 실제 semantic 요청을 브라우저에서 잠시 보류하고 해제하여 확인했다. 제품은 ‘검사 중…’과 ‘검사 응답 대기 취소’를 제공한다. 서버 백분율·중단 성공을 표시하는 근거는 없다. 연결 오류는 브라우저가 API 요청을 거부하도록 한 복구 시험이다. [실행 대기](evidence/current/waiting.png) · [연결 실패](evidence/current/connection.png)
- 선택 자원 분석, 원인 개입 보호 수순의 모든 조합, 복원 충돌, 예산별 서버 취소의 전체 조합은 Phase 10 제품 회귀 기록으로 대조했다. Phase 10 당시 Python 967, 프런트 단위 46, 브라우저 152개가 통과했다. 이번 감사에서는 화면 실사용과 반복 설계에 필요한 경로를 새로 실행했다. 전 버튼 전수검사와 참가자를 모집한 사용성 연구는 별도의 검증 범위다. [회귀 원장](../../submission-preparation/REGRESSION_REPORT.md) · [기존 화면 인계](../../submission-preparation/UIUX_HANDOFF.md)
- 사진은 페이지 전체를 이어 붙이지 않은 뷰포트다. 일부 사진은 해당 요소로 스크롤한 상태를 기록했다. JSON 원장에는 검증한 작업과 API 경로·응답 코드 및 브라우저 예외 목록을 담았다. [8개 화면](evidence/current/routes.json) · [환불](evidence/current/refund.json) · [게임](evidence/current/game.json) · [위험](evidence/current/risk.json) · [계약 제안](evidence/current/review.json) · [대기](evidence/current/waiting.json) · [연결 실패](evidence/current/connection.json)
