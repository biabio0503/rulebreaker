# EVALUATION.md — append-only evidence ledger
Product scores per [RUBRIC](RUBRIC.md); current latest round 0. Do not overwrite previous rounds. Missing evidence NE, release lower bound counts only evidenced points. 
## Evaluation Round 0 — baseline (2026-12-04 KST)
- 대상: `1b87a91499bc25d311129ee84b4f4f388872f46c` main, initial README only.
- 환경: GitHub repository metadata and root contents/branch read via authenticated connector. Local runtime not accessed.
- 검증: repository get, main branch metadata, root contents and branches listing, README content fetch. 결과: root README only, no implementation/test/CI. No application commands executed, no actual benchmark or browser screenshots.
- 아이디어 및 창의성: NE; A1/A2/A3/A4 NE (concept documented; implementation and comparison run absent).
- 완성도: NE; B1 verified ratio 0/24, evidenced B1=0/25 by formula; B2/B3/B4/B5 NE, no fabricated score.
- 기술적 난이도: NE; C1/C2/C3/C4 NE. Previous delta N/A.
- 현재 점수 목표 미검증. Completion BLOCKED by all mandatory work pending, no LICENSE, no evidence.
- 경쟁 비교(문헌 검토, 2026-12-04):
- Alloy Analyzer: https://alloytools.org/spec.html — 유한 scope의 반례 탐색. https://alloytools.org/faq/how_does_the_alloy_analyzer_differ_from_theorem_provers.html
- TLA+ TLC: https://lamport.azurewebsites.net/tla/tools.html — 명시 상태 모델 검사 및 safety/liveness.
- OPA: https://www.openpolicyagent.org/docs/policy-testing — Rego 정책과 테스트.
- Z3: https://microsoft.github.io/z3guide/docs/optimization/combiningobjectives/ — 다목적/Pareto 최적화.
- 위 공식 자료는 2026-12-04 확인. 문서 비교만 수행했고 실제 경쟁 제품 실행 비교는 아직 수행하지 않음. 관련 연구/유사 구현 추가 조사 필요; 세계 최초 주장 금지.
- 차별성 가설: contribution-equivalent baseline/exploit pair + collateral-aware patch + fresh regression, natural-language ambiguity comparison integrated. Verify with real implemented case and compare feature/workflow against existing tools; search for reward-design/model repair literature. No uniqueness proof.
- 기능별 상태: all 26 IDs TODO, no implementation or run (see PROGRESS). UI review: unavailable; original wireframe file not recovered, 10-screen summary used. Code quality/architecture/security/performance: not evaluated (no code).
| Issue | Severity | Requirement/task | Evidence | Improvement |
|---|---|---|---|---|
| E0-01 | High (development gap) | ALL / T-01–T-15 | initial README-only commit | bootstrap then implement acceptance |
| E0-02 | Medium | UI-001 / T-09 | original wireframe not accessible; prior outline only | reconcile if obtained, browser acceptance |
| E0-03 | High (release blocker) | SEC-002 / T-15 | no LICENSE/inventory | choose compatible license, attribution |
| E0-04 | Medium | A1 / T-14 | doc-only comparisons | competitor/workflow evidence and additional prior art |
- 수정 사항: 관리 문서 설계 및 연결만; no product fixes. 회귀: not run. 다음 평가 목표: T-01 fixture contracts and environment evidence, then DSL/engine tests. Final gates not met.
## 문서 검토 (제품 평가와 별개)
작성 시 canonical inventory에서 PLAN/PROGRESS를 생성하여 ID 매핑 및 DAG 검사; 결과는 저장소 반영 후 실제 검증과 구분. 원본 기획 전문/와이어프레임과 대조 검증은 미완료. 
## Evaluation Round N — append template
- Version/commit and dirty diff hash:
- Date/time, OS/CPU/RAM, runtime versions, browser:
- Evaluator: main self-review / independent reviewer identity or unavailable:
- Exact commands + exit, pass/fail/skip counts, paths to logs:
- Requirement→task→source/test→result→rubric ID trace:
- A1(30), A2(30), A3(25), A4(15): score/NE, evidence, deduction, subtotal:
- B1(25), B2(25), B3(20), B4(20), B5(10): score/NE, evidence, deduction, subtotal:
- C1(30), C2(25), C3(25), C4(20): score/NE, evidence, deduction, subtotal:
- Delta from previous round, comparable basis:
- Existing service comparison (date/source, actual vs documentation):
- Functional/oracle/regression results including bounds/seed/cutoff:
- UI/UX evidence screenshots, viewport, keyboard/console:
- Code and architecture review:
- Security/license audit; performance measured hardware and p95:
- Issues (ID, Critical/High/Medium/Low, steps, req/task, evidence, priority):
- Fixes actually applied (commit, before/after evidence):
- Regression retest commands/results:
- Remaining improvements/next goals:
- Hard gates checklist, each PASS/FAIL/NE; final completion yes/no and rationale:

