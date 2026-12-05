# 컴포넌트 계약

Phase 12의 책임 단위다. 기존 컴포넌트의 표현을 감싸거나 옮길 때도 데이터 소유자는 하나다. 표의 출력은 UI 이벤트이고 서버 요청은 공통 어댑터가 수행한다. 타입의 기준은 [API 매핑](API_UI_MAPPING.md)이다.

| 컴포넌트 / 소유자 | 입력 | 사용자 동작 → 출력 | 상태·책임 경계 |
|---|---|---|---|
| AppShell / 공통 | project, revision, view, panel layout | 시작·프로젝트·도구 열기 → routeSelected | 유효 세션 유지·이탈 보호. fetch 결과 해석은 어댑터 담당 |
| ResizablePanel / 공통 | 축, 현재·최소·최대 크기, 직전 레이아웃 | 드래그·화살표·집중·복귀 → layoutChanged | 콘텐츠 최소 폭, 930px 서랍 전환, 접힘·확장 |
| ActivityBar / 공통 | 현재 도구, 열린 패널, breakpoint | 버튼·Escape → panelToggled | 아이콘 접근 이름, 복귀 포커스 |
| TopToolbar / A | 이름, 현재 mode, validation, 요청 상태 | 저장·내보내기·실행·대기 취소·설정 → command | 실행 가능 조건 읽기. 프로젝트·원문·결과 내보내기 대상 분리 |
| StatusBar / 공통 | 연결, 검증, dirty, mode, extent | 상태 선택 → 해당 진단 열기 | 원문·서버·탐색 상태 각각 표기. 진행률 계산 금지 |
| Welcome / Examples / C | examples, projects, 공식 예제 메타데이터 | 예제 열기 → openExample(id), 새 모델 → newProject | 빈 목록·불러오는 중·실패·재시도. 실제 카탈로그와 설계 시연 출처 관리 |
| RuleExplorer / A | 검증 AST·span, 한 개의 선택, 참조 목록 | 검색·그룹·선택 → sourceSelected(side,path) | 초안 오류 시 마지막 정상 모델 라벨. 지문 불일치 위치 차단 |
| EditorTabs / A | 문서 원문·폼·의도·그래프·비교 도구 상태 | 전환 → editorSelected | 초안과 실행 선택 보존. 원문 이동 시 스크롤/캐럿 복구 |
| VariableEditor / A | 변수 ID, 타입·범위·초기값·지역/공유 범위 | 생성·편집·복제 → AST 수정 제안 | 기존 상태·초기 배치·고급 필드 보존. 참조 충돌은 진단 |
| ActionEditor / A | 행동 ID, actors/params, guard, effects, cap/exception | 복제·조건·효과 변경 → AST 수정 제안 | 기존 ActionRules 활용. 편집이 불가능한 하위식은 원문으로 열기 |
| ConditionBuilder / EffectEditor / A | 식 파서 트리, 허용 연산, 대상 변수 | 식 구성·직접 입력 → expressionDraftChanged | 동시 효과는 직전 상태 기준. 임의 DSL 평가 금지 |
| YamlEditor / ValidationMessage / A | 원문, 서버 진단·줄/열, 이전 유효 원문 | 입력·파일 가져오기·진단 이동 → draftChanged / sourceFocused | 최신 입력 검증, 오류·검증 대기·읽기 전용 이전 판본 |
| ContractEditor / A | 독립 계약 원문·properties, 적용 행동/전제·예외·형식 | 템플릿 선택·직접 편집·검증 → intentChanged | 모델 obligations와 별개. 템플릿은 실제 지원 kind만 생성 |
| AnalysisSettings / A | rules/intent, 별도 의도, bounds, 추론 옵션 | 확인 → configurationChanged | 범위·양수·필수 입력 오류. goldens 변경은 관련 개입만 무효화 |
| AnalysisProgress / B | 대기/오류/packet 또는 서버 Job | 대기 해제·재시도, 저장 작업만 cancelRequested | A/B 대기 취소와 Hunter 작업 취소 구분 |
| InspectorPanel / AnalysisSummary / B | 동결 packet, stale, mode/bounds | 범위 조회 → detailSelected | 결과·완결성·검사 기회 축을 독립 표현. 없는 시간·개수 생략 |
| FindingList / FindingDetail / B | findings + finding_details, 선택 evidence SHA | 선택 → findingSelected | 결과 분류·조건·근거 유형·재생 가능 여부. 빈 목록의 종료 사유 |
| EvidencePanel / RuleReference / B | 기대·관측, source side/path/span, 증거 지문 | 원문·계약 이동 → sourceSelected | 당시 원문만 대상. 줄이 없으면 path 표시 |
| CauseCandidateList / B | causes candidates, interventions, minimal_sets, scope/goldens | 후보 선택·보호 개입 확인 → candidateSelected | 조건부 최소성·보호 사례·검산 불가 표시 |
| CoveragePanel / B | coverage 정적/동적, review 제안·채택 응답 | 상세·이유 입력·채택 요청 → 새 B 계약을 편집기로 전달 | 제안은 결과 수에서 제외. 실패 시 기존 계약 유지, 채택 후 별도 실행 |
| RuleGraph / B | revision graph 또는 발견의 증거 그래프, 선택 path | 노드·간선 목록 → sourceSelected | 판본 정적 관계와 발견별 관계의 출처 명시. 잘린 그래프 라벨 |
| DebugPanel / B | 분석·시뮬레이션·저장 보상 run 중 활성 문맥 | 반례·문제·진단, 접기 → debugTabChanged | 다른 run의 재생 혼입 방지. 입력 진단과 발견 분리 |
| CounterexampleTimeline / ReplayControls / B | moves/trace/violation_step, 선택 수 | 처음·한 수·자동·정지·끝 → stepSelected | 0수, 마지막 수, 재생 불가·재검산 실패. 수동 선택 시 타이머 종료 |
| StateInspector / StateDiff / ViolationIndicator / B | 동일 수 before/after, actor/params, 관련 변수 | 변경값/전체 전환 → filterChanged | 누락값·불변값·변경값·근거값을 구별. 값 차이에서 원인을 추론하지 않음 |
| AnalysisComparison / B | 이전/현재 실행의 원문·계약·예산·속성·근거 | 판본 비교·이전 열람·재실행 → snapshotSelected / analyzeRequested | 조건 변경·공허·미완료·재관측을 구분. 자동 수정 기능 없음 |

