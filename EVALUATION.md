# EVALUATION.md — append-only evidence ledger

## 2026-12-05 규칙 단독·설계 의도 기준선

[범위 변경](docs/optimization/2026-12-05/SCOPE_REDUCTION.md) · [실행 결과](docs/optimization/2026-12-05/BASELINE.md) · [병목 분석](docs/optimization/2026-12-05/FAILURE_ANALYSIS.md)

제품 `ceb8405`의 독립 원시 반례 재생 164/164, 정상 오탐 0/170, A 사전 적격 탐지 28/30 및 전체 탐지 28/107, B 전체 탐지 28/107을 기록했다. 엄격 재생·원인·정량 게이트의 집계와 Studio 표시는 `09dc1b4`에서 검증했다. 첫 브라우저 실행 실패와 수정을 거친 최종 전체 회귀를 함께 보존했다. [원시 예측·채점](docs/optimization/2026-12-05/capture/) · [전체 실측 지표](docs/optimization/2026-12-05/metrics.json)

## 보존된 이전 제출 및 개발 이력

아래 기록은 당시 제품과 평가 계약에 귀속된다.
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

### 전체 QA 및 clean checkout
- T-12 잠재 오해를 수정했다. 이전 경로가 계속 허용돼도 보상 격차가 0이면 화면에 “격차 해소”로 표시한다. 수정 전 4건의 해소 라벨 중 0건, 수정 후 양쪽 크기에서 4건 모두 확인했다.
- main 59a3ee9에서 분기한 codex/dev 5235ee5 체크아웃에서 실제 README 설치 및 기본 포트로 세 사례를 실행했다. 230 Python tests, 4 Vitest, 22 Playwright, 0 skipped. 코어 분기 565/614=92.02%. 별도 OpenAPI drift, lint, typecheck, build 성공. 통합 후 git status empty. docs/evidence/round-15/clean-checkout.md.
- FR-013/UI-001/NFR-001/NFR-002/SEC-001 및 T-14 VERIFIED. 실측 범위에서 열린 Critical/High 구현 결함이 없다. Optional macOS Chromium 외 브라우저·실제 Ollama 모델 가중치·호스팅된 CI 결과는 미검증이다.
- NFR-003, SEC-002 및 T-15는 LICENSE 미결정으로 BLOCKED. 필수 VERIFIED 22/24, 작업 14/15. 중간 후보 ZIP은 250개 Git 파일과 바이트 일치, release gate는 LICENSE 누락으로 실패했다. 결과를 통과로 기록하지 않는다.

## Round 15 · 설치 재현, 패키지, 품질 판정

| 확인 항목 | 관측한 근거와 판정 |
| --- | --- |
| 설치·실행·테스트 | 빈 Git 사본과 별도 ZIP 추출본에 잠금 파일로 설치했다. 기본 포트에서 세 사례의 범위 내 최대 보상 차이 40, 90, 0을 재현했다. 각 환경에서 Python 230개, Chromium 22개 통과, skip 0. 새 clone에서 Vitest 4개 통과. 코어 분기 92.02%. [환경 및 로그](docs/evidence/round-15/clean-checkout.md) |
| 독립 알고리즘 및 회귀 | 별도 모델로 9,841개 행동열을 열거하고 Z3 36개 질의로 대조했다. 제품 코드에서는 무가지치기 오라클과 Pareto 비교, 신규 반례·정상 손실 거부, 부분 탐색 미확정, 동시 수정 충돌을 검증했다. [대조 기록](docs/evidence/round-1/comparison/README.md) · [독립 검토](docs/evidence/round-14/independent-review.md) |
| 사용자 흐름과 산출물 | 두 데스크톱 해상도에서 실제 백엔드와 10개 화면을 검증했다. 동아리 수정 후 기존 반례 4쌍의 격차가 해소되고 보호 시나리오 5개가 유지됐다. JSON과 Markdown을 같은 실행에서 내보냈다. [브라우저 검토](docs/evidence/round-14/browser-review.md) · [실제 보고서](docs/evidence/round-13/club-verification.md) |
| 의존성 및 소스 감사 | Python, 프런트엔드, 계약 생성기의 최종 잠금 파일 조사에서 알려진 취약점 0건. 중간 후보 ZIP 250개 파일은 Git 바이트와 일치했고 비밀 패턴 및 금지 경로 검사가 통과했다. [의존성 감사](docs/evidence/round-14/dependency-audit.md) · [소스 검사](docs/evidence/round-15/candidate-tree.json) |
| 내부 품질 점수 | 아이디어·창의성 **99.0**, 완성도 **94.8**, 기술적 난이도 **99.0**. 완성도는 22/24의 구현 검증 비율과 라이선스 누락에 따른 문서·배포 항목 상한을 반영했다. 교차검토자의 참여 범위, 항목별 계산과 감점을 기록했다. [채점표](docs/evidence/round-14/rubric-review.md) |
| 완료 차단 | **NFR-003, SEC-002, T-15 BLOCKED**. 프로젝트 LICENSE가 없어 release 검사는 exit 1이었다. 공개 원격에 이 구현과 최신 README가 반영된 상태도 검증할 수 없다. 필수 요구사항 22/24, P0/P1 작업 14/15 VERIFIED. 프로젝트 완료 및 제출 판정은 보류한다. [실패 원본](docs/evidence/round-15/candidate-release.json) |

여기 기록된 clean clone·ZIP의 제품 커밋은 `5235ee5`다. 근거 문서까지 포함한 전달 사본은 최종 커밋에서 다시 생성하며, 대상 커밋과 ZIP 해시·추출 후 실행 결과는 ZIP 옆의 검증 기록으로 식별한다. 소유자가 라이선스를 결정하고 공개 범위를 승인하면 LICENSE를 포함한 커밋에서 재검증하고 공개 저장소를 확인해야 한다.

## Round 16 · MIT 승인, 원본 전수조사 및 배포 검증