### Document authoring static checks (2026-12-04)
- 7 expected document names; 26 unique requirements (24 mandatory), 17 unique tasks (15 mandatory); zero orphan requirement→task links, zero orphan tasks, all dependencies exist and DAG acyclic; A/B/C weights each 100. Generated from shared in-memory inventory. This verifies document structure, not implementation or original wireframe completeness. Remote persistence/readback must be checked separately.

### Remote readback and consistency review (2026-12-04)
- First management commit `04add98919767026e0a2894ba7876a9a6e58754c`: main ref, exact 7 root files, all 7 text bodies fetched, diff confirms 6 added and README modified only. Readback parsed 26 requirement headings / 17 task headings; all forward links resolve to known task IDs, all IDs present in PROGRESS, no orphan requirements/tasks. This is static document verification, not program verification.
- Review refinements: remove ambiguity around highest normal baseline vs non-normal reward, final context signature and missing comparisons; define exact collateral ordering; add per-evidence point allocations within existing rubric weights; clarify README current root. No product feature implemented or scored. Source design file not available; final fidelity review remains open.

## Round 1 · 작업 사본 확인 (2026-12-04 KST)
- git status, git log, git ls-files로 main 59a3ee9의 추적 대상 7개와 원본의 clean 상태를 확인했다. codex/dev에서 T-01 착수. docs/evidence/round-1/bootstrap.md 참조.
- E0-03 소유자 결정 보류. 프로젝트 라이선스 게이트 OPEN.
- Round 0 대비 제품 점수 갱신 전. T-01의 설치 및 예제 검증 결과는 별도로 추가한다.

### T-01 설치 및 계약 gate
Python 3.11.18: .venv/bin/pytest -q tests/test_examples.py tests/test_toolchain.py tests/test_schema.py → exit 0, 20 passed (round-1/bootstrap-tests.log). npm run lint, typecheck, test -- --run, build → 각각 exit 0, 도구 단위 테스트 1 passed. 세 모델 및 설계자 기대값 구문 검사. 엔진 검증, 화면 검증 및 성능 점수는 아직 NE.

## Round 2 · DSL 컴파일
- backend/rulebreak/dsl/{schema,source,expressions,compiler}.py. CPython 3.11.18, Ruff/mypy 및 예제·구조·표현식·컴파일러 테스트 87 passed. tests/test_dsl.py 구현 전 collection failure 및 수정 후 출력은 docs/evidence/round-2/에 보존.
- 독립 리뷰에서 명시적 YAML 태그의 예외 누출, enum 순서에 따른 형식 비교, 음수 기여의 표현 방식별 처리, 오류 위치 손실을 발견했다. 태그 단계 검사, enum 도메인 정렬, 상수 기여 평가, 실제 원문 경로 매핑으로 수정했다. 동일 조건의 세 사례를 serialize→compile하여 SHA256 동일성 확인.
- T-02 단계 수용 기준 통과. T-03/T-04를 진행한다. UI 왕복과 API 입력 보호는 해당 통합 단계에 남아 있다. 전체 필수 요구사항 0/24, 작업 2/15. 점수 평가 보류.

## Round 3 · 결정론적 상태 전이
- docs/evidence/round-3/engine.log: CPython 3.11.18, 엔진 테스트 25 passed, 문장 198/198 및 분기 64/64. 원자 적용 순서 120개, 독립 해석기와 418개 경로 1,672개 중간 상태 대조. T-03 및 ALG-001 VERIFIED. 핵심 누적 회귀 115 passed.
- Round 2 추가 독립 검토 및 가변 모델 복제 격리: docs/evidence/round-2/review-regression.log, 116 passed. 세 작업과 한 필수 요구사항이 VERIFIED. FR-004 브라우저 검증은 대기.