## 공통 요소

| 구성 | 입력과 출력 | 상태 / 사용 기준 |
|---|---|---|
| Button, IconButton, Tooltip | label, icon, disabled, reason → activate | 기본·hover·focus·pressed·busy. 아이콘 버튼은 이름 필수. Tooltip 밖에도 동작명 제공 |
| Input, Select, Checkbox | label, 값·선택지·hint/error → change/commit | 오류가 있어도 원문 유지. 체크는 색과 기호 병기 |
| Dropdown / Dialog | title, choices, trigger → select/dismiss | 방향키 또는 Tab, Escape, 복귀 포커스. 프로젝트 이탈·삭제·복원에 결과 설명 |
| Badge / Notification | 의미 분류, 텍스트, icon / 상태 변경 메시지 | 동일 판정 단어 사용, 결과 갱신은 한 번만 알림 |
| DataTable | 컬럼·열 제목·행·선택 → 필터/행 열기 | 긴 이름 줄바꿈, 수치 고정폭, 누락값의 사유 제공 |
| EmptyState / LoadingState / ErrorState | 작업 문맥, 사유, 다음 동작 → 재시도·원문 이동 | 입력 없음, 검사 중, API 오류, 결과 미발견을 구분 |

### 패널 간 전달 예

`findingSelected(snapshot, evidenceHash)` → Inspector가 조건·관측을 연다 → Debug가 같은 증인의 위반 수를 선택한다 → Explorer/Editor가 확인 가능한 후보 또는 계약 경로를 선택한다. `stepSelected(0)`는 초기 상태를 보여 주며 가짜 최초 행동을 만들지 않는다. 편집 세션은 수 선택으로 변경되지 않는다. [상호작용 규칙](INTERACTION_SPEC.md)
