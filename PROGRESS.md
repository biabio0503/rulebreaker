# PROGRESS.md — 현재 상태 (2026-12-04 KST)
## 현재 상태

추가 보드게임 목표는 **고정 채점 조건에서 달성 차단** 상태다. 규칙 단독의 실측은 33/100, 가능한 상한은 37/100이고 요구 재현율은 90/100이다. 단독 수정 11/100, 기준 제공 수정 92/100, 공식 문장 의미 성공 6/20이며 새로운 3게임 45건에는 제품을 실행하지 않았다. [현재 목표](GOAL.md) · [개발 기록과 재현 명령](ITERATIONS.md) · [독립 증명](benchmarks/reports/historical-ceiling.md)

### 원래 보상 규칙 제품의 검증 이력

공개 `codex/dev` 커밋 `e141949`의 릴리스 검사, 제출 후보 ZIP 설치·실행, 브라우저 및 CI 검증을 마쳤다. **필수 요구사항 24/24, 필수 작업 15/15 VERIFIED**. 소유자가 2026 Junsuk Lee MIT 적용을 확정했다. 내부 교차평가는 A 99.0, B 99.0, C 98.5다. [라이선스 및 산출물 근거](docs/evidence/round-16/licenses.md) · [GitHub Actions](https://github.com/biabio0503/rulebreaker/actions/runs/47267080813)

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
| FR-007 | P1 | T-06 T-12 | VERIFIED | graph/, api/analysis.py | test_graph.py | round-12/review.md |
| FR-008 | P0 | T-07 T-12 | VERIFIED | patch/, api/analysis.py | test_patch.py, test_pareto.py | round-12/review.md |
| FR-009 | P0 | T-08 T-12 | VERIFIED | verify/, api/analysis.py | test_verify.py | round-12/review.md |
| FR-010 | P1 | T-04 T-12 | VERIFIED | storage/, api/analysis.py | test_versions.py, test_analysis_api.py | round-12/review.md |
| FR-011 | P1 | T-13 | VERIFIED | report/export.py, ReportScreen.tsx | test_report.py, report.spec.ts | round-12, round-13 |
| FR-012 | P1 | T-10 | VERIFIED | drafts/, screens/DraftPanel.tsx | test_interpretations.py, draft.spec.ts | round-10 |
| FR-013 | P0 | T-01 T-14 | VERIFIED | examples/ | test_examples.py, fixtures.spec.ts, report.spec.ts | round-5, round-14, round-15 |
| ALG-001 | P0 | T-02 T-03 | VERIFIED | dsl/, engine/ | test_dsl.py, test_engine*.py | round-2, round-3 |
| ALG-002 | P0 | T-05 | VERIFIED | search/hunt.py | test_search.py, test_search_oracle.py | round-5 |
| ALG-003 | P1 | T-06 | VERIFIED | blame/replay.py | test_blame.py | round-6 |
| ALG-004 | P0 | T-07 | VERIFIED | patch/synthesis.py | test_pareto.py, test_patch.py | round-7 |
| ALG-005 | P0 | T-08 | VERIFIED | verify/regression.py | test_verify.py, test_analysis_api.py | round-8 |
| UI-001 | P1 | T-09 T-11 T-12 T-13 T-14 | VERIFIED | frontend/src/ | 22 Playwright tests, 2 desktop viewports | round-14/browser-review.md |
| NFR-001 | P1 | T-01 T-15 | VERIFIED | README.md, uv.lock, frontend lock | clean clone setup + 3-case README smoke | round-15/clean-checkout.md |
| NFR-002 | P1 | T-05 T-07 T-14 | VERIFIED | search/, patch/, worker/ | scripts/benchmark.py, test_jobs.py | round-14/independent-benchmark.json |
| NFR-003 | P1 | T-14 T-15 | VERIFIED | CI, README, scripts/audit_tree.py, scripts/check_license_artifacts.py | clean Linux CI, macOS ZIP install/run, source/wheel/sdist/web notices | round-16/source-audit.json, round-16/licenses.md |
| SEC-001 | P0 | T-02 T-04 T-14 | VERIFIED | dsl/source.py, api/security.py, worker/ | compiler/HTTP/worker negatives, dependency audit | round-2, round-4, round-14 |
| SEC-002 | P1 | T-10 T-14 T-15 | VERIFIED | LICENSE, LICENSES/, REFERENCES.md, docs/third-party/, scripts/oss_inventory.py | MIT, upstream hashes, policy negatives, local export/delete, scoped distribution gates | round-16/licenses.md, round-15/clean-checkout.md |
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
| T-14 | P1 | VERIFIED | round-14/, round-15/ | local CI gates, benchmark, 3 cases, 22 E2E, 92.02% branch coverage | T-15 |
| T-15 | P1 | VERIFIED | README, LICENSE, notices, pinned CI, source ZIP checks | round-16/, GitHub-hosted CI, extracted ZIP | 소스·배포 범위 변경 시 고지 재검토 |
| T-16 | P2 | TODO | — | — | T-08 |
| T-17 | P3 | TODO | — | — | T-13 |
진행 중인 작업과 잔여 gate는 위 표에서 추적한다.
## 최초 설계 당시의 결정과 미확정 사항

이 절은 구현 전 기록이다. 현재의 검증 상태와 차단 사유는 상단 표를 따른다.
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

## 제출 후보 검증 · 2026-12-04 KST

- 5235ee5의 새 Git 사본과 ZIP 추출본을 각각 설치해 기본 포트에서 세 모델을 실행했다. 두 설치본 모두 Python 230개와 Chromium 22개가 통과했다. 코어 분기 565/614. [명령과 로그](docs/evidence/round-15/clean-checkout.md)
- 알고리즘 검토에서 발견한 잘못된 PASS를 포함한 세 결함과 화면의 격차 해소 표시를 고쳤다. 수정과 회귀 증거는 [독립 검토](docs/evidence/round-14/independent-review.md)와 [브라우저 검토](docs/evidence/round-14/browser-review.md)에 있다.
- D-09. 검증한 커밋 자체의 ZIP에 그 ZIP의 해시를 넣으면 해시가 다시 바뀐다. 전달 ZIP의 Git 커밋·SHA-256·검증 결과를 같은 폴더의 별도 인수 기록에 둔다. 소유자 결정 후 LICENSE를 포함한 새 커밋에서 같은 감사를 다시 수행하고 공개 반영을 확인해야 한다.

## 라이선스 정책 및 제출 후보 · 2026-12-04 KST

소유자의 MIT 선택으로 D-08의 보류 조건이 해소됐다. 270개 잠금/빌드 의존성 위치와 21개 도구·데이터·선택 연동 기록을 대조했다. 최초 원격 CI는 두 권리자 항목이 요약표와 달라 실제로 실패했고, 수정 커밋 e141949에서 모든 필수 검사가 통과했다. 수치와 남은 조사 한계는 [Round 16](docs/evidence/round-16/licenses.md)에 있다. 공개 위치는 codex/dev이며 수업에 대한 제출 행위는 별도다. 최종 ZIP 커밋·SHA-256·실행 결과는 ZIP 옆 검증 기록으로 제공한다.

## Round 17 · 실제 보드게임 검증 (2026-12-04 KST)

- 시작 `54dd645`, 제품 수정 `0f8309f`, 로컬 `codex/dev`. 신규 엔진 0.2.0은 종료 조건이 있는 모델의 교착 및 강제 순환을 기록한다. `backend/rulebreak/search/progress.py`, `search/hunt.py`, `api/wire.py`, `verify/regression.py`, `report/`, `frontend/src/components/FindingReplay.tsx`, `screens/Hunter.tsx`에 구현했다.
- `benchmarks/{catalog,games,mutations,ground_truth,results,reports}`, `benchmarks/run_benchmark`, `tests/regression/`, `frontend/tests/e2e/boardgames.spec.ts`를 추가했다. 정상/결함 자료·공식 판본·재현 경계·범위 밖 기능은 [벤치마크 안내](benchmarks/README.md)에 있다.
- D-10. 전체 게임 대신 출처로 도달 가능성을 확인할 수 있는 국면을 명시했다. 비공개 정보는 심판 상태로, 주사위·덱은 가능한 결과 분기로 모델링했다. 확률과 플레이어의 정보 전략은 독립 평가가 필요하다.
- D-11. 원래 문서/정답을 분석기에 주지 않고 익명 입력만 전달했다. 두 분할 사이의 단순 변형을 발견해 첫 최종과 쿠 2건을 별도 보관하고 엔진 동결 상태에서 새 게임 최종을 구성했다. 보존 원시 실행·분할별 분모·실패 결과를 공개한다.
- 주평가 100개 결함·50개 정상 사례, 원인 재현 28→33, 정상 오탐 0, 자동 수정 0, 새 게임 최종 1/20. Python 260, Vitest 4, Chromium 26 통과. **신규 보드게임 성능 목표 미달.** 기존 24개 수용 항목과 별도로 추적한다. 다음 과제는 명시적인 행동 전후 계약·필수 이동 및 보상에 의존하지 않는 보호 경로를 모델에 표현하는 것이다. [평가와 점수](EVALUATION.md) · [종합 보고서](benchmarks/reports/boardgames.md)

## 보드게임 추가 목표 · 개발 중

기준 커밋 `1a605c5`에서 182개를 재실행했다. 규칙 단독 보존식 수정과 보호 전이 재검사로 고정 결함의 자동 수정이 0/100에서 8/100으로 올랐다. 검증 API, 기준 모델·설계 조건 검사, 자연어 변환 및 Studio 흐름을 추가하고 있다. 3종 45건 새 평가는 봉인되어 있다. 새 목표는 미완료다. [목표](GOAL.md) · [반복 기록](ITERATIONS.md)

## 최신 체크포인트 · 제품 9e6c796

자연어 단일 절 6/20, 보드게임 기준 제공 수정 92/100, 단독 수정 11/100을 별도 재현했다. 기존 채점기와 네 경고가 인정하는 원인 재현은 최대 37/100이다. 정상 변형을 결함으로 단정하는 비교 모드의 위험과 정상 경로 미보존 후보의 증거도 저장했다. 사용자 흐름·라이선스·새 설치를 확인했고 개발 게이트 미달로 봉인 세트는 열지 않았다. 다음 실행과 증거는 [ITERATIONS](ITERATIONS.md) 및 [Round 19](EVALUATION.md)에 있다.

## 보드게임 제출 후보 · 제품 76da36b

저장 직후 화면 전환 회귀를 수정한 제품에서 GitHub Linux와 소스 ZIP을 새로 설치한 macOS 모두 Python 323개, Vitest 4개, Chromium 30개가 통과했다. 고정 탐지 성능과 개발 게이트는 앞의 판정대로 차단 상태다. 다음 세션의 재실행 명령과 조건은 [반복 기록](ITERATIONS.md)에 있다. [원격 CI](https://github.com/biabio0503/rulebreaker/actions/runs/47280974946) · [배포 파일 검사](EVALUATION.md)

## 21차 체크포인트 · 보드게임 검증

`ffd8482`에서 참가자별 잔량·차례·선공·조건부 이동의 동작, 설계 의도에서 읽은 값의 원인과 관측값을 검증했다. 이전 코드는 서로 다른 두 선택을 같은 결과로 돌려도 수정을 통과시킬 수 있었다. 이를 재현한 결함과 실제 상태값을 덮는 진단 결함을 모두 고치고 독립 재실행했다. Python 359개 통과. 누적 분기 992/1148(86.41%). 고정 목표는 여전히 차단 상태이며 분모와 봉인 게임은 유지했다. 다음 단계는 자유 서술의 누락 정보 확인 및 원문의 명사와 실행 매개변수 연결이다. [반복 및 재실행 명령](ITERATIONS.md) · [독립 자연어 시험](benchmarks/experiments/prose-paraphrases/README.md)

이어진 `79ffe3e`에서 초과 이동 규칙에 관한 질문과 원문 편집을 실제 백엔드·브라우저에 연결했다. 독립 트랙에서 설계자가 택한 금지·정지 양쪽 결과를 저장과 재생까지 확인했다. 새 설치에서 Python 361개, Vitest 4개, 두 크기의 Chromium 32개가 통과했다. 공식 원문의 6/20 및 규칙 단독 33/100은 유지된다. [실제 화면](docs/evidence/round-21/track-clarification-1440.png) · [21차 평가](EVALUATION.md)

Ubuntu의 예제 전환 회귀를 실제 요청 지연으로 재현해 고쳤다. 관련 시나리오의 두 해상도·세 번 반복 18개가 통과했다. 고정 게임 지표와 세 게임의 봉인 상태는 그대로다. [회귀와 결과](EVALUATION.md)

## 22차 체크포인트 · 2026-12-04

`6311a5f`에서 보상 비교점이 없는 보드의 탐색 누락과 산술 오류 후 잘못된 완료 표시를 고쳤다. 원문의 이름을 실제 행동 매개변수에 저장하고, 동일한 실행 ID에 다른 대상이 대응된 두 모델에 대해 비교 미확정을 반환한다. 공식 원문 의미 확인은 8/20, 자유 서술 24건은 0/24다. 규칙 단독 재현율 33/100의 이론 상한 37/100을 별도 735,445개 경로로 재확인했다. 새 봉인 게임 실행 0회. 최종 완료 조건 미달. [구현과 재현 명령](ITERATIONS.md) · [모드별 측정과 차단 판정](EVALUATION.md)