## Round 5 · 동일 기여도 탐색
- D=8, S=50000, T=10s. 세 사례의 최고 차이 40/90/0; 각각 42/9/65 상태 방문, 비교 가능한 signature 6/1/28. 5회씩 반복한 원시 측정은 docs/evidence/round-5/perf-smoke.log. 머신에서 가장 큰 p95 0.00172s 이내. API·브라우저 지연 시간과 구분한다.
- 19개 검색 테스트 통과. 32개 생성 사례, 비메모 전수 오라클, 최단 사전식 witness, 이전 Z3 결과, D/S/cancel 경계를 교차 확인. docs/evidence/round-5/differential.log. ALG-002/T-05 VERIFIED.
- 최초 상태 해시, 행위자별 전체 기여 원장, 공유 상태 및 명시된 최종 context를 고정한다. 한 사람의 행동열은 행위자를 고정하고, 복수 행위자가 등장한 경로는 순서 전체가 같은 경우에 비교한다.

## Round 4 · API 및 worker 통합 gate
- 실제 Uvicorn loopback에서 3개 사례 생성/재조회와 AST/YAML/SHA256 일치 확인. SQLite 충돌·롤백·재시작, 취소·작업자 종료, 불완전 결과 상태 처리에 관한 8개 테스트 통과. 설치된 wheel에 담긴 사례를 새 환경에서 읽었다. docs/evidence/round-4/{api.md,versions-jobs.log}.
- 자식 프로세스 완료 기록 직전에도 deadline을 확인하도록 수정한 후 회귀했다. T-04 및 FR-001 VERIFIED. 라이선스 결정 보류. 전체 3/24 필수 요구사항, 5/15 작업 VERIFIED.

## Round 6 · 재현, 축소 및 규칙 관계
- 정확한 원본 경로와 최고 정상 보상을 재검증하고, 같은 기여도에서 한 번의 행동 삭제로 더 줄일 수 없는 경로를 계산했다. 동아리 예제에서는 8단계/40점 격차에서 6단계/20점 격차로 줄었다. 정상·대안 경로별 보상 효과 합계와 순차 삭제 조건을 검사했다.
- graph/replay 수용 테스트: docs/evidence/round-6/acceptance.log. 원본 해시 불일치, partial baseline, AST edge/source 위치 포함. T-06, ALG-003 VERIFIED. 전체 4/24 필수 요구사항, 6/15 작업 VERIFIED.

## Round 9 · Rule Studio
- 실제 Chromium 1280×800, 1440×900에서 Vite와 FastAPI, 임시 SQLite 사용. 폼 ↔ YAML, 잘못된 guard·문법 진단 및 저장 차단, 원문 jump/focus, 저장과 reload 경로 통과. 시각 점검물 docs/evidence/round-9/{dashboard,studio,invalid}-{1280,1440}.png.
- Golden 응답 스키마가 뒤처져 유효한 revision을 표시하지 못했던 문제를 발견, OpenAPI 생성 타입과 실제 응답 검사를 동기화 후 두 viewport 성공. T-09, FR-002 VERIFIED. 5/24 필수 요구사항, 7/15 작업. T-10, T-11 진행.

## Round 7 · Pareto Patch
- 독립 재계산으로 후보별 지표와 동률을 포함한 frontier를 확인했다. 동아리 예제의 lifetime 보너스 변경 한 건은 잔여 격차 0, 정상 실패 0, 보상 손실 0이다. 정수 변경과 actor별 1회 cap, 불변식 실패, 기존 hash 호환 및 제한 도달을 포함해 12개 수용 테스트가 통과했다. 후보가 실제 원본 revision을 변경하지 않는 HTTP 테스트도 통과했다. docs/evidence/round-7/{acceptance.log,http-patch.log}.
- T-07/ALG-004 VERIFIED. 생성된 후보는 별도 검증과 명시적 적용을 거쳐야 프로젝트가 변경된다.

