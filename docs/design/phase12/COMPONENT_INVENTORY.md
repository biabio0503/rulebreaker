# 구현 컴포넌트

경로는 `frontend/src/` 기준이다. 하나의 편집 세션 안에서 패널을 접거나 탭을 바꿀 수 있다.

| 파일 또는 컴포넌트 | 책임과 사용자 조작 |
|---|---|
| `App.tsx`, `workspace.ts` | 기본 Welcome·기존 URL·프로젝트의 실제 판본 로딩, 저장 후 세션 유지, 미저장 편집 이탈 확인 |
| `workbench/onboarding/Welcome.tsx`, `samples.ts` | 서버 목록, 공개 행사 입력과 독립 의도 검증, 새 프로젝트, 로컬 파일 가져오기, 사용 가이드 |
| `workbench/Shell.tsx`, `PanelSeparator.tsx`, `context.tsx` | 툴바·활동 표시줄·탐색기·문서·검사기·디버거·상태바, 키보드/포인터 리사이즈, 집중 모드, 좁은 화면의 패널과 포커스 복귀 |
| `workbench/shell.css`, `components/UI.tsx` | Phase 11 색·간격·모서리·상태 토큰, 자체 아이콘과 기존 공통 오류·배지·표·입력 표현 |
| `screens/Studio.tsx`, `workbench/authoring/RuleExplorer.tsx` | 현재 검증과 마지막 정상 모델 분리, 상태/초기값·행동/효과·계약 트리, 구조 검색, 저장 충돌 비교·복구 |
| `screens/RuleForm.tsx`, `formYaml.ts`, `screens/YamlEditor.tsx` | 구조 편집, 원문 보존 병합, 실행 취소·다시 실행, YAML 강조·줄 번호·원문 검색 및 선택 위치 |
| `screens/SemanticPanel.tsx`, `PropertyEditor.tsx`, `SemanticInputs.tsx` | 독립 의도 편집/검증/내보내기, 설정, 실행 상태, 최근 두 실행, 이전 원문 대화상자 |
| `components/explanation/AnalysisResults.tsx`, `CauseDetails.tsx`, `ContractCoverage.tsx` | 발견·위험·증인, 실제 원인 검산 및 계약 적용, JSON/Markdown 내보내기 |
| `workbench/debugger/CounterexampleDebugger.tsx`, `StateInspector.tsx` | 증인 타임라인과 재생, 관측 수, 주체별 전후값·변화·근거, 변경 필터와 행 추가 표시 |
| `workbench/analysis/ExecutionComparison.tsx`, `compare.ts` | 원문 변경 구간, 계약·탐색 조건 비교, 재관측·미관측·새 관측과 횟수 |
| `workbench/SavedGraph.tsx`, `components/explanation/Neighborhood.tsx` | 선택 노드의 실제 인접 간선, 방향·종류 필터, 키보드 노드 선택과 저장 원문 이동 |
| `screens/ContractReviewPanel.tsx`, `ResourceAnalysis.tsx`, `LivenessAnalysis.tsx`, `BoardPanel.tsx` | 계약 제안 검토/채택·취소, 선택 추론과 게임 분석의 독립 요청/결과 |
| 기존 `Simulator`, `Hunter`, `Replay`, `ReviewScreens`, `ReportScreen`, `Dashboard` | 저장된 실행 이력·분석·보고서·판본·복제 도구의 기존 진입점 |
