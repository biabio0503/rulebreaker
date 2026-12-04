# PROGRESS.md — 현재 상태 (2026-12-04 KST)
## Baseline / 다음 작업
대상: https://github.com/biabio0503/rulebreaker (public, push 허용). 분석한 main commit `1b87a91499bc25d311129ee84b4f4f388872f46c` (Initial commit), root README.md만 존재. 다른 branch 없음 확인. 이 시점에 제품 코드, lock, CI, test, fixture, LICENSE, 배포, screenshot 없음. 기존 README는 제목만. 이번 문서 작성은 제품 개발 상태와 별도. 이 문단은 원격 초기 조사 기록이다. 현재 상태는 아래 세션 기록과 추적표에 반영한다.
다음 작업: **T-01** — 새 작업 브랜치 생성/현재 git 확인, tooling 및 synthetic fixture/golden 계약, 첫 실행. T-02 이후 T-03/T-04 병렬 가능. 실제 로컬 git/worktree와 환경은 아직 확인 불가.
상태: TODO(시작 전), IN_PROGRESS, IMPLEMENTED(코드는 있으나 미검증), VERIFIED(acceptance 전부 검증), BLOCKED(외부 차단), FAILED(구현/검증 실패). 상태 변경은 코드/실행 evidence 기반. 상태만 바꿔 완료 금지.
- 필수 기능 구현율 = (IMPLEMENTED + VERIFIED 상태 필수 ID) / 24 = 0/24=0%. 검증률 = VERIFIED / 24 = 0%. Required tasks verified = 0/15=0%. Optional separately. BLOCKED/FAILED는 verified에서 제외; 구현 파일 일부 존재해도 acceptance 미충족이면 IN_PROGRESS/FAILED.
- 테스트 실행: 없음 (코드·환경 없음). 제품 평가 A/B/C NE. 문서 검토는 제품 점수에 미포함. 
## 요구사항 상태 / 추적 (실제 code/test 경로는 구현 후 채움)
| ID | Priority | Tasks | State | Code | Test executed | Evidence |
|---|---|---|---|---|---|---|
| FR-001 | P0 | T-04 | TODO | — | — | — |
| FR-002 | P0 | T-02 T-09 | TODO | — | — | — |
| FR-003 | P1 | T-10 | TODO | — | — | — |
| FR-004 | P0 | T-03 T-11 | VERIFIED | engine · round-3, round-11 | core + integration | docs/evidence/ |
| FR-005 | P0 | T-05 T-11 | VERIFIED | search · round-5, round-11 | core + integration | docs/evidence/ |
| FR-006 | P0 | T-06 T-11 | VERIFIED | blame · round-6, round-11 | core + integration | docs/evidence/ |
| FR-007 | P1 | T-06 T-12 | TODO | — | — | — |
| FR-008 | P0 | T-07 T-12 | TODO | — | — | — |
| FR-009 | P0 | T-08 T-12 | TODO | — | — | — |
| FR-010 | P1 | T-04 T-12 | TODO | — | — | — |
| FR-011 | P1 | T-13 | TODO | — | — | — |
| FR-012 | P1 | T-10 | TODO | — | — | — |
| FR-013 | P0 | T-01 T-14 | TODO | — | — | — |
| ALG-001 | P0 | T-02 T-03 | TODO | — | — | — |
| ALG-002 | P0 | T-05 | TODO | — | — | — |
| ALG-003 | P1 | T-06 | TODO | — | — | — |
| ALG-004 | P0 | T-07 | TODO | — | — | — |
| ALG-005 | P0 | T-08 | VERIFIED | verify/regression.py · round-8 | core + integration | docs/evidence/ |
| UI-001 | P1 | T-09 T-11 T-12 T-13 T-14 | TODO | — | — | — |
| NFR-001 | P1 | T-01 T-15 | TODO | — | — | — |
| NFR-002 | P1 | T-05 T-07 T-14 | TODO | — | — | — |
| NFR-003 | P1 | T-14 T-15 | TODO | — | — | — |
| SEC-001 | P0 | T-02 T-04 T-14 | TODO | — | — | — |
| SEC-002 | P1 | T-10 T-14 T-15 | TODO | — | — | — |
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
| T-10 | P1 | IN_PROGRESS | draft and compare | round-10 pending | offline drafting |
| T-11 | P1 | VERIFIED | api/analysis.py | tests/test_analysis_api.py | T-13 |
| T-12 | P1 | IN_PROGRESS | frontend/src/screens/ | round-12 pending | graph, patch, verify, history |
| T-13 | P1 | TODO | — | — | T-11 T-12 |
| T-14 | P1 | TODO | — | — | T-10 T-13 |
| T-15 | P1 | TODO | — | — | T-14 |
| T-16 | P2 | TODO | — | — | T-08 |
| T-17 | P3 | TODO | — | — | T-13 |
완료 작업(제품): 없음. 진행 중: 없음. 예정: 위 표. 발견된 버그: 실행 전이므로 미검증(버그 없음 의미 아님). 기술 부채: 구현 전이라 미측정.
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