- 소유자의 지정에 따라 자체 저작물에 2026 Junsuk Lee MIT를 적용했다. [LICENSE](LICENSE) · [출처 분류](REFERENCES.md) · [자동 검증 절차](THIRD_PARTY_NOTICES.md)
- 공식 Python sdist·기준 wheel 118개, npm 고유 배포본 205개의 원본 무결성과 고지를 대조했다. 270개 의존성 사용 위치와 도구·데이터·선택 연동 21개를 기록하고 소스 ZIP, Python 패키지, 브라우저 번들의 코드와 실제 동봉 고지를 각각 검사했다. 배포본에 이름이 없는 권리자와 선택하지 않은 모델의 라이선스는 별도 상태로 남겼다. [검증 결과와 한계](docs/evidence/round-16/licenses.md)
- I16-01~04. 독립 검토 중 불완전한 wheel/sdist/정적 빌드, 별도 workflow, 잠금 wheel 변경, 새 자산에 대한 초기 검사 누락을 재현했다. 실제 배포 멤버, 원본 바이트, 전체 workflow와 자산 등록을 검사하도록 수정했다. I16-05. 최초 GitHub Actions와 ZIP의 권리자 표 불일치 실패를 유지하고 e141949에서 갱신·재검증했다. [실패와 회귀](docs/evidence/round-16/licenses.md)
- 독립 ZIP 환경에서 README의 세 사례와 서버를 확인했다. Linux 원격 CI 및 macOS 추출본 모두 Python 251개, Chromium 22개, 코어 분기 92.02% 통과. Vitest 4개, 린트·타입·OpenAPI 동기화, 제출 ZIP 필수 파일·내용·비밀 패턴, 실제 wheel/sdist/웹 고지 검사도 통과했다. NFR-003, SEC-002, T-15 VERIFIED로 갱신했다. 필수 요구사항 24/24, P0/P1 작업 15/15. [GitHub CI](https://github.com/biabio0503/rulebreaker/actions/runs/47267080813) · [ZIP 검사](docs/evidence/round-16/source-audit.json)
- RUBRIC 항목별 갱신. A1~A4는 이전 교차검토 근거와 동일해 **99.0/100**이다. B1은 25×24/24=25, B2=25, B3=19.5, B4=20(호스팅된 Linux CI와 별도 ZIP 회귀), B5=9.5(4+3+2.5)로 **B 99.0/100**이다. C1=30, C2=25, C3=24.5, C4=19(6+4.5+5+3.5)로 **C 98.5/100**이다. 배포 문서와 유지보수 항목의 독립 검토는 상류 원문의 명시 범위 및 배포 형태가 바뀔 때 필요한 수동 조사 비용을 감점했다. 채점은 프로젝트 팀의 교차검토이며 교수자 또는 외부 법률 인증이 아니다. [이전 항목별 근거](docs/evidence/round-14/rubric-review.md) · [새 검증 근거](docs/evidence/round-16/licenses.md)

## Round 17 · 실제 보드게임, 실패 원인과 재검증 (2026-12-04 KST)

변경 전 `54dd645`에서 Python 251개가 통과했다. 개발군 최초 23/60에서 출발해, 교착 상태의 전 행동 확인 후 25/60, 단일 후속 상태로 닫힌 순환과 재생 경로 추가 후 28/60을 관측했다. 정상 30건의 오탐은 매 단계 0건이었다. 개선한 제품 커밋은 `0f8309f`다. [단계별 근거와 구현](benchmarks/reports/boardgames.md)

주평가 10개 게임에서 최초 28/100, 수정 후 33/100을 재현했다. 최종 사례 정밀도 33/38(86.8%), 개별 경고 정밀도 38/52(73.1%), 재현율 33.0%, 사례 F1 47.8%, 정상 오탐 0/50이다. 실제 경로 52/52가 독립 재생됐고 출력의 유형·수정 위치가 함께 맞은 결함은 2/100이었다. 검증 4/20과 새 최종 1/20은 개선 전후 동일했다. 100개 모두 자동 수정 비교군이 없어 후보가 없었다. 주평가 밖에 보존한 사례를 포함하면 38/122다. 최초 최종 세트의 5/20도 보존했다. 근접 변이 때문에 두 번째 최종 세트를 마련했으며 엔진은 두 평가 사이에 고정했다. [분할별 측정과 분모](benchmarks/reports/metrics.md) · [미탐 67건](benchmarks/results/misses.json)

원래 규칙을 복구한 주평가 100개는 각각 재컴파일·새 탐색 및 정상 경로 5개 재생에 성공했다. 자연어 보드게임 문장 변환은 0/20, 지원 템플릿 대조군은 3/3이다. 기존 회귀를 포함한 Python 260개, Vitest 4개, 실제 Chromium 26개, 코어 분기 593/648(91.51%)을 확인했다. 주평가 150건 중 중단·오류·충돌은 0건이었다. [보호 시나리오](benchmarks/results/reference-corrections.json) · [UI와 독립 검토](benchmarks/reports/ui.md)

### 기존 RUBRIC에 따른 재평가

아래는 고정 배점을 적용한 자체 평가다. 보드게임 목표는 위 실측으로 별도 판정했다. 24개 기존 필수 요구의 수용 근거는 Round 16을 이어받았다. 창의성이나 난이도를 보드게임 재현율 수치로 환산하지 않았다.

| 영역 | 항목별 점수 | 합계 | 근거와 감점 |
|---|---|---:|---|
| 아이디어 및 창의성 | A1 28/30 · A2 27.5/30 · A3 21.5/25 · A4 12/15 | **89.0/100** | 기존 Z3·전수 열거 비교와 같은 기여의 보상 비교, 반례·정상 보존의 연결을 인정했다. 이번에는 일반 게임 계약으로 옮길 때 패치가 0/100이었고 새 게임의 누적 채점·순서 규칙에서 1/20만 재현됐다. 실제 설계자 사용자 연구와 같은 게임을 타 도구로 비교한 추가 증거도 없다. |
| 완성도 | B1 25/25 · B2 22.5/25 · B3 18.5/20 · B4 18.5/20 · B5 9/10 | **93.5/100** | B1은 25×24/24. 두 해상도에서 실제 입력부터 재생까지 통과했고 부분 결과와 비교 불가를 보존했다. 거부된 정상 행동·부수 경고의 진단, 외부 사용자 가독성 및 현재 변경의 원격 CI 증거에 감점했다. |
| 기술적 난이도 | C1 26.5/30 · C2 24.5/25 · C3 20.5/25 · C4 18.5/20 | **90.0/100** | 타입 검사·원자적 전이·원장 비교, 64개 그래프×4깊이의 독립 오라클, 격리된 채점과 재현 가능한 리비전을 인정했다. 다중 후속 상태의 닫힌 순환, 누락된 의도와 사후 조건, 보상 비교가 없는 게임의 패치 합성은 미해결이다. |

기존 제출 후보의 과거 CI·배포 수치는 해당 리비전의 기록이다. 이 라운드는 게임 검증 범위를 확장한 로컬 결과이며 신규 품질 목표 미달을 유지한다. [고정 평가 기준](RUBRIC.md) · [공식 규칙 출처](benchmarks/SOURCES.md)

### 별도 설치와 아카이브 재현

`3e6acb7`을 로컬에서 새로 복제하고 캐시의 잠금 의존성으로 Python 환경과 frontend/node_modules를 설치했다. 프로젝트 전용 npm 캐시에 없던 패키지는 기존 사용자 npm 캐시에서 설치했다. 이 사본에서 Python 260개와 Chromium 26개(44.6초)가 통과했고 프런트엔드 빌드가 성공했다. 주평가 150개를 다시 실행해 시간·RSS를 제외한 판정, 탐색 상태 수, 경고와 재생 결과가 150/150 일치했다. 최초 소스 ZIP 감사에서 화면 캡처 두 장의 출처 등록 누락이 발견됐다. `e5872ad`에서 자체 캡처와 해시를 등록하고 940개 Git 항목에 대한 release ZIP 감사를 다시 수행해 지적 0건을 확인했다. 그 ZIP을 별도 위치에 추출하고 Git 이력 없이 오델로 15개를 실행해 6/10 탐지, 정상 오탐 0/5를 재현했다. 이 기록은 로컬 검증이며 원격 배포·제출 기록은 아니다.

## Round 18 · 보드게임 기준선과 보존식 수정

기존 150개 주평가와 보존된 32개 사례를 재현했다. 규칙 단독 모드의 첫 수정에서 독립적인 동등성 대조에 성공한 결함 8/100, 새 결함이 관찰된 후보 0/18이다. 첫 개발 테스트는 모듈 부재로 실패했고 구현 뒤 3개 모두 통과했다. 규칙 단독 탐지 33/100 및 과거 A–G와 변경 위치 일치 2/100은 그대로다. 별도 정상 기준을 받은 모드에서 100/100 결함과 28/50 정상에 행동 차이가 있었다. 128개 반례가 독립 재생됐으나 설계 결함과 합법 판본 차이를 이 입력만으로 구분할 수 없다. 유형·위치와 개별 근거는 모드별 보고서를 따른다. [재현](benchmarks/reports/iteration-baseline.md) · [수정](ITERATIONS.md) · [기준 비교](benchmarks/reports/reference-mode.md)

## Round 19 · 세 가지 입력 모드와 독립 감사

제품 커밋 `9e6c796`에서 고정된 새 검증·UI를 사용했다. Python 테스트 323개 통과, 이 환경의 코어 분기 969/1126(86.06%), Vitest 4개, Chromium 1280×800·1440×900의 핵심 시나리오 28개 통과. 별도 새 설치에서 Python 323개·브라우저 28개도 통과했다. Ruff, mypy, TS, OpenAPI drift, 빌드, 원래 합성 보상 벤치마크, MIT 및 외부 270개 기록을 확인했다. 프런트엔드와 wheel/sdist의 고지 검사도 통과했다. [새 설치 재현](benchmarks/reports/installation-board.md) · [실제 수정 화면](docs/evidence/round-18/board-repair-1440.png)

| 독립 측정 | 분자 / 분모와 적용 범위 |
|---|---|
| 단독 경고 정밀도 / 사례 정밀도 / 재현 / F1 | 38/52, 33/38, 33/100, 47.83%. 정상 오탐 0/50, 옛 최종 회귀 1/20, 출력 재생 52/52, 역사 유형+변경 위치 2/100. |
| 원인 적중과 목표의 실현성 | 과거 채점 가능 상한 37/100. 4개 추가 수용 경로는 평가자가 정답을 보고 확인. 제품 점수에서 제외. |
| 단독 수정 | 11/100. 전체 후보 23개의 보호 경로 98/115, 기준 동등성과 보호까지 충족한 후보군 55/55. 후보 12개에서 기준과 다른 동작이 남았다. |
| 설계 의도 | 기한 의무를 가진 별도 30개 개발·검증 사례의 독립 판정과 최단 경로 일치 30/30. 원래 150건에는 독립 의도 입력이 없어 이 모드의 분모에 포함하지 않았다. |
| 기준 비교 | 관측 차이 128/150, 독립 최단 반례 128/128. 원인 조건 79/100, 정확 변경 필드 포함 91/100, 두 조건 동시 72/100. 정상 오탐 28/50. 기준 제공 수정 92/100, 보호 460/460. |
| 자연어 | 공개 게임 규칙 한 절의 독립 의미 대조 6/20, 역할 추가 지정이 필요한 입력 2/20, 미지원 12/20. 별도 미공개 상태에서 작성한 한국어 자유 문장 0/8. |
| 새 게임과 정성 기준 | 3게임·결함 30·정상 15를 봉인. 개발 게이트 미충족으로 제품 최종 실행 0회. 독립 검토는 영역별 95점을 인정할 근거 부족으로 판정했다. 외부 사용자 실험 미실시. |

기존 기준과 새 모드를 구분한 보고서, 원시 응답, 채점 행과 재실행 명령을 보존했다. 이전 라운드의 점수는 그 시점의 제품에 해당한다. [단독 수정](benchmarks/reports/rules-repair.md) · [기준 수정](benchmarks/reports/reference-repair.md) · [자연어](benchmarks/reports/language-semantic.md) · [상한 감사](benchmarks/reports/historical-ceiling.md) · [독립 제품 검토](benchmarks/reports/independent-repair-review.md)

## Round 20 · 저장 직후 Simulator 이동

커밋 `7c5ff18`의 첫 GitHub Linux 실행은 Python·빌드·라이선스 검사를 통과했고 브라우저 27/28개가 통과했다. 1440px 오델로 시나리오에서 저장 직후 Simulator의 행동 선택기를 찾지 못해 45초에 실패했다. 동일 버전의 저장 응답 뒤 별도 GET이 발생하는 회귀를 로컬 Chromium에서 재현했다. 응답으로 이미 받은 불변 revision을 프로젝트·revision ID로 확인해 재사용하고 저장 직후 탐색 버튼이 다시 비활성화되는 구간을 없앴다. 시간 한도와 기존 시나리오는 유지했다. 새 네트워크 회귀와 두 보드게임 시나리오를 1280·1440에서 3회씩 실행한 18/18개가 통과했다. [첫 Linux 실행](https://github.com/biabio0503/rulebreaker/actions/runs/47279955152) · [회귀 테스트](frontend/tests/e2e/save-navigation.spec.ts)

수정 커밋 `76da36baa274ca14e113f38d2318392c6e3ee6fa`의 GitHub Linux 로그에서 Python 323개, Vitest 4개, 실제 Chromium 30개 통과를 확인했다. 타입 검사·빌드·외부 라이선스 원문·배포 고지·소스 ZIP 감사도 통과했다. 별도 macOS 디렉터리에서 해당 커밋의 ZIP을 풀고 새 가상환경과 `npm ci`로 설치했다. Python 323개, Vitest 4개, Chromium 30개(51.2초)가 통과했다. 호스트의 인터프리터·패키지 및 브라우저 다운로드 캐시를 재사용했다. 소스 ZIP은 Git 항목 1,032개와 일치했으며 감사 지적은 0건이었다. SHA-256은 `500e2a7b65cc58368c178c2058124e8b8d3f06bf9578519cd228a879fcee96cb`다. [성공한 Linux 실행](https://github.com/biabio0503/rulebreaker/actions/runs/47280974946)

별도 설치의 sdist 검사에 앞선 커밋에서 빌드한 산출물을 주었을 때 README 불일치를 검출했다. 같은 ZIP 원본으로 wheel과 sdist를 새로 빌드해 MIT 메타데이터와 고지 원문이 모두 일치함을 확인했다. 프런트엔드 번들의 7개 패키지 및 2개 빌드 도구 고지도 통과했다. 새 게임의 봉인은 유지했다. 고정 100건의 탐지 상한과 미충족 지표는 [목표 및 근거](GOAL.md)를 따른다.

## Round 21 · 자연어 일반화, 조건부 수정과 원인 진단

새 개인 자원과 차례 문형은 실제 국면 계산에 성공했다. 고정 공개 원문 의미 성공은 이전과 같은 6/20이었고, 새 독립 32문장 중 설명이 충분한 24개는 후보 0개였다. 나머지 8개에서는 추측으로 생성한 후보는 없었지만 확인 질문도 0개였다. 한국어·영어 원문, 독립 기대 행동과 제품 응답은 제품 동결 뒤 공개했고 이후 회귀로만 사용한다. 새 게임 3종의 블라인드 최종 시험은 실행하지 않았다. [동결 증거](benchmarks/experiments/prose-paraphrases/README.md) · [공개 원문 재채점](benchmarks/reports/language-semantic-dbb731a.md)

조건부 분기에서 자원 보존을 복구하는 대안을 실험하고, 정상 선택을 금지하거나 결과를 합치던 두 방법을 배제했다. 실행된 분기를 보존한 최종 `ffd8482`에서 고정 150건의 원인 재현 33/100·독립 정상 보존 수정 11/100, 전체 후보의 정상 경로 일치 98/115였다. 같은 조건의 합성 회귀에서는 기준에 부합하는 배송 후보만 남았다. 반례의 원인 위치는 실제 이전·이후 상태의 값 흐름을 추적한다. 진단 메타데이터와 필드명이 충돌하던 입력의 원래 부울값과 실행 사유가 모두 보존됨을 독립 확인했다. [제품 원본 출력과 엄격 점수](benchmarks/results/board-round21/reviewed/strict-summary.json) · [독립 검토 전후](benchmarks/results/board-review-ffd8482/observations.json)

### 누락된 경계 규칙의 확인과 배포 검사

`79ffe3e`의 새 설치에서 Python 361개·Vitest 4개·실제 Chromium 32개가 통과했다. 최초 독립 설치의 브라우저에서 확인된 favicon 404는 자체 SVG 표식을 등록해 해결했다. 첫 Linux 배포 고지 검사는 새 SVG 한 개가 허용 파일 집합에 없어서 실패했다. 수정한 검사는 HTML 참조, 원본 파일 바이트, 등록한 SHA-256이 모두 일치해야 통과한다. 변조된 아이콘과 임의의 추가 파일을 각각 거부했다. [첫 실패 로그](https://github.com/biabio0503/rulebreaker/actions/runs/47284684720) · [별도 설치와 화면 검토](benchmarks/reports/installation-board-round21.md)

같은 제품에서 고정 150건의 집계 및 원문 20건을 재확인했다. 별도 신규 트랙은 초과 이동의 허용·거부·승리를 설계자 선택에 따라 실제로 재현했다. 선택에 앞서 임의 해석을 생성하지 않았다. 기존 24개 자유 서술 의미 재현은 공개 후 회귀에서도 0/24였다. 정성 3개 항목의 95점과 새 게임 80%는 여전히 검증되지 않았다. [동결 응답과 엄격 채점](benchmarks/results/board-round21/track-clarification/strict-summary.json) · [원문 20건](benchmarks/results/board-round21/track-clarification/language-summary.json) · [자유 서술과 별도 트랙](benchmarks/experiments/prose-paraphrases/README.md)

### 프로젝트 전환 직후의 원격 브라우저 회귀

`b5cd218`의 Ubuntu CI에서 32개 중 31개가 통과했다. 이전 프로젝트에서 Dashboard로 돌아와 다른 예제를 생성하는 동안 Hunter 버튼이 이전 버전에 대해 활성 상태였고, 그 화면에서 탐색을 시작하려는 순간 새 프로젝트가 선택돼 버튼이 DOM에서 사라졌다. 실제 POST를 지연한 로컬 회귀에서 잘못 활성화된 버튼을 먼저 확인했다. 예제 전환 중 탐색을 막고 화면에서 사용할 버전을 프로젝트와 head ID로 확인했다. 직접 탐색 시 해시와 React 상태를 같은 처리에서 갱신하고 뒤로·앞으로 이동에 대한 해시 구독은 유지했다. 실제 서버로 원래 실패, 저장 후 이동, 새 전환 회귀를 두 해상도에서 세 번씩 실행해 18/18 통과했다. [원격 실패](https://github.com/biabio0503/rulebreaker/actions/runs/47285411600) · [지연 회귀](frontend/tests/e2e/save-navigation.spec.ts)

## 22차 평가 · 같은 실험 조건에서의 원문 대응과 탐색 증거

제품 `6311a5f4632d1283bce12b0be49ef84d4768d533`을 고정했다. Linux와 소스 설치에 대한 검증은 연결된 CI 및 검증서에서 확인할 수 있다. [제품 커밋의 Linux CI](https://github.com/biabio0503/rulebreaker/actions/runs/47288442829)

macOS에서 이 커밋의 소스 ZIP을 별도 디렉터리에 풀어 새 가상환경과 프런트엔드 의존성을 설치했다. 로컬 패키지·Chromium 다운로드 캐시를 재사용했다. Python 380개(9.72초), Vitest 4개, 실제 Chromium 36개(54.1초)가 통과했다. Ubuntu CI에서는 같은 380·4·36개가 통과했고 핵심 코드 분기 1,016/1,174(86.54%)를 확인했다. 두 해상도에서 원인·카드 선택, 자발적 버림과 강제 버림의 실제 결과를 확인했다. 외부 의존성 270건, Python 릴리스 59개·해시 118개·원본 131개, npm 아카이브 205개·원문 참조 328건 및 브라우저·wheel·sdist 배포 고지가 검사를 통과했다. 2026-12-04 취약점 조회에서 제3자 Python 57개와 두 npm 잠금 트리(178개·33개)의 알려진 취약점은 0건이었다. [1280 화면](docs/evidence/round-22/noun-binding-1280.png) · [1440 화면](docs/evidence/round-22/noun-binding-1440.png) · [원격 로그](https://github.com/biabio0503/rulebreaker/actions/runs/47288442829/job/144890727166)

| 평가 | 실측 | 목표 및 판정 |
|---|---|---|
| 규칙 단독 개별 경고·사례 정밀도 | 38/52(73.08%) · 33/38(86.84%) | 각 95% 미달 |
| 규칙 단독 결함 재현·사례 F1 | 33/100 · 47.83% | 90% · 92% 미달. 현 계약 상한 37% · 54.01% |
| 기존 결함 유형 및 정확한 변경 위치 | 2/100 | 기존 정의·분모 유지. 단독 원인 식별 80% 미입증 |
| 정상 오탐·반례 독립 재생 | 0/50 · 52/52 | ≤2% · 100% 충족 |
| 규칙 단독 수정·정상 경로 | 11/100 · 전체 후보 98/115 · 엄격 검증 통과 후보 55/55 | 수정 ≥80%, 전체 보존 100% 미달 |
| 설계 의도 직접 제공 | 시간 의무 30/30에서 독립 판정과 최단 길이 일치 | 해당 속성과 별도 표본에서 확인 |
| 정상 기준 제공 | 최단 반례 128/128, 원인과 변경 위치 일치 72/100, 정상 판본 차이 28/50 | 정상 판본 차이와 취약점 판단 구분 |
| 정상 기준 제공 후 수정 | 92/100, 보호 행동 460/460 | 기준을 제공한 92개 채택 후보에서 확인 |
| 공식 원문 20개 의미 재현 | 8/20(40%), 동작 탐침 884/884 | 원문 성공률 ≥90% 미달 |
| 독립적으로 작성한 자유 서술 | 기존 충분 명세 0/24, 신규 버림 0/8, 별도 자원 문장 2/4에서만 모델 생성 | 문장군별 측정. 두 자원 모델의 도달 상태·행동 40/40일치 |
| 신규 실제 게임 | 봉인 3게임 45사례 실행 0회 | 재현율 80% 미검증. 개발 게이트 미달 |
| 창의성·완성도·기술 난이도 | 3개 각 95점 미검증 | 기존 독립 점수와 과거 채점을 유지 |

[규칙 단독 탐지](benchmarks/results/board-round22/primary/summary.json) · [규칙 단독 수정](benchmarks/results/board-round22/primary/strict-summary.json) · [기준 비교](benchmarks/results/board-round22/reference/summary.json) · [기준 수정](benchmarks/results/board-round22/reference-repair/summary.json) · [시간 의도](benchmarks/results/board-round22/intent-temporal.json) · [원문 채점](benchmarks/results/board-round22/original-language/summary.json) · [독립 명사 감사](benchmarks/results/board-round22/noun-audit/README.md)

독립 심사자는 735,445개 경로를 합치지 않고 열거해 규칙 단독 재현율 상한을 세 번째로 확인했다. 추가 경고를 보내는 대안은 주평가 탐지에서 1건을 더 찾았고, 정확한 경고 비율이 6.41%p 떨어져 제품 반영을 기각했다. 같은 익명 규칙에 서로 다른 설계 의도가 대응할 수 있다는 별도 합성 실험도 재현했다. 기존 데이터·채점기를 유지하는 조건에서 90%를 달성할 수 없다. 추가 입력이나 경고 의미를 사용하는 다른 평가는 범위·분모를 별도 계약으로 정의해야 한다. [상한과 재실행 절차](benchmarks/reports/historical-ceiling.md) · [대안 실험](benchmarks/experiments/board-progress-alternatives/README.md) · [다음 작업 및 재개 조건](GOAL.md)

## V2 첫 독립 측정 · 2026-12-04

V1 재실행은 결함 33/100, 사례 정밀도 33/38, 경고 정밀도 38/52, F1 47.83%, 정상 오탐 0/50, 반례 재생 52/52, 엄격 수정 11/100이었다. 기준 비교에서는 양성 100건과 합법 변형 28건에서 차이가 관측됐다. 기준 제공 엄격 수정 92/100, 정상 보호 경로 460/460. 기준 커밋 Python 회귀는 380 passed. 재현 명령은 [반복 기록](ITERATIONS.md)에 있다.

| 모드 | V2에서 기존 결함 재현 | 기존 결함 수정 | 새 개발 재현 | 새 검증 재현 |
|---|---:|---:|---:|---:|
| A 규칙 단독 | 25/100 | 별도 집계 | 1/4 | 1/3 |
| B 설계 의도 | 21/100 | 5/100 | 4/4 | 3/3 |
| C 정상 기준 | 23/100 | 15/100 | 3/4 | 3/3 |

첫 V2 실행의 기존 정상 오탐은 각 모드 0/50이며 제출한 반례의 독립 재생은 각각 44/44, 30/30, 71/71이다. 기존 A 판별 가능성이 사전 인증된 부분은 25/28, 나머지 중 3건은 인증 판정 미해결이다. 새 표본에서 B 원인 식별은 개발 2/4·검증 1/3, B 수정도 2/4·1/3이다. C는 개발·검증마다 사례 정밀도 3/4이고 수정은 4/4·3/3이다. 새 독립 자유 문장은 한국어·영어 각각 자동 0/2, 확인 후 0/1이다. 독립 평가 담당자가 제품 입력과 판정을 분리했으며, 이 최초 채점기에 대한 추가 교차 검토가 남아 있다. [V2 실행·집계](benchmarks/v2/results)

## 구조화 입력 재개 및 첫 통합 측정 · 2026-12-04

복원 작업 트리에서 Python 490개, Vitest 4개가 통과했다. 이전에는 각각 380개와 4개였다. 후속 커밋과 기존 미커밋 작업에 시험이 추가됐다. 복원 트리의 OpenAPI 생성물이 실제 API와 달랐고 Chromium 첫 실행은 38개 중 26개 통과로 끝났다. 이 실행은 개발 중인 작업 사본에서 이루어져 고정 제품의 브라우저 합격 기록으로 쓰지 않는다.

기준 `ed42483`의 독립 V1 재실행은 단독 재현 33/100, 정밀도 38/52 및 33/38, 정상 오탐 0/50, 독립 재생 52/52, 엄격 수정 11/100, 전체 후보 보호 98/115였다. 공개 신규 V2 7개 결함에서 A는 전체 2/7·사전 판별 가능 2/2, B는 탐지 7/7·원인 6/7·수정 0/7, C는 탐지·수정 7/7이었다. `bb58f63`의 별도 채점에서 B 개발 수정 4/4, B 검증 수정 0/3이다. 기존 150건의 V2 교차평가는 별도 보고하며, 같은 계약에 남은 A 판별 가능성 3건이 미결이다. [고정 계약 및 결과](benchmarks/v2)

공통 모델 변경 후 통합 시점에 Python 511개가 통과했다. 기존 제품에서 비대칭 배치·승패 시험 11개, 검증 조건 오류 위치 시험 6개가 먼저 실패했다. `60de71f`에서 해당 모델과 의미 검증 묶음 32개가 통과했다.

## V2 구조화 평가 02 · 공개 분할 및 중간 배포 검사

- `17eebab` 새 평가의 A 재현은 전체 개발 1/4·검증 1/3, 사전 판별 가능 각 1/1, 확정 정밀도 각 1/1, 정상 오탐 개발 0/3·검증 0/2다. 엄격 수정은 0/7이다. B와 C는 각 모드에서 결함의 엄격 수정·정상 보존 4/4 및 3/3을 기록했다. 독립 평가자는 기존 150건에서 A 정밀도 25/36, 엄격 수정 0/100, 제품 승인 후보 보존 1/2를 확인했다. 두 게임의 제한된 국면이며 최종 게임은 채점하지 않았다.
- `da1bf98` 독립 Chromium은 등록한 빈 프로젝트 작성, 잘못된 입력, 실제 실행, 왕복을 두 크기에서 18/18 통과했다. [고정 분모와 항목별 근거](benchmarks/v2/authoring/RESULTS.md) · [고정 제품의 원본 로그](benchmarks/v2/authoring/results/chromium-da1bf98.log)
- `0f6789e` macOS 임시 소스 트리에 Python과 npm을 잠금 파일 및 캐시에서 오프라인 설치했다. Python 538개 통과, 건너뜀 0개, 핵심 분기 86.75%, Vitest 5개 통과. Ruff·mypy·OpenAPI·ESLint·Prettier·TS·빌드 통과. Chromium의 62개 중 60개 통과, 같은 시나리오가 1280·1440 화면에서 45초 한도에 도달했다. 원본 결과는 `/tmp/rulebreak-0f6789e-KlKcoh/` 아래 각 단계의 로그와 실패 trace에 있다.
- Python 원본 59개 릴리스의 118개 아카이브 해시와 131개 파일, npm 원본 참조 329개, 브라우저의 8개 패키지와 2개 빌드 헬퍼 고지, wheel·sdist 안의 고지를 확인했다. 초기 소스 검사는 등록하지 않은 원본 스크린샷 네 장과 검사 형식에 없는 ZIP 접두사를 보고했다. 원본 경로를 등록하고 CI와 같은 `git archive --format=zip`으로 재실행했다. `893857d` 바이트 대조 지적 0건, ZIP SHA-256 `4434c61b986b8ea8831d0c2d2aa1b0489d9da6f5e0c2a27db2d88dcf8ec561bf`. 최종 릴리스 판정은 보류 상태다.

## 2026-12-04 · 분석 중심 오프라인 제품으로 범위 전환

소유자가 프로젝트·보드게임 예제, 폼/YAML·규칙서, DSL 검증·시뮬레이션, 세 분석 모드, 원인·의존성 그래프와 반례 재생, 판본·보고서를 현행 제품으로 지정했다. 자연어·초안·LLM·Ollama·자동 수정 생성·순위화·패치·수정 보존·Patch Lab은 제외한다. 이 항목은 범위 변경 이력이다. 제품 통합 시험을 수행한 기록은 해당 판본·명령·결과와 함께 별도로 추가한다.

기존 V1/V2 결과, 잘못된 가설과 수정 내역, 봉인 및 BLOCKED 증명은 각각 원래 데이터와 계약에 귀속한다. 360a671에서 신규 공개 A는 판별 가능 2/2, 전체 2/7, 정상 오탐 0/5였다. B·C는 각각 공개 개발 4/4, 검증 3/3을 재현했다. 이 결과와 기존 150건의 별도 분모를 후속 성능 연구의 기준으로 보존한다. 새 제품 범위 선정으로 점수를 바꾸거나 최종 게임 통과를 선언하지 않는다. [기존 공개 결과](benchmarks/v2/results/structured-integrated-7e1d7d3/README.md) · [최근 독립 재측정](benchmarks/v2/results/structured-replication-360a671/README.md) · [현행 목표](GOAL_V2.md)

<a id="product-scope-20261204"></a>

## 제품 범위 전환 검증 · 2026-12-04

기준은 `fe17647` 이후의 제품 범위 변경 작업 트리다. 기본 API에서 일곱 과거 초안·패치 POST를 분리하고 과거 평가 팩터리에서 보존했다. SQLite의 기존 판본·작업·JSON/Markdown 보고서를 재개한 검사와 세 분석 모드, 입력·파일 왕복·수동 편집 후 재분석, 기존 `patch_allowlist` 보존을 실행했다.

- `.venv/bin/pytest -q --ignore=tests/test_semantic_independent_causes.py`는 588개 통과, 건너뜀 0개, 기존 외부 라이브러리 폐기 경고 1개. 미추적 독립 원인 실험 1개는 전환 전 미완성 테스트이며 그 옵션을 새로 구현하지 않아 제외했다. [원본](docs/evidence/scope-transition/pytest.log.gz)
- `npm test --prefix frontend -- --run`은 5개 통과. `npm run e2e --prefix frontend`는 1280·1440 Chromium 전체 66개 통과, 건너뜀 0개. 실제 커넥트 포 반례 재생과 직접 수정 후 재검사, YAML/폼 왕복, 보고서, 판본 복원, 옛 데이터 보존을 포함한다. [단위 원본](docs/evidence/scope-transition/vitest.log.gz) · [브라우저 원본](docs/evidence/scope-transition/chromium.log.gz)
- TypeScript, ESLint, Prettier, OpenAPI 재생성 대조, mypy, Ruff, 오프라인 잠금 파일과 의존성 목록 검사가 통과했다. Ruff에는 동일한 기존 미추적 실험 파일 제외를 적용했다. Python 원본 59개 릴리스의 118개 해시와 131개 고지, npm 원본 206개 아카이브를 대조했다.
- `uv sync --locked --offline --no-dev`로 생성한 별도 macOS 설치에서 제품 앱의 보건·분석 스키마가 열리고 `httpx`와 자연어 초안 경로가 없음을 확인했다. 역사 재현용 `create_legacy_app()`에는 기존 API가 남아 있다. 이번 전환은 탐지 성능 개선으로 계산하지 않는다.

<a id="authoring-20261204"></a>
## 구조화 작성·YAML·공통 모델 기능 검증 · 2026-12-04

기준은 `codex/dev`의 `0d4dc36`이다. 같은 작업 트리의 Python 3.11과 Node 24, 로컬 FastAPI·SQLite 및 Chromium을 사용했다. 검증 대상을 빈 폼에서 작성한 님 한 더미의 마지막 두 돌, 체스 승격 국면, 공개 예제 및 입력 경계로 한정했다. 역사적 성능 벤치마크와 봉인된 게임은 별도 단계에 속한다.

| 검증 | 실행 및 결과 |
|---|---|
| 백엔드 전체 제품 회귀 | `.venv/bin/pytest -q --ignore=tests/test_semantic_independent_causes.py --cov=rulebreak --cov-branch --cov-report=json:coverage.json` → 603 통과, 0 실패, 0 건너뜀. 잘못된 타입·참조 위치, 컴파일·저장·시뮬레이션·의도 위반 재생 포함. Starlette 테스트 클라이언트의 기존 사용 중단 경고 1건. 핵심 분기 2,161/2,458(87.92%)로 85% 기준 통과. [분기별 결과](docs/evidence/authoring-completion/core-coverage.log.gz) [원본](docs/evidence/authoring-completion/pytest.log.gz) |
| 기존 미추적 파일 | `.venv/bin/pytest -q tests/test_semantic_independent_causes.py` → 1 실패. `verify_semantic`에 `independent_invariant_causes`가 구현되지 않았다. SHA-256 `bfbbb955a35b05e82b5e7f862f9962257f6eb0106cd0c8a3fc3165692879f577`. [원본](docs/evidence/authoring-completion/untracked-test.log.gz) |
| 프런트엔드 단위 회귀 | frontend에서 `npm test -- --run` → 11 통과, 0 실패. 중복 효과를 삭제한 행의 주석, 명시적 기본값, YAML 구분 문자, 규칙서 기한·횟수·설계 근거를 검사했다. [원본](docs/evidence/authoring-completion/vitest.log.gz) |
| 파일·타입 왕복 | `.venv/bin/python scripts/check_form_roundtrip.py` → 기본 제공 4개 예제 × ID 수정·구조 수정 2종, 8/8에서 실행 해시와 전체 타입 모델이 일치했다. 브라우저의 TypeScript 함수가 생성한 YAML을 Python 컴파일러로 읽고 원래 입력 모델 전체와 대조했다. JSON 스칼라 타입, 구성 요소와 설명·표시 이름까지 비교했으며, 별도로 실행 해시도 확인했다. [해시](docs/evidence/authoring-completion/roundtrip.json) |
| 전체 브라우저 회귀 | frontend에서 `npm run e2e` → 1280×800 및 1440×900에서 각각 39개, 총 78 통과, 0 실패, 0 건너뜀. 파일 가져오기 후 이전 문서로 실행 취소가 넘어가지 않는지, 이모지 뒤 정확한 오류값이 선택되는지, 폼에서 만든 실제 게임의 전이·화면 승패·왕복·반례를 확인했다. [원본](docs/evidence/authoring-completion/chromium.log.gz) |
| 프로덕션 번들 | frontend에서 `npm run build` 후 `RULEBREAK_API_PORT=8018 npm run preview -- --port 5173`, 임시 SQLite를 사용하는 별도 로컬 API와 연결했다. Playwright의 local-editor, authoring-input, structured-nim을 이 주소에서 실행해 4/4 통과했다. 님 시나리오는 외부 호스트 요청을 차단하고 그 수가 0인지 검사했다. [브라우저 결과](docs/evidence/authoring-completion/production-preview.log.gz) · [빌드](docs/evidence/authoring-completion/build.log.gz) |
| 정적 검사·배포 고지 | Ruff 검사·포맷(기존 미추적 파일 제외), mypy backend, frontend의 api:check·typecheck·lint·format:check 통과. OSS 목록 272건 일치. npm 잠금 위치 213개, 원본 아카이브 207개와 고지 파일 210개 확인. 브라우저 배포물의 모듈 고지 9개와 빌드 헬퍼 고지 2세트 확인. Python 원본 59개 릴리스·118개 해시·131개 고지 대조 통과. 오프라인으로 빌드한 wheel과 sdist 모두 MIT 메타데이터와 선언된 고지가 일치했다. [npm 원본 대조](docs/evidence/authoring-completion/npm-licenses.log.gz) |

폼 수정 전 재현한 조건 소실, 기존 복합 식을 열 때의 초기화, 소유자·횟수·면제 및 정수 경계 실패를 보존했다. 수정 후 관련 브라우저 회귀 20개가 통과했다. 첫 전체 실행에서는 플레이어 대상과 일반 매개변수의 입력 라벨이 겹쳐 custom-project가 두 화면 크기에서 실패했다. 입력 라벨을 수정한 뒤 전체 78개를 다시 실행했다. [최초 폼 실패](docs/evidence/authoring-completion/forms-red.log.gz) · [추가 실패](docs/evidence/authoring-completion/forms-extended-red.log.gz) · [정수 경계](docs/evidence/authoring-completion/forms-numeric-red.log.gz) · [폼 회귀](docs/evidence/authoring-completion/forms-integrated.log.gz) · [라벨 수정 전 전체 실행](docs/evidence/authoring-completion/chromium-before-label-fix.log.gz)

독립 코드 검토로 오류 열의 UTF-16 오차, 같은 효과의 주석 식별, 문서 간 실행 취소 문제를 재현하고 수정했다. 현재 소스의 원격 CI 및 Linux 브라우저는 이번 검증에 포함되지 않았다.

독립 재검산에서 실행 해시가 게임 메타데이터를 제외한다는 점을 확인하고, 원래 입력의 전체 모델 비교를 추가했다. 이 과정에서 PyYAML 직렬화가 구성 요소 안의 U+0085를 공백으로 바꾸는 사례를 재현했다. 해당 문자열의 표기 방식을 수정한 뒤 양쪽 입력 경로와 8개 왕복 결과를 다시 확인했다. [수정 전 API 실패](docs/evidence/authoring-completion/unicode-render-before.log.gz)

<a id="parallel-preparation"></a>
## 3·4단계 병렬 개발 기준점 · 2026-12-04

2단계 제품 `c22e5a2`와 당시 미추적 테스트를 포함해 먼저 전체 회귀를 실행했다. 이후 사용자 파일만 `4552b14`에 커밋했다. 공통 기준 `parallel-base-v1`은 이 이력에 계약 문서·스키마·샘플·계약 검사를 추가한 준비본이다. macOS, Python 3.11.18, Node 24.22.0, npm 11.19.1 및 저장소 잠금 환경에서 검증했다. 테스트 로그는 로컬 절대 경로를 치환해 보관했다. [실행 로그](docs/evidence/parallel-preparation/checks.log.gz)

| 검사 | 관측 결과 |
|---|---|
| 기존 작업 전체 pytest | 603 통과·1 실패·건너뜀 0. 사용자 테스트의 `independent_invariant_causes` 미지원 TypeError 재현. 저장된 파일의 SHA-256은 직전 평가 기록과 일치한다. |
| 준비본 전체 pytest, 핵심 분기 | 610 통과·같은 1 실패·건너뜀 0, exit 1. 핵심 분기 2161/2458 (87.92%), 분기 기준 통과. 의존성의 기존 사용 중단 경고 1건. |
| 공통 계약 | Python 7/7, Vitest 6/6. 5개 결과를 실제 analyze로 다시 생성하고 원본과 대조했다. 반례 4개에 대해 완전 witness·영수증의 재생, 순환·도달 불가능 인증서 변조 거부, 양쪽 판본의 수별 Simulator 이벤트와 부분 탐색 판정을 확인했다. |
| 전체 프런트·작성 | Vitest 17/17. Chromium 1280×800, 1440×900에서 총 78/78. 4개 예제 8개 폼 왕복 통과. Vite 프로덕션 빌드 성공, 기존 청크 크기 안내 출력. |
| 정적 검사 | OpenAPI 생성물 대조, TypeScript, ESLint, Prettier, mypy, Ruff lint 통과. Ruff 전체 포맷은 보존한 테스트 파일 1개에서 exit 1. 의존성 목록·고지 272건 일치. |

테스트와 Ruff에서 제외 경로를 추가하지 않았다. 현재 기준의 전체 품질 게이트에는 위 두 실패가 남는다. 범위는 병렬 개발 준비이며 새 탐지·설명 기능, 원격 CI·릴리스 및 봉인 성능 평가는 수행하지 않았다. [통합 재현 명령](docs/parallel/INTEGRATION.md)

<a id="stage5-integration"></a>

## 5단계 · 실제 탐지 결과와 설명·재생 통합 · 2026-12-04

고정 제품 `f3e88cf7096bc3bf4ef8edeaada648dcb6e2f4db`. 탐지 우선 병합 후 엔진·계약 82+7개를 확인하고 설명 브랜치를 병합했다. 초기 소비자는 이전 analyze 응답만 읽고 위반 단계를 내보내지 않았다. result 응답·증거 해시에 연결하고, 상태 변화 없는 선행 행동과 역할·효과를 실제 재생기와 보고서에서 검증했다. 폼, YAML, 독립 의도와 판본 이름 정렬 경로를 함께 점검했다.

- 기본 전체 브라우저 중간 회귀 136/136. 미선언 행동의 권한 작성·재생 사례까지 포함한 고정 트리의 오프라인 최종 회귀 138/138. 작은 규칙 20종 각각의 새 응답, 보관된 구형 영수증, 변조 거부, 조건이 없는 판본의 미확정, 0수·유한·그래프 반례 및 취소·한도 상태를 각 검사의 범위에 맞게 대조했다.
- Python 685/685, 핵심 분기 2,253/2,566, Vitest 35/35, 작성 왕복 8/8, 정적 검사·빌드와 배포물 고지 통과. 캐시 기반 신규 설치와 설치된 wheel의 SQLite 재개·재생 통과. 기존 실패였던 독립 원인 회귀와 Ruff 포맷도 통과했다.
- 공개 V2 개발 분할 21건에서 규칙 단독·설계 의도·정상 기준의 재현율은 각각 1/4·4/4·4/4, 정밀도는 1/1·4/4·4/4였다. 원인 식별은 0/4·4/4·4/4, 채점 대상 주장 재생은 1/1·7/7·7/7이었다. 정상 오탐은 모드별 0/3이고 설계 의도의 미확정 1건을 분모에 유지했다. 별도의 20종 기능 입력에서 결과 API·영수증 재생 중앙값은 2.756·2.548 ms였다.

새로운 게임의 일반화는 미측정이다. 수치에 맞추어 알고리즘이나 평가 기준을 변경하지 않았다. [전체 검증 기록·실패 수정·재현 명령·원시 자료](docs/evidence/stage5-integration/README.md)

<a id="functional-audit-baseline"></a>

## 최적화 전 기능 감사 · 2026-12-04

`c11a04d`에서 시작해 `ce93dcc`의 엔진 및 `93f8205`의 브라우저를 검증했고, `35d8005`에서 기존 예제 벤치마크 명령을 복구했다. [기능 감사](docs/audit/FUNCTIONAL_TEST_REPORT.md)

| 검사 | 관측 |
|---|---|
| 회귀 및 실행 범위 | Python 808/808, 핵심 분기 2,271/2,586 (87.82%), Vitest 36/36, Chromium 142/142, UI–YAML 왕복 8/8. 별도 V2 채점 회귀 3/3. |
| 독립 결함 검사 | 20종 × 5조건. 증인 42/42, 프레임 98/98, 목표 위반 42/42, 설명의 구조화된 관측 100/100. 목표 경고의 직접 원인 교집합 30/40. |
| 보드게임 및 설치 | UNO·로스트 시티 공식 국면과 공개 보드·체스·체커·님 대조. 새 캐시 기반 설치 후 실제 SQLite를 재개해 반례 재생. 외부 연결 시도 0개. |
| 공개 최적화 전 측정 | 132사례에 516회 예측. V2 결과 패킷 동등 396/396회. 증인 476/476, 전후 프레임 2,260/2,260. 확정 설명 일치 235/235, 지정 결함 경고 104/235. |
| V2 신규 공개 패널 | 체스·체커 7개 결함 중 재현 A 2/7, B 7/7, C 7/7. 검증 분할의 교차 패널에서는 A 3/20, B 4/20, C 7/20. |
| 역사 비교군 | 폐기 후보 전용 테스트는 현재 기본 엔진에서 1통과·2예상 실패. 보존한 실험 후보에 재적용하면 3/3 통과. |

과거 V1 결함 100개에 대한 상한은 37개다. 위 결과는 공개 개발·검증 표본에서 측정했다. 독립 미사용 게임 일반화는 미측정이다. [수치·공개 원시 예측·재현 명령](benchmarks/reports/pre-optimization-baseline.md) · [미탐·오경고·개선 계획](docs/audit/OPTIMIZATION_BACKLOG.md)

## 공개 실패 분석 및 독립 재검산 · 2026-12-04

기준 `7933f67`, 브랜치 `codex/dev`, 측정 대상 backend 트리 `63c8ba0ccbd0ee603ff74c030407211148f51388`. 공개 개발·검증 여섯 캡처로 V1 120회와 V2 396회를 검사했다. V2 235/235 확정 경고가 제공된 의무를 위반했다. 고정 표적 점수는 104/235다. 불일치 131건 중 81건은 제출한 종점에서 표적이 거짓이었고, 50건은 후보에서만 참이었다. 후자의 34건은 표적과 출력 사이의 직접 의미 연결을 보였고 16건은 직접 연결을 확정할 근거가 부족했다. [독립 판정과 근거](docs/optimization/FAILURE_ANALYSIS.md) · [분할별 점수·시간·RSS](docs/optimization/BASELINE.md)

- V1 미탐 48건에서 깊이 8까지 합법 경로 215,366개를 무병합 열거했다. V2 미탐을 낸 후보 85개에서 14,855상태와 185,321개 선택을 독립 대조했다. 대체 경로가 수락된 미탐은 3개 평가 행, 고유 입력 2개였다. [미탐 대장](docs/optimization/evidence/misses.jsonl)
- 재현 명령 `.venv/bin/python -B docs/optimization/evidence/verify.py` 종료 코드 0. 예측 516, V2 설명 일치 235, 표적 적중 경고 104, 증인 실행 476, 프레임 일치 2,260. 재검산 코드의 Ruff 검사·포맷과 보고서 6개의 상대 링크 확인 통과. [재검산 코드](docs/optimization/evidence/verify.py)
- 이 단계의 변경은 진단 문서·평가 측 증거·재검산 도구다. 제품 성능 개선량과 미사용 게임 일반화는 미측정이다. [정밀도](docs/optimization/PRECISION_BACKLOG.md) · [재현율](docs/optimization/RECALL_BACKLOG.md) · [설명](docs/optimization/EXPLANATION_BACKLOG.md) · [탐색](docs/optimization/SEARCH_BACKLOG.md)

## 정밀도 개선과 공개 재측정 · 2026-12-04

시작 커밋 `491e931`. 독립 바인딩 실험에서 A·B 각각 4TP·4FP·4FN·4TN이 8TP·0FP·0FN·8TN으로 개선됐다. 판본의 권한·종료에서 증인을 경로 방문 순서에 의존해 접는 시안과 호환되지 않는 필수 상태를 부분 복원해 접는 시안을 기각했다. 공개 개발·검증 V1 120회, V2 396회를 다시 수집·채점했다. V2 확정 의무 위반 235/235, 표적 적중 경고 104/235, 모드별 정상 오탐 0/45. 476개 증인 전체가 기존 제출과 같았고 독립 재생됐다. C 입력 교환 115건과 시작 접두부 136개를 독립 확인했다. Python 826/826, Vitest 37/37, 최종 오프라인 Chromium 142/142. [모드별 정밀도·재현율·실행 시간과 한계](docs/optimization/PRECISION_RESULT.md) · [원시 결과와 지문](docs/evidence/precision-result/) · [보완 전 시안](docs/evidence/precision-projection-trial/)


## 복합 불변식과 판본별 복귀 경로 · 2026-12-04

시작 `3b795e1`, 최종 제품 소스 SHA-256 `b25c390bda7402db16d7970d177beac51d2f6d310d4af8693d894a4ae92edc48`. 두 미탐을 축소한 첫 회귀 2건이 기존 구현에서 실패했다. 첫 개발 캡처에서 교차 A·C가 각각 한 사례를 회수했고 C의 보조 권한 증거가 4개 늘었다. 주체·허용 방향별 복귀 증거 선택 후 C 추가는 2개가 됐다. 편집기의 최초 위반 단계와 선언 도메인에 따른 조기 종료를 별도 실패 회귀로 확인해 수정했다. [개발 반복 원본](docs/evidence/recall-trial/) · [도입 전후 검사](docs/evidence/recall-result/checks/)

동결된 공개 예측 516개를 별도 실행기로 재채점했다. V2 사전 인증은 26/27 → 27/27, 전체 양성은 A 26→27/87, B 27/87, C 31→32/87이다. 추가된 세 증인 중 두 개가 등록 표적을 재현했다. 확정 의무 위반 238/238, 전후 프레임 2,341/2,341, 정상 오탐 모드별 0/45. 검증 분할 전체 23개 양성에서는 전후 A 4, B 7, C 10개가 적중했다. V1 공개는 32→33/80이다. Python 832/832, 고정 채점기 3/3, Vitest 37/37, 폼 왕복 8/8, 최종 제품 오프라인 Chromium 142/142(3.8분), 새 오프라인 설치·재시작·반례 재생을 확인했다. [전체 결과와 남은 한계](docs/optimization/RECALL_RESULT.md) · [검토자 독립 검산](docs/evidence/recall-result/independent-review.json)

## 원인 규칙·발생 조건·행동열 재검증 · 2026-12-04

시작 `aabf566`. 최초 실패 테스트 7건, 선행 상태·동반 변화 보완 3건, 조건부 효과·권한·가중치 보완 3건을 재현해 수정했다. 전체 회귀에서 발견된 v1 증거 호환 문제를 고친 뒤 이전 공개 영수증 479개가 모두 재생됐다. 공개 예측 516회를 새로 수집했다. V2 완전 탐지 86개 사례×모드 중 엄격 원인 적중은 32 → 44, 전체 양성×모드는 44/261이다. 고유 결함 중 한 모드 이상 원인 적중은 25/87 → 36/87이다. C의 동일 수순 치환은 348/348집합이 독립 실행에서 종점을 복원했다. A/B의 원인 추정에는 42개 정확 집합 실패가 남았다. [전후 측정·제약·공개 사례](docs/optimization/EXPLANATION_RESULT.md)

확정 238건에서 화면·보고서의 발생 조건 종합 일치는 186 → 238, 표적 종점 156건, 고정 필드 연결까지 적중한 경고 106건이다. 모든 479개 증인과 2,341개 프레임이 독립 재생됐다. 단일 행동 삭제 889개가 모두 실패했고, 복수 삭제를 허용하면 보조 증인 한 개가 20수에서 9수로 줄었다. 제품 보상쌍 5/5의 최소화도 독립 검증했다. Python 846/846, Vitest 44/44, 오프라인 Chromium 144/144. [사례·수별 판정](docs/evidence/explanation-result/public-after.jsonl.gz) · [회귀·실행 로그](docs/evidence/explanation-result/checks/)

## 동일 예산의 정확 상태 탐색 · 2026-12-05

시작 `66ea8a6`. V2 공개 132사례×세 모드에서 전후 51,491상태·636,434전이, 중복 40,388/91,483, 깊이 최대 24, 시간 초과와 상태 한도 도달 각 0/396이었다. 처음에는 상태의 불변 행을 공유했고, 이어서 주체별 스냅숏·종료 판정 재사용과 BFS 큐 중복 제거를 적용했다. 두 번째 시안에서 측정된 V1 평균 증가를 조사해 단발 스냅숏 복사와 빈 매개변수 검사를 줄인 최종본으로 공개 516건을 다시 수집했다. V2 평균 116.30 → 111.64ms, 중앙값 103.94 → 102.23ms, P95 179.51 → 157.96ms, 최대 RSS 43.77 → 42.91MiB다. [단계별 근거·결함 발견 비용](docs/optimization/SEARCH_RESULT.md) · [측정 집계](docs/evidence/search-result/metrics.json)

독립 폐쇄·무병합 유한 경로와 전체 패킷을 대조했다. 후보 물리 상태만으로 합치면 누락되는 관측 40건을 유지했다. 등록 표적 A/B/C 27/87·27/87·32/87, 엄격 원인 44/86, 확정 발생 조건 238/238, V1 표적 33/80이 일치했다. 추가 창고 게임에서 11개 규칙 변형×양성·정상·승인 예외×세 모드 99건이 모두 통과했다. Python 847/847, 채점기 3/3, 핵심 분기 87.97%, Vitest 44/44, Chromium 144/144다. [원인·설명 검산](docs/evidence/search-result/checks/explanations.json) · [일반화 검사](docs/evidence/search-result/checks/generalization-after.json) · [회귀 로그](docs/evidence/search-result/checks/)

## 2026-12-05 최종 통합 평가

동결 제품 a4ac8d7의 전체 공개 V2에서 확정 반례와 화면·Markdown 설명은 각각 300/300이었다. 등록 양성 재현은 A/B/C에서 28/107, 28/107, 38/107이었다. 신규 3게임은 개발·검증 게이트 미달로 미측정이다. 기존 기능 20개, 실제 재생, 외부 IP 연결을 차단한 프로세스에서의 브라우저 회귀, 잠금 의존성 설치와 고지를 검사했다. [모드별 기준 대비 변화량과 분할](docs/optimization/FINAL_PUBLIC_RESULTS.md) · [평가와 제출 절차](docs/optimization/FINAL_EVALUATION.md)

## 같은 탐색 예산의 공개 미탐 진단 · 2026-12-05

제출 `7a8c6d6`과 수정 `0565dbd`를 동일한 공개 입력과 동결 러너로 비교했다. 공개 주평가 재현율은 전후 모두 V1 34/100, V2 A·B 28/107, C 38/107이었다. 표적 귀속 경고와 정상 오탐 수도 같았다. 커넥트 포 B의 세 번째 착수 거부는 완료 후 의무의 범위 밖이었다. 기존 공동배송은 0.5초에서 0/4 → 4/4, 별도 파생 입력 세 종류는 공식 V2 예산에서 네 번 모두 0/3 → 3/3이었다. 정상 대조군의 오탐은 전후 0/4였다. 비초기 상태로의 권한 왕복을 보존하는 별도 후보는 공개 개발 예측 270개가 동일해 제외했다. [범위·반복 비용·미규명 사례·재현 명령](docs/optimization/PUBLIC_RECALL_EXPERIMENT.md) · [공개 비교](docs/evidence/public-recall/final-change.json) · [부하 시험 판정](docs/evidence/public-recall/dispatch/rows.json)

## 공개 V1 최종 분할의 미탐 세 건 · 2026-12-05

과거 규칙 단독 제품의 실측은 1/20이었다. 정상판과 등록 조건을 사용하는 역사 평가자의 상한 4/20을 재현하고, 차이 세 건에서 5수 최소 수순을 복원했다. 직전 결과 `d3d197b` 제품은 세 수순 모두를 탐색하고도 정산 전의 불변식 경고나 첫 교착만 제출했다. `92a1eb4`에서 공개 668개 예측을 다시 수집했다. V1 주평가 34/100 → 37/100, 신규 3·손실 0, 정상 오탐 0/50이다. 경고 정밀도는 39/52 → 42/59로 떨어졌다. 보존 회귀 32건과 공개 V2 486건의 탐지 판정은 같았다. [세 사례의 행동·판정·재현 명령](docs/optimization/V1_THREE_REPLAY.md) · [전후 원시 결과 비교](docs/evidence/v1-three/final-change.json) · [공개 V2 의무와 사례별 검산](docs/evidence/v1-three/audit.json)

## 공개 V2 개발 미탐과 권한 반례 선택 · 2026-12-05

공개 양성 107개 중 A와 B가 함께 적중한 것은 19개, C만 적중한 것은 29개, 셋 모두 놓친 것은 41개였다. 개발 8사례·24회에서 54개 접두부와 행동을 실제 BFS가 시도한 것을 확인했다. 기존 개발 6게임의 124개 미탐 사례×모드에서 독립 검사가 수락 가능한 추가 종점을 찾지 못했다. 등록 수순을 복원한 후보의 신규·손실·정상 오탐 증가는 각각 0이고, 표적 귀속 확정 경고는 116/300 → 116/311이었다. 기준·후보 각각의 668건 판정 반복 일치. 채택 조건과 기존 게이트 모두 미달이다. [공식 결과와 보강 입력의 별도 측정](docs/optimization/V2_PUBLIC_MISSES.md) · [사례 ID와 새 경고 직접 재채점](docs/evidence/v2-public/modes.json) · [개발 독립 감사](docs/evidence/v2-public/oracle/results.json)

## 공개 C 상태 결과를 자동으로 보여주는 실험 · 2026-12-05

`7a8c6d6`을 재실행해 제출 당시의 공개 668건을 재현했다. 기준 `92a1eb4` 대비 후보 `7011a80`의 원형 계약 예측·채점도 각각 668/668개 동일했다. 수동 입력 확대의 두 손실은 오델로 종료·UNO 권한 경고를 상태 경고의 종속 증거로 접는 단계에서 발생했다. 명시 경고를 보존한 임시 확대 실험은 52/60, 정상 오탐 0/30, 원형 확정 증거 118/118 보존이었다.

개발 C 97사례에서 선택한 집중 방식과 단순 전체 필드 방식을 동결한 뒤 공개 C 162사례를 두 번 실행했다. 공식 적중은 모두 38/107, 정상 오탐은 0/55였다. 별도 결과 재현은 단순 98/107·848항목, 집중 99/107·764항목이었다. 원형의 의도 확인 경고까지 사후 귀속한 기준 93/107에서의 순증은 5건·6건이었다. 개발 밖에서는 양쪽 모두 37/43이었다. 선택 목록 순위·재생·한도를 포함한 독립 채점행이 반복에서 486/486개 일치했다. 신규 게임 3종은 봉인 상태다. [공식·추가 관측·정상 변형·비용·재현 명령](docs/optimization/C_STATE_OBSERVATIONS.md)

## C 모드의 실제 마감과 고정 전이 상한 · 2026-12-05

`5bad20a`와 `3887749`를 원래 24수 합성 입력으로 교차 실행했다. 실제 10ms에서는 명시/집중 적중이 기준 190/184회, 수정 191/190회(각 192회)였다. 8ms에서는 148/25회에서 159/157회가 됐다. 별도 계측 128쌍에서 기준 집중의 8ms 실패는 370번째 시도 전 85회, 발견 후 보관 직전 21회였다. 완료 작업량 369·370·371·384회에서는 모드와 판본별 주 결과가 모두 같았다.

같은 공개 입력에서 공식 예측·채점 668/668, 추가 관측 3방식의 예측·채점 486/486이 각각 일치했다. 집중 재현 99/107, 개발 밖 37/43, 정상 27/55의 추가 162항목, 공식 C 정상 오탐 0/55였다. 집중 시간 중앙값은 114.5→115.9ms, P95는 253.0→298.5ms였다. 신규 게임 3종은 미개봉이다. [판본·재현법·판정](docs/optimization/C_STATE_DEADLINE.md) · [시간 계측과 공개 C 대조](docs/evidence/c-deadline/comparison.json) · [공식 전후 대조](docs/evidence/c-deadline/official-change.json)

## 제출 통합 · 2026-12-05

제품은 `3887749`, 측정 원본은 바로 다음 커밋 `450668d`에 있다. 공식 C 탐지 38/107·정상 오탐 0/55, 집중 관측을 포함한 결과 재현 99/107·개발 분할 밖 37/43이다. 기존 V2 게이트는 미달이며 봉인된 신규 게임의 일반화 성능은 미측정이다. 공개 집중 모드 P95는 253.0ms에서 298.5ms로 늘었다. 배포를 위해 마감 측정 로그 세 개에서 로컬 절대경로 접두어를 제거했다. 원본 로그는 `450668d`에 보존했다. [마감과 비용](docs/optimization/C_STATE_DEADLINE.md) · [게이트별 판정](docs/evidence/final-evaluation/gates.json) · [현재 판본 재현 절차](README.md)

## 2026-12-05 추론 평가 사전등록

E0의 506회는 `ceb8405`의 기존 실측이다. 이번에는 기준선 manifest의 캡처 파일 35개와 평가·잠금 파일 21개의 SHA-256을 대조하고 고정 V2 채점기 자체 테스트 3개를 실행했다. 신규 합성 자료·판정 기준의 동결은 [평가 계약](docs/optimization/2026-12-05/INFERENCE_BENCHMARK.md)과 [검사 기록](docs/optimization/2026-12-05/logs/initialization.md)에 있다. E1/E2 제품 예측·채점, 성능 개선 및 봉인 평가는 미실행이다. [성능 이력](docs/optimization/2026-12-05/PERFORMANCE_HISTORY.md)

## 2026-12-05 CAUSE-01

공개 506회에서 규칙 단독 2/28→12/28, 설계 의도 10/28→16/28, V1 3/42 보존. 확정 재생 154/154와 위험 포함 엄격 재생 164/164를 유지했다. 최초의 전수 슬라이스는 개발 원인 적중 7/43→2/43으로 기각했다. 고정 후보 `8a7ac87`, 원시 실행·채점 및 비용 한계는 [실험 결과](docs/optimization/2026-12-05/experiments/CAUSE-01/RESULTS.md)에 기록했다.
## 2026-12-05 · Phase 3 커버리지 독립 실행

제품 `b2bd696`의 의무 상태와 동적 계수는 새 전수표 12/12, 기존 합성 개발·검증 16/16에서 일치했다. 기존 비용 외 예측 필드 및 공식 채점 506/506이 기준선과 일치했다. 병렬 개발 중 비용 짝비교는 B 27쌍에서 중앙값 +10.57ms였다. [실패 재현·수정·회귀와 원시 결과](docs/optimization/2026-12-05/experiments/COVERAGE-03/RESULTS.md)

## 2026-12-05 Phase 1–3 고정 제품 통합 평가

세 독립 채택판과 순차 통합 커밋을 대조했다. 같은 호스트의 기준선, Phase 1+2, 최초 전체 후보와 최종 제품에서 E0를 각각 506회 다시 실행했다. 최종판 `b307b88`은 정상 확정 오탐 0/170, 원시 재생 164/164, 정확 원인 31/98을 기록했다. 원래 E1의 추론 추가 적중은 0개, 별도 보충 시험은 4/4, 고정 커버리지 의무는 16/16이었다. 공식 B 게이트를 보류하고 세 신규 게임을 봉인했다. [원시 예측·채점](docs/optimization/2026-12-05/integration/phase1-3/final/) · [비교 조건과 비용](docs/optimization/2026-12-05/integration/phase1-3/PERFORMANCE_COMPARISON.md) · [공식 게이트](docs/optimization/2026-12-05/integration/phase1-3/INTEGRATION_DECISION.md)

## 2026-12-05 · Phase 7 통합판 재평가

기준선 `885dd6f`, 첫 후보 `38fb9d3`, 최종 제품 `4bbfde0`를 고정 예산에서 비교했다. 최종 공개 E0 506회 두 번을 실행해 각 탐지 98/336, 경고 정밀도 111/154, 정확 원인 31/98, 정상 확정 오탐 0/170, 엄격 재생 164/164를 확인했다. 신규 경계 회귀는 기준선 3/10에서 최종 10/10으로 개선됐다. 타임아웃 0/506, 불완전 탐색 31/506이었다. E1·E2와 자원·그래프·원인 채점을 재실행했고, 다른 순서로 측정한 공개 개발 81쌍의 시간 차이 중앙값은 −0.10ms였다. [정확성·비용과 한계](docs/optimization/2026-12-05/phase7/REPORT.md) · [계측 원자료](docs/optimization/2026-12-05/phase7/measurement-summary.json) · [재현](docs/optimization/2026-12-05/phase7/REPRODUCE.md)

## 2026-12-05 · Phase 8 통합 평가 및 재개선

개발 결과 동결 `8a8e5d3`, 참조 문서 정정 후 제품 `4dd5ba2`. 개발 284행에서 넓은 정수 원인 분석과 간선 관측 재사용을 각각 평가했다. 한 건의 개발 원인 적중을 늘린 보존식 상수 우선 시안은 독립 대조의 오귀속으로 기각했다. 19조건 × 3회에서 통합과 단독 기능의 실행 비용·의존성을 비교했다. E1 원래 벤치마크의 대칭 순증은 0개였고, 자원 보충은 분할별 8/9개 표적과 정상 경고 1/11이었다. E2의 승인 계약 채택으로 0/8→7/8을 탐지하고 19/19개 보호 수순을 유지했다.

공개 E0 두 실행에서 추적 가능한 확정 증인 154/154, 잠재 포함 원시 독립 재생 164/164, 확정 발생 설명 88/88. 교차 개발/검증 B 탐지는 16/60 및 4/20으로 미달. 신규 실제 게임은 봉인 상태다. 독립 품질 검사의 Python 967/967, 핵심 분기 87.68%, Vitest 46/46, Chromium 152/152가 통과했다. 참조 문서의 브라우저 모듈 수를 정정하고 최종 후보에서 배포물을 다시 검증했다. [분할·수치·한계·재현](docs/optimization/2026-12-05/phase8/FINAL_EVALUATION.md) · [제거 실험](docs/optimization/2026-12-05/phase8/ABLATION_REPORT.md) · [기능별 독립 채점](docs/optimization/2026-12-05/phase8/inference/RESULTS.md) · [품질 원시 기록](docs/optimization/2026-12-05/phase8/quality/REPORT.md)

## 2026-12-05 · Phase 9 독립 행사 평가

25개 계열에 정상 경로 50개와 결함 판본 보호 수순 72개를 등록하고 75/75개 모델을 독립 확인했다. V2 공식 예산으로 고정 제품 `4dd5ba2`의 A/B 각 75회와 동일 조건 반복 각 75회를 수집했다. 비용 외 예측과 독립 채점은 모두 150/150행 일치했다. A 탐지 15/50, 공식 사례 정밀도 15/15. B 탐지 41/50, 공식 사례 정밀도 41/44, F1 82/94. 독립 B 21/25, B 전체 정확 원인 20/50, 확정 증거 재생 A 15/15·B 46/46이다. E1 표적 A 2/50·B 0/50이며 E2는 미검증이다. 공개 규정 일부를 참고한 7개와 순수 합성 68개를 구별했다. 제품·기존 평가 자료와 봉인 3게임을 보존했다. [계약·데이터](docs/optimization/2026-12-05/phase9-event-benchmark/EVENT_BENCHMARK_SPEC.md) · [보드게임 비교](docs/optimization/2026-12-05/phase9-event-benchmark/DOMAIN_COMPARISON.md) · [독립 재검증](docs/optimization/2026-12-05/phase9-event-benchmark/VERIFICATION.json)

## 2026-12-05 · 제출 준비 회귀

[Phase 10 검사 원장](docs/submission-preparation/REGRESSION_REPORT.md)에 새 실행을 기록했다. E0 506/506행의 원시 예측·채점과 행사 두 실행 각 150/150행이 동결 결과에 일치했다. Python 967, 프런트 단위 46, Chromium 152개가 통과했다. E1/E2의 사전등록 해시 오류를 원본 계획 복원으로 해소하고 이전 실패와 재실행을 모두 남겼다. 결과·정답·채점식은 이전 원본을 보존한다.

## 2026-12-05 · Phase 11 브라우저 설계 검토

제품 기준 `4dd5ba2`, 제출 준비 `60e7386`. 실제 제품 8화면·7개 시나리오·1440×900 캡처 27장으로 UX를 감사했다. 분리된 프로토타입은 17개 상태 × 두 해상도, 6개 흐름·10개 추가 검사에서 페이지 예외 0건이었다. 독립 검토의 수정 후 회귀 8/8, 실제 엔진의 환불·수정본·부분·위험·VIP·게임 캡처, 제품 경계/의미 패킷/예제 회귀 31/31, 생성 API 검사, OSS 원장 272건을 확인했다. 환불 수정본은 해당 조건 검사 2회·위반 0회이고 별도 미적용 계약 때문에 전체 INCONCLUSIVE다. 점수는 프로토타입 자체 평가이며 실제 사용자 수행시간·학교 점수·성능 측정과 구별한다. [평가와 한계](docs/design/phase11/UX_EVALUATION.md) · [브라우저 원장](docs/design/phase11/evidence/workspace/checks.json) · [독립 회귀](docs/design/phase11/evidence/design-retest.json)

## 2026-12-05 · Phase 12 제품 회귀와 독립 UX 검토

엔진 `4dd5ba2`와 설계 `005787b`에서 개발한 제품 UI `3774007`로 Python 967/967, 핵심 분기 87.68%, 프론트엔드 단위 53/53, Chromium 전체 188/188을 확인했다. 독립 검토는 신규 흐름 18개를 세 해상도에서 반복해 54/54를 기록했다. 공개 의미 패킷 324/324와 실제 API 대표 사례 6개의 기준 캡처가 일치했다. 한도 도달·잠재 위험·정상 VIP·수정 후 미적용 계약을 각각 확인했다. 전체 E0 및 행사 재채점은 이번 실행 범위에 포함하지 않았다. [원시 로그와 재현 명령](docs/design/phase12/REGRESSION_REPORT.md) · [독립 UX 평가](docs/design/phase12/UX_EVALUATION.md) · [화면 근거](docs/design/phase12/VISUAL_QA_REPORT.md)

## 결함 설명 워크스페이스 · 2026-12-05

기준 `488c070`, 현재 변경은 UI와 문서에 한정한다. Python 기준 및 변경 후 967/967, Vitest 53/53 → 56/56, TypeScript·ESLint·빌드 통과. 실제 환불·수정·부분 탐색·위험·VIP·커넥트 포 여섯 API 캡처의 SHA-256 `1046177fcc0a4d26443ec1eb7aa033f88831476ae1c2276fe4f9c232476a5d3e`가 이전 기록과 일치한다. 1280×800과 1440×900의 대표 및 경계 브라우저 시나리오 16/16 통과. 전체 회귀와 미검증 범위, 목표 미달인 자체 평가는 [검토 기록](docs/design/finding-explainer-review.md)에 남긴다. 봉인 자료는 열지 않았다.

독립 검토 후 보완: 인증서 없는 도달성·순환은 제목에서도 확인 불가로 구분하고, 종점 스냅숏 결측과 변화 없음도 분리했다. 저장 판본이 분석 원문과 다르면 그래프 바로가기를 비활성화한다. 보완 뒤 Vitest 57/57. 전체 브라우저 188/188은 이 보완이 진행되는 동안 실행되었으며, 최종 코드의 관련 브라우저 검사는 별도로 기록한다.

최종 코드에서 환불·보드게임·탐색 제한·잠재 위험·긴 반례·합성 다중 발견 전환을 포함한 Chromium 관련 검사 18/18이 1280×800과 1440×900에서 통과했다. 합성 다중 발견은 UI 선택 시험이며 실제 엔진 탐지 결과가 아니다. 최신 1280px 화면은 `docs/design/finding-explainer/confirmed-state-1280.png`에 보관했다.


## Phase 12.1 · 결함 설명과 패널 연동

기준 `3f3f41a`에서 기존 분석 엔진을 유지했다. 설명 버전 2의 반례 상세에만 기대 결과를 추가한다. 같은 계약 파서·타입·평가기를 사용하며, 반례 해시와 연결된 상세를 검사기에 표시한다. 정확한 값, 증감, 엄격한 상·하한, 범위, 불리언·열거형, 허용·거부, 논리곱·논리합을 구분한다. 단일 값을 정할 수 없는 관계식은 부분 조건과 계산 근거를 보이고, 기록 누락·불일치에는 사유를 표시한다. DSL에 없는 집합·목록 연산은 지원 범위 밖이다. 기존 패킷은 기존 판정과 원문을 표시한다.

| 공개 사례 | 기준 화면의 한계 | 개선 후 실제 관측 | 전후 동일 입력 대조 |
|---|---|---|---|
| 행사 참가비 환불 | 제목에 행동 ID와 위반 분류, 상세에 계약식과 참·거짓 표시 | 참가 신청 → 참가비 결제 → 참가 취소. 직전 잔액 1, 기대 2, 실제 4. 변화량 +1과 +3, 차이 +2를 첫 화면에서 확인 | 7상태, 35전이, 확정 1건, 3수 반례. 증거 지문·재생 결과 일치 |
| 커넥트 포 | 허용 결과가 다르다는 사실만 제목에 표시 | 자기 차례에만 둘 수 있다는 작성자 설명과 금색 행동의 기대 거부·실제 허용을 함께 표시 | 85상태, 680전이, 확정 1건, 1수 반례. 증거 지문·재생 결과 일치 |

표시 이름은 모델의 선택적 `game.action_names`, `game.state_names`, 기존 역할·열거형 이름에서 읽는다. 표시 이름을 바꿔도 실행 지문은 같다. 사용자가 쓴 영문은 원문으로 열 수 있다. 디버깅 선택은 프로젝트 워크스페이스 안에서 분석 입력·판본에 연결되며, 결함 선택/복귀 시 최초 관측 단계로 이동한다. 자유 탐색은 현재 반례와 따로 편집기 위치를 유지한다. 그래프에서 정적 연결과 선택 단계의 관측값을 구분한다.

개발 중 직접 관련된 검사만 실행했다.

- Python 기대 결과·커버리지·패킷 테스트 30건 통과(중복 제외). 프런트 설명·선택·실행 비교 단위 43건 통과. API 생성물 일치, 변경 Python 모듈의 Ruff·mypy, ESLint, TypeScript, 프로덕션 빌드 통과.
- Chromium 관련 시나리오 10건 통과(중복 제외). 1440×900에서 환불·커넥트 포·잠재 위험, 1280×800에서 결함 전환·자유 탐색·이전 응답·프로젝트 변경·취소/오류, 96수 반례, 정상 예외와 탐색 제한을 검사했다. 기존 화면 테스트의 요약 라벨을 변경하고, 패킷·표·복귀·원문·재생·재검증 단언을 유지하거나 추가했다.
- 대표 화면은 실제 Playwright 캡처다. [검사기 이전](docs/design/phase12-1/before/inspector-1440.png) · [검사기 이후](docs/design/phase12-1/after/inspector-1440.png) · [보드게임](docs/design/phase12-1/after/game-1440.png) · [그래프](docs/design/phase12-1/after/graph-1440.png) · [수정 후](docs/design/phase12-1/after/recheck-1440.png).
- 자체 검토에서 환불 차이의 직접 표시, 게임 허용 판정, 패널 복귀 세 과제를 실제 화면과 단언으로 확인했다. 사용자 이해도 조사는 수행하지 않았다. 수정 후 비교는 새 실행에서의 관측·미관측과 계약 검사 범위를 사용한다. 수정본에 이전 행동열을 강제로 재적용하는 실험은 수행하지 않는다. 전체 회귀와 속도 비교는 이번 측정 범위 밖이다.

## Phase 13 · 최종 UI/UX 검수

`feature/phase12-workspace`의 깨끗한 기준 커밋 `1dfd8551e374103df65a00e1961d3b6acc2c2690`에서 시작했다. 임시 SQLite를 사용하는 FastAPI·Vite·Chromium에서 검수했다. 대표 화면은 1440×900이며 검사기 상세 한 장은 같은 화면의 패널 캡처다.

| 화면 | 관측과 조치 | 확인한 결과 |
|---|---|---|
| 시작·편집기 | 첫 제목에 행사와 보드게임을 명시했다. 도구 모음에 저장 판본 ID와 저장 버튼의 비활성 사유를 표시했다. | 예제·새 프로젝트·YAML 진입, 폼 왕복, 오류 복구와 저장 충돌 후 실제 판본 ID 갱신 |
| 탐색기·그래프·반례 | 그래프 상단의 반복 여백을 줄였다. | 긴 이름·트리 열기/접기, 최초 위반·자동 재생·원문 이동, 정적 관계와 관측값, 자유 탐색 후 복귀 |
| 분석 검사기 | 첫 응답을 지연시키면 ‘분석 전’과 대기가 겹치는 실패를 재현했다. 초기·대기·취소·실패를 구분하고, 결함 제목 앞의 탐색 완료 체크와 기대값의 성공색을 제거했다. | 실제 응답 대기 중 중복 실행 방지, 연결 실패 뒤 재시도, 이전 반례 보존, 원문 변경 시 이전 입력 표시 |
| 커버리지·실행 비교 | 전체 탐색 후 미적용 계약이 남은 경우 비교와 결과 제목에 보류 사유를 표시했다. | 원본은 행동 2/5, 변수 1/8, 계약 2/3 검사. 수정 후 환불 위반 0회와 별도 미적용 계약을 구분 |
| 추가 도구·판본 이력 | 시뮬레이터 중복 진입을 정리하고, 이력을 읽는 중에 0개 판본으로 보이던 표시를 수정했다. | 보드게임 한 단계 실행, 저장 판본 로딩·비교·복원, 이전 판본 보고서 JSON·Markdown 내보내기, 프로젝트 관리에서 복귀 |

- 환불은 `apply → pay → cancel`의 세 번째 행동에서 최초 위반이었다. 직전 잔액 1, 기대 2, 실제 4로 증가량은 각각 +1과 +3, 초과분은 +2였다. 반례 재생이 확인된 후 검수용 예제 프로젝트의 새 판본에 `cash + 1`을 저장했다. 동일 계약·한도의 새 분석에서 `refund_amount`는 2회 검사·위반 0회, `large_bib_deposit`은 미적용이었다.
- 예제 라이브러리에서 연 커넥트 포는 85상태·680전이를 검사했다. 금색의 첫 `drop_gold`가 기대 거부·실제 허용이었다. 재생, 해당 YAML과 그래프 이동을 확인했다. 별도 편집본에서는 실제 두 위반을 선택해 금색 1수와 빨강 2수의 최초 단계가 바뀌는지도 확인했다.
- 정상 VIP, 잠재 위험만 있는 규칙, 반례 없음, 상태 수 제한과 입력 오류를 확인했다. 요청 실패는 브라우저에서 연결을 끊어 재현했다. 기존 합성 패킷 시험은 선택 회귀에만 사용했다. 아래 캡처는 모두 실제 분석 또는 실제 초기 화면이다.
- ESLint, TypeScript 및 Vite 빌드 통과. 결함 설명·선택·실행 비교 단위 43/43. 관련 Chromium 검사는 1440px에서 중복을 제외한 13시나리오, 1280×800과 1920×1080에서 패널 조작 각각 1건 통과. 세 너비에서 환불 비교표와 실행 버튼 노출, 패널 가로 넘침과 그래프 복귀를 확인했다. 그래프 확대·축소는 브라우저 배율, 이동은 패널 스크롤과 노드 선택으로 검수했다.
- 검수 범위에서 남은 P0 없음. 분석 엔진·예제 원본·의존성 변경 없음. 브라우저 관찰 범위는 데스크톱 Chromium이다. 빌드는 500 kB 초과 JavaScript 청크 경고와 함께 성공했다.

[시작](docs/design/phase13/screens/01-welcome.png) · [편집기](docs/design/phase13/screens/02-editor.png) · [환불 결함](docs/design/phase13/screens/03-refund.png) · [검사기](docs/design/phase13/screens/04-comparison.png) · [그래프와 디버거](docs/design/phase13/screens/05-graph-debugger.png) · [커버리지](docs/design/phase13/screens/06-coverage.png) · [커넥트 포](docs/design/phase13/screens/07-connect-four.png) · [수정 후 비교](docs/design/phase13/screens/08-recheck.png)

## Phase 14 · README 검수

제품 기준 `b78f0ae`, 문서 브랜치 `feature/phase14-documentation`. Phase 13의 화면 8장을 재사용했다. SIOT README 전체(1,112줄, SHA-256 `582262ad9e036d7168b4b0279e313d51447370e490d23c0ad0bcfbd2205a87c6`)를 검토했다. 다음 검사는 문서와 예시를 대상으로 했다.

| 확인 항목 | 방법과 결과 |
|---|---|
| 그림 | README의 Mermaid 블록 6개를 추출해 Mermaid 11.12.2의 parse와 render를 로컬 Chromium에서 실행했다. 첫 렌더에서 예약어와 겹친 노드 ID를 수정했다. 최종 default·dark 테마 각 6/6에서 SVG 노드·간선·viewBox를 확인했다. |
| 링크와 화면 | README의 상대 링크 118개(앵커 21개, Phase 13 PNG 8개 포함)와 REFERENCES의 상대 링크 32개가 가리키는 경로를 확인했다. 앵커는 대상 문서의 제목과 대조하고 PNG 시그니처를 확인했다. |
| CLI | 기존 잠금 환경의 Python 3.11로 README의 CLI 예제 두 개를 실행했다. A는 커넥트 포의 `turn_gold`, B는 환불의 `refund_amount`를 각각 확정했다. |
| API 예시 | 임시 SQLite와 FastAPI TestClient로 문서의 라우트를 OpenAPI와 대조했다. 결과 API v2에서 환불 행동열 3수, 최초 위반 3단계, 원본 및 기대 결과 JSON 발췌의 모든 필드가 일치했다. 잔액 1·기대 2·실제 4였다. 한 줄을 고친 입력에서는 전체 탐색 후 환불 계약 위반 0/2회, 별도 계약 미적용으로 전체 보류를 재확인했다. |
| 구현과 평가 | 엔진·UI·평가를 각각 읽기 전용으로 교차 검토했다. 동기 분석과 저장 작업의 경계, 증거 끝점과 최초 위반의 차이, 공개 평가와 봉인 상태를 구현·보고서에 대조했다. 기존 수치의 출처는 README에 연결했다. |

제품 소스·의존성·평가 자료에는 변경이 없다. GitHub 호스팅 화면의 실측과 전체 제품 회귀, 새로운 벤치마크 실행은 이 문서 검수 범위에 포함하지 않았다.

## Phase 15 · 최종 제출 회귀

최종 전체 회귀 대상 `b6c4ef56792508e9632c934765bf731ab6f9465e`. 시작 시 `feature/phase14-documentation`의 HEAD는 `4042c47c199ad41b1d1ceffb5cadcbc4e9650c1f`였고 작업 트리는 깨끗했다. 제품 동결 `b78f0ae84529b6712449d7dfc3978318b8cc547b` 이후 Phase 14까지 달라진 파일은 README, REFERENCES, PROGRESS, EVALUATION뿐이다. 공개 GitHub 기본 브랜치 `main`은 `59a3ee9818553f6c51298482f1c435ff4f3c56a4`에 있었으며 Phase 14 후보가 173커밋 앞섰다. 원격 브랜치 13개, 원격 태그·Release 0개였다. 기존 로컬 태그 2개와 별도 개발 이력을 보존했다.

| 검사 | 재현 조건 및 관측값 |
|---|---|
| 설치와 실행 | macOS 26.7.3 arm64, CPython 3.11.18, Node 24.22.0, npm 11.19.1. 추적 소스를 독립 복제하고 빈 사용자 디렉터리에서 README 순서로 새 bootstrap, uv 0.13.12, `uv sync --locked --extra dev --python python3.11`, `npm ci --prefix frontend`를 실행했다. 새 SQLite, 기본 포트 8000/5173, `/api/v1/health`의 HTTP 200 및 Chromium에서 환불 분석(7상태·35전이)을 확인했다. 설치에는 네트워크를 사용했고 브라우저 실행에는 Playwright가 지정한 Chromium 바이너리 캐시를 사용했다. |
| Python | CI 명령의 pytest 전체 983개 통과, 실패·건너뜀 0개. 분기를 포함한 전체 커버리지 90.80%, 핵심 분기 3,252/3,708(87.70%, 기준 85%). Ruff lint 및 format, mypy 통과. Starlette TestClient가 httpx 사용 중단 경고 1건을 냈다. |
| 프런트엔드 | Vitest 12파일·61개 통과, 실패·건너뜀 0개. ESLint, TypeScript, Prettier, 별도 잠금 파일로 설치한 API 계약 검사, Vite 프로덕션 빌드 통과. JS 청크 813.59 kB(기본 경고 기준 500 kB). macOS npm 설치는 선택 의존성 fsevents 설치 스크립트 안내를 출력했다. |
| Chromium 전체 | 저장소의 Playwright 설정 그대로 1280×800 97/97, 1440×900 97/97. 총 194개 통과, 실패·건너뜀 0개. 가져오기·내보내기·저장·오류·취소·커버리지·판본·보고서 시나리오 포함. |
| 행사·보드게임 | 행사 `apply → pay → cancel`의 3번째 행동에서 이전 잔액 1, 기대 2(+1), 실제 4(+3), 초과 2. 별도 자식 판본에서 동일 계약·한도로 재검사한 결과 환불 위반 0/2회, `large_bib_deposit` 전제 미성립으로 전체 INCONCLUSIVE. 커넥트 포는 85상태·680전이에서 첫 `drop_gold`가 기대 거부·실제 허용. 두 사례 모두 브라우저 재생·YAML·그래프 연결을 확인했다. README의 CLI A/B 명령도 각각 `turn_gold`와 `refund_amount`를 확정했다. |
| README·평가 자료 | 상대 링크 118개(앵커 21개 포함), REFERENCES 링크 32개, PNG 8개를 확인했다. Mermaid 6개의 원문은 Phase 14 렌더 검증본과 같다. 평가 엔진 `4dd5ba2`와 engine·verify 트리가 일치하고, README 분모·수치를 원본과 대조했다. 공개 해시 원장 일치 건수는 Phase 8 335/335, Phase 9 입력 183/183·결과 206/206. 공식 성능 게이트는 기존 미통과 상태이며 신규 3게임 봉인 상태를 보존했다. 대규모 재평가 및 속도 전후 비교는 실시하지 않았다. |
| 출처·배포물 | 자체 캡처 125개의 제작 근거 및 SHA-256을 자산 목록에 추가하고 과거 개발 브랜치를 가리키던 배포 고지 링크 2개를 검토된 커밋에 고정했다. 잠금 인벤토리 272개, Python 배포 59개·아카이브 해시 118개·고지 원문 131개, npm 잠금 위치 213개·배포 207개·고지 210개·원본 참조 330개 확인. wheel/sdist의 MIT 메타데이터·원문과 실제 브라우저 번들의 9개 라이브러리·빌드 도우미 2세트 고지 일치. SIOT의 사용 범위는 README 구성 참고다. |
| 저장소·소스 ZIP | 후보에 대해 `git archive` 및 `audit_tree.py --ref HEAD --zip … --release` 실행. 추적 파일 4,954개, 감사 발견 0건. 실제 압축 해제 후 상대경로·내용의 Git blob 해시·실행 비트 일치, 실행 파일 4개·심볼릭 링크 0개. 봉인 사례를 열지 않았고 검증용 DB, 의존성, 개인 설정, 로그는 제출 트리 밖에서 관리했다. |
| 오프라인 | Git 메타데이터가 없는 최종 후보 ZIP에서 잠금 캐시로 가상환경과 node_modules를 다시 설치했다. macOS에서 외부 IP 연결을 거부하도록 제한하고 테스트 주소에 대한 EPERM을 확인했다. 같은 제한에서 새 DB·기본 포트·Chromium의 행사 분석이 성공했다. 별도 API 감사에서는 A/B 재생과 SQLite 재접속이 성공했고 외부 접속 시도는 0회였다. Windows 네이티브 실행은 미검증이다. |

수정 전 최초 전체 Chromium 실행은 192개 통과·2개 실패였다. 두 해상도에서 같은 JSON 내보내기 검사가 실패했다. 기존 스키마의 엄격한 속성 제한을 유지하면서 `expectation`을 현재 API의 해당 타입과 연결했다. 저장된 실패 패킷과 이전 fixture가 통과하고 잘못된 기대값과 미등록 필드는 계속 거부함을 확인했다. 중간 후보 ZIP에서는 Python 982개 통과·1개 실패였다. 예제 회귀 기록기가 압축본에서 Git SHA를 요구해 종료했으므로 Git 메타데이터가 없으면 커밋을 null로 기록하고 소스 SHA-256 검사를 유지하도록 수정했다. 테스트·판정 기준·평가 입력에는 변경이 없다.

검사 준비 중 가상환경 생성 전 API 계약 검사와 프런트 빌드 완료 전 배포물 검사를 먼저 호출한 두 시도는 입력 파일 부재로 종료됐다. 의존 작업 완료 후 동일 소스에서 두 검사 모두 통과했다. 최종 커밋별 Linux CI 로그와 소스 ZIP의 지문은 [Actions](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml)와 [릴리스](https://github.com/biabio0503/rulebreaker/releases)에 기록한다.

## Phase 15 · macOS 지원 환경

`v1.0.0`에서 검증한 제품과 잠금 파일을 유지한다. Apple Silicon macOS의 CLI·API·브라우저 실측값은 위 최종 제출 회귀 기록에 있다. 설치 명세와 실제 검증 버전을 README에 구분하고, 기본 CI의 표준 러너를 `macos-15`로 정했다. 기존 테스트, 커버리지 기준, 라이선스 검사와 Chromium 시나리오를 그대로 실행한다. [지원 환경](README.md#지원-환경-platform-support) · [커밋별 CI 실행](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)

## Phase 16 · 규칙 편집기 입력 검증

기준 커밋 `7f941a5`에서는 구성 요소 추가가 빈 문자열을 즉시 모델에 넣었다. 자동 검증 후 이름 입력 전부터 서버 오류가 표시됐다. 같은 macOS Chromium 1440×900에서 새 프로젝트의 기본 탭을 열고 추가 버튼을 눌러 두 화면을 촬영했다. [수정 전](docs/evidence/phase16/component-add-before.png) · [수정 후](docs/evidence/phase16/component-add-after.png)

1280×800과 1440×900에서 Chromium IME 조합, 확정 전 Enter, 연속 추가, 비어 있는 새 행 제거, 기존 이름 삭제 후 오류·복구, 탭 이동 취소를 확인했다. 내보낸 YAML과 저장된 판본, 실제 분석 요청의 원문을 대조했다. 기존 이름을 비우면 필드에 한국어 안내가 표시되고 오류 상세에서 서버 원문과 모델 경로를 확인할 수 있다. 계약의 빈 가중치는 분석과 내보내기를 막고, 명시적으로 입력한 0은 보존한다. [입력 시나리오](frontend/tests/e2e/form-input-lifecycle.spec.ts) · [설계 계약 시나리오](frontend/tests/e2e/intent-document.spec.ts)

기존 enum 시뮬레이터 테스트는 화면을 열 때의 0단계 응답과 사용자가 실행한 1단계 응답 중 먼저 도착한 것을 읽었다. 이제 초기 이력이 표시된 뒤 실행하고 실제 행동과 enum 식별자까지 대조한다. macOS 전체 CI는 Python, 프런트엔드 단위 검사, 빌드·라이선스·ZIP 검사와 두 데스크톱 폭의 Chromium 워크플로를 실행한다. [enum 회귀](frontend/tests/e2e/enum-labels.spec.ts) · [main 검증 이력](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)

제출용 제품 커밋 `b8658d9`의 macOS 로컬 검증에서 입력·설계 계약·enum·워크스페이스 시나리오 32/32가 통과했다. 작성기 관련 별도 스냅샷에서 기존 회귀 22/22와 저장·분석·내보내기 보호 시나리오 2/2를 확인했다. 프런트엔드 단위 테스트 61개, TypeScript, ESLint, Prettier, OpenAPI 동기화와 프로덕션 빌드도 통과했다. 요청에 따라 main 병합으로 자동 시작된 전체 CI를 취소했다. 이 버전의 전체 CI 결과는 미확정이다. [취소된 실행](https://github.com/biabio0503/rulebreaker/actions/runs/47513994343)

## Phase 16 · 작성 실습 재현

제품 기준 `b069e6b`의 macOS 로컬 API, 분리된 SQLite DB, Playwright Chromium 1440×900에서 진행했다. B 분석의 한도는 깊이 24, 상태 12,000, 전이 100,000, 시간 3초였다. [실습 순서와 입력값](docs/guides/gui-editor-guide.md) · [GUI의 첫 분석 응답](docs/evidence/phase16/refund-practice-result.json)

| 실행 경로 | 관측한 결과 |
|---|---|
| 시작 화면 → 새 프로젝트 → 폼 | 기본 행동을 신청으로 편집하고 상태 2개·행동 3개·불변식·종료식·독립 계약을 직접 입력했다. 폼 반영 후 모델 유효, 버전 저장 성공. 판본 원문과 GUI에서 내려받은 모델 YAML이 바이트 단위로 일치했다. |
| 설계 계약 → 분석 실행 → 반례 재생 | `CONFIRMED`, 4상태·9전이 시도. `refund_amount` 검사 1회·위반 1회. `member: apply → pay → cancel`의 세 번째 행동에서 잔액 1 → 4, 기대 2. 엔진 재생 확인 및 초기 상태에서 세 단계 이동 성공. |
| 별도 브라우저 → 모델 YAML 열기 → 독립 계약 파일 열기 | 같은 조건에서 판정·반례·증거 해시·커버리지·기대값이 첫 실행과 일치했다. [모델](docs/guides/refund-practice/model.yaml) · [계약](docs/guides/refund-practice/intent.yaml) |
| 세 번째 새 프로젝트 → YAML 가이드 코드 블록 직접 입력 | 신청 단계부터 검증한 뒤 두 행동을 추가했다. GUI판과 정규화 모델 지문, 상태·전이 수, 계약 커버리지, 행동열과 기대·실제 잔액이 일치했다. 직접 작성한 YAML은 줄 배치가 달라 발견의 원문 행·열 및 이를 포함한 증거 해시는 다르다. |
| YAML 효과 한 줄 수정 → 버전 저장 → 동일 조건 재검증 → 실행 비교 | 취소 효과를 `cash + 1`로 바꾸자 `PROVEN`, 전체 4상태·12전이 시도, 발견 0건. 비교 화면에서 동일 계약·탐색 조건을 확인했다. |
| 기본 제공 환불 예제의 디버깅 가이드 | 기존 브라우저 시나리오 `A·D·E 환불 위반의 실측 상태를 재생하고 같은 의무로 수정본을 다시 검사한다` 1/1 통과. 그래프·원인·재생·커버리지·수정본 비교를 확인했다. [기존 시나리오](frontend/tests/e2e/workspace-scenarios.spec.ts) |

README와 사용자 가이드 4개의 상대 링크 152곳과 이미지 참조 18곳에서 파일 및 문서 앵커를 확인했다. 전체 회귀·벤치마크 및 다른 브라우저는 이번 대표 사례 검증 범위 밖이다.

## README 실행·검증 안내 보완 · 2026-12-05

기준 `e4ada2d4f51c127fbcd36f6bf2f57553aeaa903f`의 main CI `47520022767`은 완료·성공이다. macOS에서 Python 983개, Vitest 61개, Chromium 204개가 통과했고 핵심 분기는 3,252/3,708(87.70%, 기준 85%)였다. README A/B CLI, Ruff·mypy·프론트엔드 정적 검사, OpenAPI 동기화, 빌드, 라이선스·배포 고지 및 해당 커밋의 소스 ZIP 검사도 통과했다. Python에는 기존 의존성 경고 1건이 있었다. [실행과 단계별 결과](https://github.com/biabio0503/rulebreaker/actions/runs/47520022767) · [완료 로그](https://github.com/biabio0503/rulebreaker/actions/runs/47520022767/job/145674031224)

README 후속 검토에서 같은 터미널로 개발 검증 후 CLI를 실행할 때 작업 폴더가 `frontend`에 남는 문제를 확인했다. 프론트엔드 구간을 별도 셸로 묶고 CLI의 루트 실행과 두 번째 터미널의 Homebrew 경로 설정을 명시했다. 기본 예제(행동 5개·계약 3개, 수정 후 미적용 계약으로 `INCONCLUSIVE`)와 작성 실습(행동 3개·계약 1개, 수정 후 `PROVEN`)을 구분했다. 본문과 도식의 성능 목표 표현을 일치시키고, 완료된 커밋의 검증 수치·실행 링크와 현재 main CI 링크를 함께 제공했다. Phase 13의 부분 UI 검수는 당시 기록으로 남겼다.

수정 후 README의 셸 코드 블록 8개가 `bash -n` 구문 검사를 통과했고, 문서 차이의 공백 오류가 없음을 확인했다. 두 읽기 전용 독립 검토에서 실행 위치·Homebrew 안내, 예제별 판정, 검증 수치의 커밋 귀속과 새 문서 앵커를 대조했다.

이번 변경은 `README.md`, `PROGRESS.md`, `EVALUATION.md`의 사용 안내와 기록 보완이다. 제품 코드·테스트·잠금 파일·CI 설정 및 동결 평가 수치와 봉인 자료는 변경하지 않았다. 위 테스트 수치는 기준 커밋의 실제 완료 로그이며, 후속 문서 커밋의 검증 결과는 [main CI 이력](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)에서 해당 커밋으로 확인한다.

## 출처·의존성 및 과거 평가 재현 안내 정리 · 2026-12-06

기준 커밋 `9564b95010c1c0fa1944a0612e5ce7d69234fb86`에서 현재 문서와 잠금 명세·출처 원장·Git 참조를 대조했다. 앞선 커밋의 프런트엔드 실행 의존성 8→10, 전체 원장 272개, 증거 PNG 28→44와 SIOT 참고자료 정정은 유지했다. README의 API 타입 생성기 및 별도 TypeScript 환경, 외부 고지의 직접·간접 의존성 구분, PyYAML·Pydantic과 자체 DSL 구현의 역할, SVG 구현 경로와 버전별 고지 링크를 보완했다.

| 확인 항목 | 실제 확인 범위와 결과 |
|---|---|
| 의존성 집계 | CSV 272행: Python 실행 15·빌드 1·개발 43, 프런트엔드 실행 10·개발 170, OpenAPI 생성 도구 33. 명세의 직접 실행 의존성은 Python 4·프런트엔드 5, 브라우저 구성 기록은 9개였다. TypeScript는 프런트 6.0.3·별도 생성 환경 5.9.3이다. |
| 문서와 명령 | 사용·출처·재현 안내 6개 문서의 상대 링크 대상 221곳이 기준 Git 트리에 존재했다. 셸 코드 블록 12개가 `bash -n`을 통과했고 문서 차이에 공백 오류가 없었다. 독립 검토에서 외부 라이브러리의 실제 역할·버전, 과거 판본 조건과 선행 검사 실패 시 중단을 대조했다. |
| 자산 | 누락 없이 반환된 전체 Git 트리에서 `docs/evidence/` PNG 44개를 확인했다. 이번에는 이미 저장된 실제 화면을 재촬영하거나 PNG 바이트를 변경하지 않았다. |
| 과거 평가의 Git 조건 | `60e73866155254475ad7780793df249379377948`은 기준 main의 조상이다. E2에 필요한 `2b1a623754e194b9521e0280194a0344d8746d3b`는 API 조회가 가능했으나 원격 브랜치 7개·태그 2개의 어느 이력에도 포함되지 않았다. 일반 clone 또는 SHA fetch의 성공을 검증하지 않았으며, 이력을 가진 사본에서 커밋·원시 묶음과 판본을 검사한 후 실행하도록 안내했다. |

변경 파일은 `AGENTS.md`, `README.md`, `REFERENCES.md`, `THIRD_PARTY_NOTICES.md`, `PROGRESS.md`, `EVALUATION.md`, `docs/submission-preparation/REGRESSION_REPORT.md`, `docs/submission-preparation/reproduction/README.md`다. AGENTS 상단의 삭제된 작업 브랜치 안내만 과거 기준 커밋으로 바꾸었고 기존 개발·권한·평가 규칙은 유지했다. 제품 소스·테스트·의존성·CI 설정·동결 평가 입력과 실행기는 변경하지 않았다. 과거 전체 평가를 새로 실행하거나 삭제된 Git 이력을 복구한 작업은 아니다.

검토 중 기준 커밋의 [CI 40회 실행](https://github.com/biabio0503/rulebreaker/actions/runs/47600954121)은 Python·README CLI·프런트엔드 검사와 빌드·배포 고지 단계 성공 후 브라우저 단계가 취소되어 전체 성공으로 판정하지 않았다. 이번 문서 커밋의 전체 CI 결과는 [main CI 이력](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)에서 해당 SHA로 확인한다.
