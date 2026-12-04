# PROGRESS.md — 현재 상태 (2026-12-04 KST)
## 현재 상태
로컬 codex/dev의 관리 기준은 main 59a3ee9에서 시작했다. 엔진·탐색·패치·검증과 저장 API, Studio/Simulator/Hunter/Replay의 실제 브라우저 검증을 마쳤다. 현재 VERIFIED는 필수 요구사항 17/24, 필수 작업 13/15다. T-14 전체 회귀 및 T-15 준비 중. SEC-002의 프로젝트 라이선스는 소유자가 보류했다. 확인한 세부 근거는 각 행과 EVALUATION.md에 있다.

## 요구사항 상태 / 추적
코어 경로는 backend/rulebreak/, 테스트는 tests/와 frontend/tests/e2e/, round 경로는 docs/evidence/ 기준.
| ID | Priority | Tasks | State | Code | Test executed | Evidence |
|---|---|---|---|---|---|---|
| FR-001 | P0 | T-04 | VERIFIED | api/main.py, storage/store.py | tests/test_versions.py | round-4/api.md |
| FR-002 | P0 | T-02 T-09 | VERIFIED | frontend/src/screens/Studio.tsx, dsl/ | tests/test_dsl.py, studio.spec.ts | round-2, round-9 |
| FR-003 | P1 | T-10 | VERIFIED | drafts/, Studio DraftPanel | test_draft.py, draft.spec.ts | round-10 |
| FR-004 | P0 | T-03 T-11 | VERIFIED | engine · round-3, round-11 | core + integration | docs/evidence/ |
| FR-005 | P0 | T-05 T-11 | VERIFIED | search · round-5, round-11 | core + integration | docs/evidence/ |
| FR-006 | P0 | T-06 T-11 | VERIFIED | blame · round-6, round-11 | core + integration | docs/evidence/ |
| FR-007 | P1 | T-06 T-12 | VERIFIED | graph/, api/analysis.py | test_graph.py | round-12, round-13 |
| FR-008 | P0 | T-07 T-12 | VERIFIED | patch/, api/analysis.py | test_patch.py, test_pareto.py | round-12, round-13 |
| FR-009 | P0 | T-08 T-12 | VERIFIED | verify/, api/analysis.py | test_verify.py | round-12, round-13 |
| FR-010 | P1 | T-04 T-12 | VERIFIED | storage/, api/analysis.py | test_versions.py, test_analysis_api.py | round-12, round-13 |
| FR-011 | P1 | T-13 | VERIFIED | report/export.py, ReportScreen.tsx | test_report.py, report.spec.ts | round-12, round-13 |
| FR-012 | P1 | T-10 | VERIFIED | drafts/, screens/DraftPanel.tsx | test_interpretations.py, draft.spec.ts | round-10 |
| FR-013 | P0 | T-01 T-14 | IN_PROGRESS | examples/ | test_examples.py, test_search.py | round-1, round-5 |
| ALG-001 | P0 | T-02 T-03 | VERIFIED | dsl/, engine/ | test_dsl.py, test_engine*.py | round-2, round-3 |
| ALG-002 | P0 | T-05 | VERIFIED | search/hunt.py | test_search.py, test_search_oracle.py | round-5 |
| ALG-003 | P1 | T-06 | VERIFIED | blame/replay.py | test_blame.py | round-6 |
| ALG-004 | P0 | T-07 | VERIFIED | patch/synthesis.py | test_pareto.py, test_patch.py | round-7 |
| ALG-005 | P0 | T-08 | VERIFIED | verify/regression.py | test_verify.py, test_analysis_api.py | round-8 |
| UI-001 | P1 | T-09 T-11 T-12 T-13 T-14 | IN_PROGRESS | frontend/src/ | studio.spec.ts, analysis.spec.ts | round-9, round-11 |
| NFR-001 | P1 | T-01 T-15 | IN_PROGRESS | pyproject.toml, uv.lock, frontend/package-lock.json | clean bootstrap and installed wheel | round-1, round-4 |
| NFR-002 | P1 | T-05 T-07 T-14 | IN_PROGRESS | search/, patch/, worker/ | test_search.py, test_jobs.py | round-4, round-5, round-7 |
| NFR-003 | P1 | T-14 T-15 | IN_PROGRESS | .github/workflows/ci.yml, README.md | checkpoint suites and branch counts | release checkout pending |
| SEC-001 | P0 | T-02 T-04 T-14 | IN_PROGRESS | dsl/source.py, api/security.py, worker/ | test_compiler_review.py, test_versions.py | round-2, round-4 |
| SEC-002 | P1 | T-10 T-14 T-15 | BLOCKED | THIRD_PARTY_NOTICES.md, docs/third-party/ | inventory + advisory audit | 프로젝트 라이선스 결정 보류 |
| ALG-006 | P2 | T-16 | TODO | — | — | — |
| FR-014 | P3 | T-17 | TODO | — | — | — |
## 작업 현황
| ID | Priority | State | Commit/code | Test/evidence | Next |
|---|---|---|---|---|---|
| T-01 | P0 | VERIFIED | pyproject.toml, uv.lock, frontend/package-lock.json, examples/, dsl/schema.py | round-1/bootstrap-tests.log · 20 passed, npm gates exit 0 | T-02 |
| T-02 | P0 | VERIFIED | backend/rulebreak/dsl/ | round-2/compiler.log, 87 passed, mypy/Ruff | T-03/T-04 |
| T-03 | P0 | VERIFIED | backend/rulebreak/engine/ | round-3/engine.log, core-regression.log | T-05 |
| T-04 | P0 | VERIFIED | backend/rulebreak/{api,storage,worker}/ | round-4/api.md, versions-jobs.log | T-09 |
| T-05 | P0 | VERIFIED | backend/rulebreak/search/ | round-5/differential.log, perf-smoke.log | T-06 |
| T-06 | P1 | VERIFIED | backend/rulebreak/{blame,graph}/ | round-6/acceptance.log | T-07 |
| T-07 | P0 | VERIFIED | backend/rulebreak/patch/ | tests/test_patch.py, tests/test_pareto.py, round-7/ | T-08 |
| T-08 | P0 | VERIFIED | tests/test_verify.py | verification verdict | T-12 |
| T-09 | P1 | VERIFIED | frontend/src/screens/{Studio,RuleForm}.tsx | frontend/tests/e2e/, round-9/ | T-10/T-11 |
| T-10 | P1 | VERIFIED | draft and compare | round-10/backend.log, browser.md | offline drafting |
| T-11 | P1 | VERIFIED | api/analysis.py | tests/test_analysis_api.py | T-13 |
| T-12 | P1 | VERIFIED | frontend/src/screens/ | round-12/review.md, review-playwright.log | T-13 |
| T-13 | P1 | VERIFIED | report/, api/reports.py, ReportScreen.tsx | round-13/report-tests.log, report.spec.ts | T-14 |
| T-14 | P1 | IN_PROGRESS | — | — | T-10 T-13 |
| T-15 | P1 | TODO | — | — | T-14 |
| T-16 | P2 | TODO | — | — | T-08 |
| T-17 | P3 | TODO | — | — | T-13 |
진행 중인 작업과 잔여 gate는 위 표에서 추적한다.
## 결정 / 위험 / blocker
- D-01: 최신 RuleBreak 논의와 새 repo로 대상 선택. 원본 전체 와이어프레임/기획 전문 미확보; 요약으로 복원한 10화면 및 핵심 기능. 원본 확보 후 차이 검토.
- D-02: Python deterministic bounded engine + FastAPI + React TS, SQLite; 대안 solver-first/hosted DB 보류. 검증 환경, package versions 미확정.
- D-03: explicit DSL fairness/normal semantics 및 offline draft fallback. 설계 예제 수치는 oracle 예정; 실행 결과 아님.
- D-04: 데스크톱 IDE. mobile 전용·외부 배포 제외.
- D-05: MIT 후보, 프로젝트 라이선스 소유자 결정과 dependencies 검토 필요(최종 release blocker).
- D-06: bounds/coverage/3 fixtures 초안. 환경 측정 및 확인 필요. 경쟁 도구 문헌 비교만 수행; 실제 비교/유사 연구 조사 추가 필요.
- 외부 의존성: Node/Python/Git/browser/설치 권한과 로컬 Ollama 선택 지원 확인 필요. Ollama가 없어도 필수 경로 유지. 연결된 GitHub에서 main root 읽기 가능; 로컬 실행 권한/도구는 별도 세션 필요. 독립 리뷰 가능 여부 미확정.
## 세션 기록 (append)
2026-12-04: initial main baseline 확인; 관리 문서 7종 설계, 요구사항↔작업 매핑 생성; 제품 코드 변경 없음. 초기 상태 0%. 코드 작업 시작 후 매 세션에 날짜/branch/commit/changed files/requirement statuses/commands/exit counts/issue IDs/next action 추가. 
## 재개 템플릿
- Session / commit / environment:
- Completed / verified IDs and evidence:
- Failed / blockers / severity:
- Decisions / alternatives / impact:
- Tests command, exit, counts, paths:
- Current A/B/C (EVALUATION link):
- Next unblocked task:

