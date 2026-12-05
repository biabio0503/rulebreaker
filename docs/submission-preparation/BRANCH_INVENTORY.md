# 브랜치와 작업 트리

2026-12-05 분기 직후. 기존 33개 로컬 브랜치·29개 작업 트리에서 제출 브랜치와 작업 트리를 각 하나 추가했다. 원격은 실시간 조회한 6개 ref와 로컬 추적 ref를 대조했다. 기본 브랜치는 `main`이다. 게시 이후의 상태는 [저장소 감사](REPOSITORY_AUDIT.md)에서 구분한다.

아래 ‘조상’은 HEAD 전체가 행사 보고서 74fdb46의 조상인지 뜻한다. ‘로컬’은 시작 시 모든 원격 ref에서 도달할 수 없던 커밋 수다. ‘원격 +/−’는 같은 이름의 ref에 대한 로컬 전용/원격 전용 수다. 작업 트리는 디렉터리 이름으로 표시했다. 수정/미추적 파일 수는 무시 파일을 제외했다.

|브랜치|HEAD|유형·제품 반영/보존 근거|조상|로컬|원격 +/−|작업 트리 (수정/미추적)|
|---|---|---|---|---:|---|---|
|codex/detection|`777a42e`|독립 기능 개발 · 구 제출판의 탐지 분기와 인수 자료|별도|107|없음|`rulebreaker-detection` (0/0)|
|codex/dev|`a4ac8d7`|독립 기능 개발 · 기존 개발 이력, 공개 머리와 분기 거리 확인|별도|122|122/0|없음|
|codex/explanation|`445709a`|독립 기능 개발 · 구 제출판의 설명 분기와 인수 자료|별도|107|없음|`rulebreaker-explanation` (0/0)|
|experiment/integration-phase1-3-cost|`2aaaec2`|통합 완료 · perf(verify): reuse a single model snapshot during sibling classification and defer optional imports|예|0|없음|`rulebreaker-integration-cost` (0/0)|
|experiment/integration-resource-evidence|`c542a13`|통합 완료 · 3f8540d로 동등 변경 채택|별도|1|없음|`rulebreaker-independent-evidence` (0/0)|
|experiment/phase8-resource-ranking|`30a8cbe`|기각된 실험 · 독립 반대 설계에서 원인 오귀속|별도|1|없음|`rulebreaker-phase8-ranking` (0/0)|
|feature/ab-baseline-2026-12-05|`958d1fe`|역사적 기준선 · A/B 최초 공식 보고|예|0|0/0|`rulebreaker-ab-baseline` (0/0)|
|feature/c-state-observations|`450668d`|역사적 기준선 · 폐기된 C 모드 평가|예|0|없음|`rulebreaker-recall` (0/0)|
|feature/event-generalization-benchmark|`74fdb46`|평가 전용 · 행사 모형·예측·채점|예|3|없음|`rulebreaker-phase9` (0/0)|
|feature/inference-optimization-2026-12-05|`25dd81a`|통합 완료 · docs(eval): distinguish development gains from public holdout regression|예|0|없음|`rulebreaker-inference-optimization` (0/0)|
|feature/integration-phase1-3|`a5e803d`|통합 완료 · docs(integration): publish Phase 1–3 regression evidence and handoff|예|0|없음|`rulebreaker-integration-phase1-3` (0/0)|
|feature/integration-phase4-6|`7274d76`|평가 전용 · 885dd6f 제품 통합, 2b1a623 및 인수 문서 별도|별도|2|없음|`rulebreaker-integration-phase4-6` (0/0)|
|feature/phase1-cause-ui|`66bf2c8`|미완료 작업 · 동결된 분기점, 별도 HEAD 기능 없음|예|0|없음|`rb-phase1-ui` (6/3)|
|feature/phase1-counterfactual|`66bf2c8`|독립 기능 개발 · 동결된 분기점, 별도 HEAD 기능 없음|예|0|없음|`rb-phase1-cf` (0/0)|
|feature/phase2-action-symmetry|`841fc18`|통합 완료 · docs(phase2): record adoption, frozen regressions and integration limits|예|0|없음|`rulebreaker-action-symmetry` (0/0)|
|feature/phase2-structural-symmetry|`3b9230a`|실험 브랜치 · 대칭 군집 AST·의존성 대조, 채택된 비교와 분리|별도|3|없음|`rulebreaker-phase2` (0/0)|
|feature/phase3-contract-coverage|`8a73dee`|독립 기능 개발 · 별도 커버리지 구현 및 테스트, 전량 통합 근거 없음|별도|7|없음|`rulebreaker-contract-coverage` (0/0)|
|feature/phase3-design-contract-coverage|`6fd57f3`|통합 완료 · docs(coverage): preserve independent tables, 506 official runs and phase integration notes|예|0|없음|`rulebreaker-phase3` (0/0)|
|feature/phase3-dynamic|`28e133d`|미완료 작업 · test(coverage): distinguish graph probes from completed SCC checks|별도|3|없음|`rb-contract-dynamic` (2/4)|
|feature/phase3-presentation|`c5022d4`|미완료 작업 · fix(coverage): label prior-state reads across contract expressions|별도|2|없음|`rb-contract-presentation` (1/15)|
|feature/phase3-static|`b25f43e`|미완료 작업 · test(coverage): retain writers outside the displayed dependency graph|별도|4|없음|`rb-contract-static` (0/2)|
|feature/phase4-resource-invariants|`53521b0`|평가 전용 · 583a7be 제품 통합, 독립 원시 보고는 별도|별도|1|없음|`rulebreaker-phase4-resource-invariants` (0/0)|
|feature/phase5-contract-expansion|`684dfdf`|평가 전용 · 7abfbef 제품 통합, 독립 원시 보고는 별도|별도|1|없음|`rulebreaker-phase5-contract-expansion` (0/0)|
|feature/phase6-liveness|`5bbe8b7`|평가 전용 · c371296 제품 통합, 독립 원시 보고는 별도|별도|1|없음|`rulebreaker-phase6-liveness` (0/0)|
|feature/phase7-precision|`a2f7050`|통합 완료 · test(phase7): reproduce potential warning rates from frozen E0 packets|예|0|없음|`rulebreaker-phase7` (0/0)|
|feature/phase8-final|`fb922c7`|현재 제품 후보 · 제품 4dd5ba2 및 공식 보고|예|0|0/0|`rulebreaker-phase8` (0/0)|
|feature/public-recall-cycle-trial|`74ec989`|실험 브랜치 · 공개 자료의 회귀 순환 시안|별도|1|없음|`rulebreaker-cycle-trial` (0/0)|
|feature/public-recall-diagnosis|`ea180f0`|통합 완료 · docs(eval): reproduce three historical V1 witnesses and verify 668 predictions|예|0|없음|없음|
|feature/submission-polish|`74fdb46`|제출 준비 · 평가 기준에서 분기, 이후 정리 커밋 전용|예|3|없음|`rulebreaker-submission-polish` (0/0)|
|feature/v2-public-witnesses|`8402145`|통합 완료 · docs(eval): locate V2 misses and reject uncredited witness expansion|예|0|없음|없음|
|fix/integration-phase5-adopt|`4c6f0a0`|통합 완료 · c8b9a5a로 동등 변경 채택|별도|1|없음|`rulebreaker-integration-contract-fix` (0/0)|
|main|`59a3ee9`|역사적 기준선 · 원격 기본 브랜치|예|0|0/0|없음|
|submission/2026-12-05|`7a8c6d6`|역사적 기준선 · 이전 오프라인 IDE 제출본|예|0|0/0|`rulebreaker` (0/0)|
|submission/c-state-final|`f8d8d4e`|역사적 기준선 · 이전 C 모드 제출본|예|0|0/0|`rulebreaker-submission-final` (0/0)|

