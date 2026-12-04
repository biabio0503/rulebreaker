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