2026-12-04: management commit `04add98919767026e0a2894ba7876a9a6e58754c` read back from main; only 7 markdown files changed. Clarified search baseline and Pareto semantics, added rubric scoring evidence subdivisions within original weights; product statuses unchanged. See EVALUATION Round 0 document check.

## 작업 사본 부트스트랩 · 2026-12-04
- 기준 커밋 59a3ee9, codex/dev. 원본 7개 문서와 Git 상태 확인. 현재 작업은 T-01.
- D-07. 지정 작업 공간에 원본 Git 기록을 포함해 복제했다. 도메인 fixture의 유한 타입 선언을 backend/rulebreak/dsl/schema.py에 둔다. 파서와 폼이 같은 구조 계약을 재사용할 수 있다.
- D-08. 소유자가 라이선스 결정을 보류했다. 최종 SEC-002/T-15의 LICENSE 조건은 미충족이다.
- 증거: docs/evidence/round-1/bootstrap.md. 제품 테스트 실행 전이며 VERIFIED 개수는 0/24, 0/15다.

Round 1 gate: Python 3.11.18의 사례·스키마·설치 테스트 20 passed. npm lint/typecheck/unit(1)/build 성공. T-01 VERIFIED (1/15). FR-013/NFR-001 실제 제품 검증 대기.