모든 기존 ref를 보존한다. 미커밋 작업은 해당 작성자의 작업 트리에 두었다. 이 브랜치들에 아직 있는 파일명이 아래에 있다. 원격과 이름이 같은 ref 중 원격 전용 커밋은 0개였다. codex/dev의 122개를 일괄 게시하지 않았다. 기존 임시 작업 트리의 제거 판단은 작성자 확인 후 가능하다.

### rb-contract-dynamic

- ` M backend/rulebreak/graph/dependencies.py`
- ` M backend/rulebreak/verify/semantic_types.py`
- `?? .venv`
- `?? backend/rulebreak/graph/contract_coverage.py`
- `?? backend/rulebreak/verify/contract_coverage.py`
- `?? backend/rulebreak/verify/coverage_types.py`


### rb-contract-presentation

- ` M backend/rulebreak/verify/semantic_types.py`
- `?? .phase3-verification/defect.json`
- `?? .phase3-verification/dense.json`
- `?? .phase3-verification/playwright/.last-run.json`
- `?? .phase3-verification/playwright/intent-document-독립-설계-의도의--8b594-버전-저장-후-같은-반례와-보고서를-다시-확인한다-1280/evidence.json`
- `?? .phase3-verification/playwright/intent-document-독립-설계-의도의--8b594-버전-저장-후-같은-반례와-보고서를-다시-확인한다-1280/evidence.md`
- `?? .phase3-verification/playwright/intent-document-독립-설계-의도의--8b594-버전-저장-후-같은-반례와-보고서를-다시-확인한다-1280/evidence.yaml`
- `?? .phase3-verification/playwright/intent-document-독립-설계-의도의--8b594-버전-저장-후-같은-반례와-보고서를-다시-확인한다-1440/evidence.json`
- `?? .phase3-verification/playwright/intent-document-독립-설계-의도의--8b594-버전-저장-후-같은-반례와-보고서를-다시-확인한다-1440/evidence.md`
- `?? .phase3-verification/playwright/intent-document-독립-설계-의도의--8b594-버전-저장-후-같은-반례와-보고서를-다시-확인한다-1440/evidence.yaml`
- `?? .phase3-verification/probe.py`
- `?? .phase3-verification/render.mjs`
- `?? .phase3-verification/server.py`
- `?? .venv`
- `?? backend/rulebreak/verify/coverage_types.py`
- `?? frontend/phase3-presentation.pw.ts`


### rb-contract-static

- `?? .venv`
- `?? backend/rulebreak/verify/coverage_types.py`


### rb-phase1-ui

- ` M backend/rulebreak/api/semantic.py`
- ` M docs/analysis-api.md`
- ` M frontend/src/components/explanation/AnalysisResults.tsx`
- ` M frontend/src/components/explanation/report.ts`
- ` M frontend/src/screens/SemanticPanel.tsx`
- ` M frontend/src/screens/Studio.tsx`
- `?? frontend/src/components/explanation/CauseDetails.tsx`
- `?? frontend/tests/e2e/explanation/cause-analysis.spec.ts`
- `?? tests/test_cause_api.py`