## Round 8 · 보존 검증 및 명시적 적용
- 기존 모든 반례가 사라지고 모든 고정 정상 기대값을 만족해도, 다른 경로에서 새 보상이 나오는 fixture를 fresh search로 찾아 FAIL을 반환했다. 정상 파괴 후보, 고정 비교 정책 변경, 빈 정상군, 유한 상태 한도, 취소, 안전한 모델을 점검했다. 실제 HTTP/worker PASS → apply → stale conflict → restore를 검증했다.
- docs/evidence/round-8/regression.log 10 passed. T-08, ALG-005 VERIFIED. 증거는 immutable revision, candidate hash, hunt ID, bounds에 묶인다.
## Round 11 · Simulator, Hunter, Replay
- docs/evidence/round-11/browser.md: 2개 viewport에서 실제 시나리오 4 passed, 0 skipped. 50점 수동 실행, +40 자동 발견, 원본/최소 trace 전환, source jump, PARTIAL 및 취소 확인. FR-004, FR-005, FR-006, T-11 VERIFIED.

## Round 10 · 입력 초안 및 해석 차이
- 고정 문형 5개, 영어·한국어, 모호성·미지원 문장과 옵트인/timeout/잘못된 응답 등 18개 수용 검사. 로컬 소켓 프로토콜 확인. 설치된 실제 모델 가중치에 대한 별도 사용자 추론은 실행하지 않았다.
- 두 viewport에서 초안 미선택 상태, 같은 재가입 경로 5단계에서 60/40으로 처음 갈리는 지점, 정상 경로 일치, 수동 선택이 영구 저장을 발생시키지 않음을 확인. docs/evidence/round-10/{backend.log,browser.md}. 전체 Python 통합 검사는 당시 221 passed. 클라이언트의 refresh 가능한 실제 스키마를 사용한다.
- FR-003, FR-012, T-10 VERIFIED. T-12, 이후 T-13~15 잔여. 로그 공유용으로 로컬 checkout 절대 경로 접두사만 <checkout>으로 치환했다. 오류 메시지와 수치·판정·테스트 내용은 보존했다.

## Round 12 · 그래프, 수정, 판정 및 이력
- 두 viewport에서 실제 그래프 원문 이동/선택 경로, 보상 손실 후보 FAIL, 정상 보존 후보 PASS, 명시적 적용·복원·새로고침 및 오래된 PASS의 HTTP 409 복구. 각 크기의 실제 PNG 및 기록은 docs/evidence/round-12/. FR-007/008/009/010 및 T-12 VERIFIED.
## Round 13 · 보고서 및 사례 탐색
- 퀘스트와 봉사 사례로 브라우저에서 탐색 후 보고서 화면과 실제 JSON 응답의 방문 범위, 경로 수, 최대 격차(+90/0)가 일치하는지 확인했다. 실제 Markdown 다운로드 및 파일 이름, empty state, 가로 레이아웃, console/pageerror 확인. 두 크기에서 네 시나리오가 5.4초에 통과했다. 보고서 API 테스트 3 passed, partial 최대 격차 미확정, 기존 원본/수정/최종 결과 연결 및 해시 검증. docs/evidence/round-13/ 참조. T-13/FR-011 VERIFIED.
## Round 14 · 독립 검토 중 발견 및 수정
- I14-01 기여도가 달라진 기존 경로를 차단으로 집계했다. 동일한 signature에서 보상이 같아졌거나 대안 실행이 실제 거부된 경우만 차단 지표에 반영하도록 수정.
- I14-02 원본에서도 실패한 불변식의 새 실패 경로를 놓쳤다. 동일한 행동열에 대해 원본·후보 상태의 곱을 유한 탐색하여 새 위반을 확인한다. 예산 초과는 후보를 frontier에 포함하지 않는다.
- I14-03 마지막 행위자가 지급 대상과 다른 다중 행위자 사례에서 기존 엔진이 잘못된 PASS를 반환했다. 모든 수혜자의 보상을 독립적으로 수집하고 실제 행위자 순서를 고정했다. 재생·축소·귀속도 동일한 정의를 따른다. 엔진 버전을 0.1.1로 올리고 이전 결과의 재적용을 409로 차단했다. 이전 기록은 보고서에서 확인할 수 있다. 실패와 수정 후 회귀는 docs/evidence/round-14/independent*.log, beneficiary-fixes.log.
