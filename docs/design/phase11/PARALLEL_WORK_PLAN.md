# Phase 12 병렬 작업 경계

아래 경로는 Phase 12에 제안하는 제품 파일 소유권이다. Phase 11이 추가한 프로토타입 파일은 제품 빌드 입력에서 분리한다. 기준 브랜치에서 공통 기반을 한 번 합친 뒤 동일 커밋에서 A/B/C 작업을 시작한다.

## 공통 기반 / 통합 담당

- **단독 쓰기** · `frontend/src/App.tsx`, `workspace.ts`, `style.css`, `workspace/{shell,state,ui}/`, `api/`, 전역 라우트·빌드·공통 E2E 설정.
- **제공물** · 실제 OpenAPI 기반 read/command adapter, 프로젝트 세션, immutable execution snapshot, 선택한 발견과 수, 레이아웃 persistence 범위, 판정/오류 용어, 공통 버튼·입력·표·빈 상태·대화상자·토큰.
- **계약** · `openProject(id)`, `publishDraft(project, source, generation)`, `analyzeRequested(snapshot)`, `executionReceived(requestId, packet)`, `findingSelected(snapshotId, evidenceHash)`, `stepSelected(snapshotId, step)`, `sourceSelected(side,path,span?,sourceHash)`. 명칭은 새 프론트 이벤트 제안이며 API 필드명은 기존 스키마를 유지한다.
- **선행 게이트** · 환불/게임·빈 상태·느린 응답을 사용한 개발 harness에서 각 슬롯이 독립 구동되고, 모델 입력 변경이 직전 결과를 격리한다. 공통 타입과 샘플은 한 커밋으로 통합하고 기준 SHA를 세 작업자에게 제공한다.

| 작업자 | 쓰기 소유권과 재사용 | 받는 입력 / 내보내는 동작 | 선행·검사와 완료 조건 |
|---|---|---|---|
| A · Workspace 및 작성 | `frontend/src/workspace/authoring/`, `screens/{Studio,RuleForm,YamlEditor,PropertyEditor,SemanticInputs,VerificationCriteria,ActionRules,AdvancedRules}.tsx`, `formYaml.ts`, 작성 전용 테스트. 공통 슬롯에 툴바/Explorer/Editor를 제공. Welcome의 배치·열기 명령은 A, 본문은 C | validatedSource/AST/spans, 독립 의도, 프로젝트 head → draft/intent/configurationChanged, saveRequested·analyzeRequested·sourceSelected | 공통 타입 이후 진행. 기존 폼의 주석·한글·고급식·구문 오류 유지, 컴파일 실패와 409 복구. 예제 선택부터 수동 수정·저장까지 동일 입력 판본 확인 |
| B · 분석 및 디버거 | `frontend/src/workspace/analysis/`, `components/explanation/`, `components/FindingReplay.tsx`, `screens/{SemanticPanel,ResourceAnalysis,LivenessAnalysis,ContractReviewPanel,ReviewGraph}.tsx`, 분석 전용 테스트 | snapshot+packet, findings·trace, graph·후보·coverage → findingSelected, stepSelected, sourceSelected, candidateReviewed/approved, compareRequested | 실제 packet으로 먼저 개발. A의 편집 화면 없이 원문 이동 이벤트를 검사. 증인/영수증 일치, 수정 시 이전 결과, 그래프·미완료·공허·확정/위험/제안 분리, 비교 인수 시험 통과 |
| C · 예제와 안내 | `frontend/src/workspace/onboarding/`, `screens/Dashboard.tsx`, 예제 선택·가이드 전용 테스트. 도움말과 용어는 제품 범위 문서를 참조 | projects/examples와 선택 프로젝트 → openExample/createProject/openGuide. 생성된 실제 projectId는 공통 세션으로 전달 | 공통 open 계약에 연결. 내장 게임·기존 보상 예제·빈 프로젝트·연결 실패·재시도. 행사 캡처와 실카탈로그 분리, 도움말에서 실제 의무·한도 확인 |

### 병합 경계

1. 모든 화면은 공통 토큰·공통 API 오류·기존 runtime schema validator를 사용한다. 개별 작업자에게 backend, benchmarks, generated schemas, lockfile, 공통 CSS나 App.tsx의 중복 쓰기를 배분하지 않는다.
2. 재생 쪽의 소스 이동은 A의 DOM을 직접 찾지 않고 공통 sourceSelected를 전달한다. C는 모델을 임의 복제하지 않고 실제 create/open 결과만 전달한다. B의 계약 채택은 이유를 검사한 서버 응답을 A의 독립 의도로 연결한다.
3. A/B/C는 자신의 디렉터리 아래에 기능 전용 스타일과 테스트를 둔다. 공통 컴포넌트 변경이 필요하면 사례·타입·테스트 요구를 통합 담당자가 공통 브랜치에 한 번 반영한다.
4. 통합 담당자가 공통 → A와 C 진입 → B 결과/재생 → 보조 도구 순서로 실제 프로젝트·판본·요청을 연결한다. 모드·계약·시간 예산이 다른 캡처는 별도 실행으로 표시한다.
5. 최종 수용은 [구현 계획](UI_IMPLEMENTATION_PLAN.md)의 기존 회귀와 [여섯 사용자 흐름](USER_FLOWS.md)으로 판정한다. 컴포넌트 단독 샘플에서 통과해도 실제 서버/영수증 통합에 실패하면 해당 작업은 열린 상태다.
