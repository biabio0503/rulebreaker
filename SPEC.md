# RuleBreak 제품 명세

## 현재 요구사항 · 오프라인 규칙 디버깅

2026-12-04 작성 단계에서 규칙의 입력 범위를 고정했다. 폼과 YAML은 동일한 컴파일러로 검증하고, 작성 중인 구문·참조 오류와 실행 가능한 논리적 결함을 구별한다. 소유권·플레이어 대상·턴·횟수 제한과 예외는 기존 DSL의 유한 상태·매개변수·조건·효과로 나타낸다. 왕복 수용 기준은 보존한 YAML 항목·주석과 실행 의미의 일치, 그리고 빈 폼에서 작성한 실제 게임 국면의 화면 시뮬레이션이다. [작성 범위와 사용법](docs/rule-modeling.md)

2026-12-04 소유자가 분석 중심 제품으로 범위를 변경했다. 사용자는 같은 게임과 판본에서 규칙 작성, 실행, 분석, 근거 확인을 이어간다. 판본과 보고서를 다시 열었을 때 어떤 규칙·입력·탐색 범위의 결과인지 식별할 수 있어야 한다.

| 사용자 작업 | 수용 조건 |
|---|---|
| 프로젝트 생성·예제 열기 | 빈 프로젝트에서 시작하거나 보드게임 예제를 열고, 자신이 편집하는 프로젝트와 판본을 확인한다. |
| 규칙 작성·읽기 | 폼과 YAML을 양방향으로 편집하고 가져오기·내보내기 후 실행 의미를 유지한다. 같은 모델로 생성한 규칙서에서 참여자·상태·행동·종료 조건을 읽는다. |
| DSL 검증·시뮬레이션 | 문법·타입 오류의 위치를 확인해 직접 고친다. 합법·거부 행동과 참여자별 전후 상태, 종료·승패를 확인한다. |
| 세 모드로 분석 | 규칙 단독에서는 규칙 자체의 근거, 설계 의도에서는 별도 조건, 정상 기준에서는 기준 판본 및 허용 차이를 사용한다. 분석 완료·판단 유보·중단 이유를 구별한다. |
| 원인 조사·재생 | 보고된 행동열을 같은 판본에서 다시 실행하고 각 단계의 허용 여부와 상태 변화를 본다. 지목된 규칙과 의존성 그래프를 따라 소스와 관측값을 확인한다. |
| 판본·보고서 | 사용자가 직접 편집한 규칙을 판본으로 저장하고 비교·복원한다. 결과 보고서에 분석 근거, 반례, 적용한 범위와 한계를 담는다. |

자연어·초안·LLM·Ollama와 자동 수정 생성·후보 순위화·패치·수정 보존 검증·Patch Lab은 범위에서 제외한다. 탐지 지표와 일반화 평가는 후속 성능 과제로 남긴다. [현재 목표와 역사적 계약](GOAL_V2.md)

---

## 이전 명세 · RuleBreak 3.0 v0.1 및 V2 변경 이력

아래 FR·ALG·UI·NFR·SEC 식별자, 화면 수와 단계별 요구는 해당 시점의 설계와 평가를 재현하기 위해 보존한다. 현재 제품의 사용자 작업은 위 표를 따른다.

## 1. 제품과 근거
**RuleBreak**: 규칙을 작성하고 가상 환경에서 행동 조합을 탐색해 동일 기여 대비 과도한 보상, 불변식 위반을 발견하고 정상 보상을 보존하는 최소 피해 수정안을 검증하는 오픈소스 IDE.
동아리 활동 점수·퀘스트·봉사 포인트 설계자는 문장/테스트 몇 개로 규칙 상호작용을 모두 확인하기 어렵다. 사용자: 제도 설계자, 운영자, 게임 시스템 개발자, 교육용 규칙 검증 학습자. 핵심 가치: 설명 가능한 반례 + 실제 재현 + 정상 동작 보존 + 재검증. 문제 해결 도메인은 로컬 가상 모델에 한정. 프로젝트명은 RuleBreak, repo slug rulebreaker.
출처: 2026-12-03 RuleBreak 3.0 기획 논의, 2026-12-04 최신 10화면 와이어프레임 요약 및 자연어→YAML/폼, 동일 기여·정상 보상 보존·해석 비교 개선 논의. 원본 기획 전문과 HTML/이미지 와이어프레임 파일은 이번 세션에서 확보하지 못함. 아래는 확인된 설계 요약을 구체화한 구현 기준 초안; 원본 확보 시 차이를 검토하되 임의의 핵심 변경 금지. 과거 ClimbDiff/TimeFork는 대상 아님.

## 2. 경쟁 도구 및 차별성 가설
| 도구 | 확인된 기능 | RuleBreak 차별성으로 입증할 내용 |
|---|---|---|
| Alloy | 유한 scope 반례 탐색 | 기여 signature별 정상/악용 pair와 보상 차이 자동 산출, 재현과 patch collateral workflow |
| TLA+ TLC | 명시 상태 모델 검사, safety/liveness | 보상형 DSL·정상 경로 보호·후보 Pareto 비교를 도메인 UX로 제공 |
| OPA | Rego 정책 작성 및 테스트 | 명시 테스트에 더해 bounded 행동 조합 탐색과 자동 후보 생성·fresh search |
| Z3 | SAT/SMT 및 다목적 최적화 | solver 자체가 아니라 reward/contribution semantics, pair grouping, mutation, verification, UI 통합 |
위 도구들도 모델링/확장으로 유사 결과를 얻을 수 있으므로 기능 부재나 세계 최초를 단정하지 않는다. 차별성은 실제 실행 사례와 비교표로 검증하며 라이브러리 기능을 자체 성과로 계산하지 않는다.
- Alloy Analyzer: https://alloytools.org/spec.html — 유한 scope의 반례 탐색. https://alloytools.org/faq/how_does_the_alloy_analyzer_differ_from_theorem_provers.html
- TLA+ TLC: https://lamport.azurewebsites.net/tla/tools.html — 명시 상태 모델 검사 및 safety/liveness.
- OPA: https://www.openpolicyagent.org/docs/policy-testing — Rego 정책과 테스트.
- Z3: https://microsoft.github.io/z3guide/docs/optimization/combiningobjectives/ — 다목적/Pareto 최적화.
- 위 공식 자료는 2026-12-04 확인. 문서 비교만 수행했고 실제 경쟁 제품 실행 비교는 아직 수행하지 않음. 관련 연구/유사 구현 추가 조사 필요; 세계 최초 주장 금지.

## 3. 구제품의 사용자 흐름과 화면 계약
Dashboard → Rule Studio(폼/YAML, 자연어 초안 및 해석 선택) → Simulator(수동 trace) → Exploit Hunter(자동 bounded search) → Exploit Replay(정상 vs 악용, blame) → Rule Graph(규칙 관계) → Patch Lab(Pareto, AST diff, collateral) → Verification(정상/반례 재검증) → Version History(명시 적용·복원) → Report(export). 각 화면은 project/revision/run을 공유한다.
| 화면 | 중앙 영역 | 우측 inspector/주요 조작 |
|---|---|---|
| Dashboard | 프로젝트 목록, 실제 최근 run과 상태 | 생성, 예시 열기, 현재 revision |
| Rule Studio | form/YAML 탭, 자연어 draft/해석 비교 | schema 오류/경고, save/validate, source span |
| Simulator | action timeline, step/play/reset | state before/after, guard, reward/contribution |
| Exploit Hunter | bounds, 시작/취소, pair ranked results | visited/depth/cutoff/score 설명 |
| Exploit Replay | 정상/악용 병렬 trace | blame, rule source, 최소 trace 토글 |
| Rule Graph | 읽기/쓰기/trigger graph | 노드 선택, 원본 jump, 필터 |
| Patch Lab | Pareto table/plot, side-by-side YAML/AST | edit cost, residual gap, collateral, verify |
| Verification | golden 및 이전 pair, fresh scan, status | PASS/FAIL/INCONCLUSIVE 근거와 범위 |
| Version History | revision graph/list, diff | explicit apply/restore, parent and hash |
| Report | 요약·증거와 한계 | JSON/Markdown export |
데스크톱 3단 IDE, 어두운 neutral, cyan accent(선택), green/amber/red 상태+텍스트. 1280 및 1440 px 검증. 긴 DSL scroll, 키보드 focus, readable error. 데이터 없는 UI는 empty state. 모바일 전용 UI 제외. 모든 분석은 같은 core 엔진.

## 4. 구제품 요구사항
당시 기준은 P0/P1 필수, P2/P3 선택이었다. 총 24개 필수 / 2개 선택. 아래 검증 파일은 예정 경로이며 존재를 주장하지 않는다.
### FR-001 — 규칙 프로젝트/버전
- 중요도: P0 (필수)
- 입력 / 출력: YAML/프로젝트명 → 검증된 immutable revision, hash
- 상세 설명·정상 조건: 새 프로젝트·복제·불러오기·명시적 저장; 동일 canonical AST는 동일 SHA-256; 이름과 원본 보존
- 예외: 빈 이름, 중복 ID, 잘못된 YAML은 위치와 오류 반환; 기존 버전 유지
- 수용 기준: 저장→재시작→불러오기 동일; 수정은 새 revision, 이전 revision 재현
- 검증: API/SQLite round trip; tests/test_versions.py
- 구현 작업: [T-04](PLAN.md#t-04)

### FR-002 — Rule Studio 편집 및 검증
- 중요도: P0 (필수)
- 입력 / 출력: 폼 또는 YAML → 동일 typed AST와 진단
- 상세 설명·정상 조건: 폼↔YAML 동기화, 상태·행동·보상·기여·제약 설정; invalid draft는 저장/실행 금지
- 예외: 미정의 변수, 타입 불일치, 충돌 효과, 필드 누락; 원본 편집 보존
- 수용 기준: 정상 폼 왕복 의미 동일; 잘못된 규칙 위치 표시; 실행 버튼 비활성
- 검증: parser unit 및 Playwright studio
- 구현 작업: [T-02](PLAN.md#t-02), [T-09](PLAN.md#t-09)

### FR-003 — 자연어 규칙 초안
- 중요도: P1 (필수)
- 입력 / 출력: 한국어/영어 문장 → 후보 DSL/form, 원문 매핑, 질문
- 상세 설명·정상 조건: 선택적 로컬 Ollama adapter; 기본 내장 제한 문법 템플릿; 사용자 검토·확정 후만 실행; 애매한 단어는 질문 또는 복수 해석
- 예외: provider 미설치/timeout/invalid JSON/범위 밖 문장 → 수동 폼 안내, 초안 보존
- 수용 기준: 샘플 5개 중 지원 문형 5개 모두 schema-valid, 모호 예제는 자동 확정 0건; offline 수동 경로 성공
- 검증: tests/test_draft.py 및 studio E2E
- 구현 작업: [T-10](PLAN.md#t-10)

### FR-004 — Simulator
- 중요도: P0 (필수)
- 입력 / 출력: revision, actor, 행동 순서 → 상태·보상·기여 변화 trace
- 상세 설명·정상 조건: 한 단계/전체 실행, 재설정, 허용/거부 사유, 규칙 ID와 전후 값
- 예외: guard false, overflow, 종료 후 행동; 거부 행동은 state 불변
- 수용 기준: 수동 oracle 5개와 매 step 일치; invalid step가 보상 변경하지 않음
- 검증: tests/test_engine.py 및 simulator E2E
- 구현 작업: [T-03](PLAN.md#t-03), [T-11](PLAN.md#t-11)

### FR-005 — Exploit Hunter
- 중요도: P0 (필수)
- 입력 / 출력: revision, bounds, 기여 정책 → pair 목록 및 탐색 범위
- 상세 설명·정상 조건: 동일 초기 상태·context·기여 signature 내 baseline과 더 큰 보상 trace 비교; 불변식 위반 별도; 점수·증거·정렬 표시
- 예외: baseline 없음, cutoff, cancel, worker error는 명시; 미발견≠안전
- 수용 기준: 벤치마크에서 기대 +40 pair 검출 및 정상군 false positive 0; 탐색 제한 정확 표시
- 검증: tests/test_search.py; 독립 exhaustive oracle
- 구현 작업: [T-05](PLAN.md#t-05), [T-11](PLAN.md#t-11)

### FR-006 — Exploit Replay / Rule Blame
- 중요도: P0 (필수)
- 입력 / 출력: pair → 양쪽 재생, 규칙별 delta, 최소 재현
- 상세 설명·정상 조건: 행동·상태·보상·기여·조건 평가를 단계별 비교; 최소 trace와 원본 구분
- 예외: trace revision mismatch, 삭제 후보 invalid → 원본 유지; blame은 인과 증명 아님
- 수용 기준: 저장 pair를 fresh engine 재생 시 reward/contribution/hash 동일; 축소 witness 유효
- 검증: tests/test_blame.py; replay E2E
- 구현 작업: [T-06](PLAN.md#t-06), [T-11](PLAN.md#t-11)

### FR-007 — Rule Graph
- 중요도: P1 (필수)
- 입력 / 출력: AST/trace → 규칙·행동·변수 노드 및 typed edges
- 상세 설명·정상 조건: 읽기/쓰기/trigger 관계와 선택 trace 강조, source jump; 범례와 순환 표시
- 예외: 빈 그래프, 큰 그래프 제한·필터
- 수용 기준: fixture의 edge set 정확; 선택 rule 편집 위치와 일치; 실제 데이터 렌더
- 검증: tests/test_graph.py 및 graph E2E
- 구현 작업: [T-06](PLAN.md#t-06), [T-12](PLAN.md#t-12)

### FR-008 — Patch Lab
- 중요도: P0 (필수)
- 입력 / 출력: revision, exploit, 정상 scenarios, edit budget → patch 후보
- 상세 설명·정상 조건: 허용 mutation grammar 기반 후보를 생성, AST diff·제거된 악용·정상 손실·새 반례 표시; 원본 불변
- 예외: 안전 후보 없음, timeout, incompatible revision → 실패/미확인 상태, 자동 적용 금지
- 수용 기준: 대표 재가입 악용의 gap 0 후보 및 정상 50 보존; 전체 후보 지표 재계산 일치
- 검증: tests/test_patch.py; patch E2E
- 구현 작업: [T-07](PLAN.md#t-07), [T-12](PLAN.md#t-12)

### FR-009 — 정상 시나리오·검증
- 중요도: P0 (필수)
- 입력 / 출력: baseline revision, candidate, golden scenarios, bounds → verification report
- 상세 설명·정상 조건: 정상 행동 실행 결과(허용/보상/기여) 비교, 기존 pair replay, 새 bounded search, 불변식, 빈 정상군 거부
- 예외: cutoff/timeout은 INCONCLUSIVE; 실패 후보 verified 표시 금지
- 수용 기준: 기존 exploit 차단하면서 정상 100% 보존·새 반례 없음(범위 내); 정상 손실 패치 거부
- 검증: tests/test_verify.py 및 E2E
- 구현 작업: [T-08](PLAN.md#t-08), [T-12](PLAN.md#t-12)

### FR-010 — Version History / 비교
- 중요도: P1 (필수)
- 입력 / 출력: revision 및 검증된 candidate → 새 revision, diff, checkout
- 상세 설명·정상 조건: patch apply는 명시 동작; parent/hash, provenance, rollback via new revision; stale candidate 거부
- 예외: 동시 수정/잘못된 부모/rollback 실패 → conflict, 기존 데이터 보존
- 수용 기준: v1→v2→restore v1 의미 동일, 이력 불변; stale apply 409
- 검증: tests/test_versions.py; history E2E
- 구현 작업: [T-04](PLAN.md#t-04), [T-12](PLAN.md#t-12)

### FR-011 — Report / Dashboard
- 중요도: P1 (필수)
- 입력 / 출력: 실제 runs/revisions → 요약, JSON/Markdown export
- 상세 설명·정상 조건: 상태·탐색 범위·발견 pair·patch·verification·제약·hash·runtime·설정 포함; empty state
- 예외: 실패/부분 결과 명확 표시; secret/absolute path 배제
- 수용 기준: 내보낸 report를 schema 검증, UI와 수치 일치; 임시 숫자 없음
- 검증: tests/test_report.py 및 dashboard E2E
- 구현 작업: [T-13](PLAN.md#t-13)

### FR-012 — 해석 차이 비교
- 중요도: P1 (필수)
- 입력 / 출력: 복수 명시적 해석 AST, 동일 scenario/bounds → divergence
- 상세 설명·정상 조건: 예: 최초 활동의 범위 lifetime vs membership; 같은 trace의 허용/보상 차이 및 첫 divergence; 사람 선택 후 revision
- 예외: 해석 하나뿐, 모델 오류, action mapping 불일치 → 비교 불가 명시
- 수용 기준: 두 해석의 재가입 trace에서 차이 재현, 정상 trace 일치; 선택 전 저장 적용 없음
- 검증: tests/test_interpretations.py 및 studio E2E
- 구현 작업: [T-10](PLAN.md#t-10)

### FR-013 — 재현 가능한 사례
- 중요도: P0 (필수)
- 입력 / 출력: 내장 합성 규칙 세트 → 기대 결과와 실제 실행
- 상세 설명·정상 조건: 동아리 점수, 게임 퀘스트 보상, 봉사/포인트 등 3개 교육용 synthetic fixture; 정상/악용/패치 oracle 포함
- 예외: fixture가 invalid이면 build/test 실패; 실제 개인정보 없음
- 수용 기준: 3개 fixture 실행; 적어도 2개 다른 exploit 유형 및 1개 안전 규칙; 결과 golden 일치
- 검증: tests/test_examples.py 및 E2E
- 구현 작업: [T-01](PLAN.md#t-01), [T-14](PLAN.md#t-14)

### ALG-001 — 안전한 DSL/전이 의미
- 중요도: P0 (필수)
- 입력 / 출력: YAML → typed AST → deterministic transition
- 상세 설명·정상 조건: bounded int/bool/enum, explicit guard/effects, atomic snapshot 평가, explicit scope·contribution, stable source IDs
- 예외: duplicate keys, arbitrary code, unknown refs, overflow, ambiguous multiwrite 거부
- 수용 기준: AST canonicalization idempotent, 동일 입력 동일 trace; parser fuzz/property
- 검증: tests/test_dsl.py tests/test_engine.py
- 구현 작업: [T-02](PLAN.md#t-02), [T-03](PLAN.md#t-03)

### ALG-002 — 동일 기여 pair 탐색
- 중요도: P0 (필수)
- 입력 / 출력: finite initial state + action set + D/S/T limits → witnesses
- 상세 설명·정상 조건: BFS exact within bound; state key에 모든 future-relevant state와 기여 포함; baseline 허용 정책, shortest witness, deterministic tie; cutoff 구분
- 예외: 폭발·timeout·cancel; 완전성 주장 금지, baseline 없는 비교 제외
- 수용 기준: 작은 모델 exhaustive path oracle과 gap/witness 일치; 동일 상태에서 기여 누락 counterexample 통과
- 검증: tests/test_search.py tests/test_search_oracle.py
- 구현 작업: [T-05](PLAN.md#t-05)

### ALG-003 — 최소 재현과 기여도 분석
- 중요도: P1 (필수)
- 입력 / 출력: pair, AST → 1-minimal valid pair 및 rule attribution
- 상세 설명·정상 조건: 삭제 기반 delta debugging 후 재실행; 동일 기여/정상 baseline/gap 유지; per-rule reward attribution, counterfactual 보조
- 예외: non-additive effect/invalid delete는 별도 표시; global minimal 주장 금지
- 수용 기준: 각 단일 삭제 시 predicate 실패 또는 trace invalid; reward sum과 attribution reconcile
- 검증: tests/test_blame.py
- 구현 작업: [T-06](PLAN.md#t-06)

### ALG-004 — Pareto Patch
- 중요도: P0 (필수)
- 입력 / 출력: candidate AST set, golden, bounds → nondominated frontier
- 상세 설명·정상 조건: allowed edits, 비용·잔여 gap·정상 피해 3목적; 검증 가능한 deterministic enumeration; dominance 정의; hard safety constraints
- 예외: 후보 없음/탐색 미완은 별도 status; no automatic patch
- 수용 기준: 독립 brute force candidate oracle과 frontier 일치, dominated 제거, tie stable
- 검증: tests/test_patch.py tests/test_pareto.py
- 구현 작업: [T-07](PLAN.md#t-07)

### ALG-005 — 회귀 및 재탐색 판정
- 중요도: P0 (필수)
- 입력 / 출력: before/after, golden, previous witness, bounds → status
- 상세 설명·정상 조건: original witness blocked/gap eliminated, 정상 경로 보존, fresh bounded exhaustive hunt, invariant 확인; 동일 비교 설정
- 예외: partial/unknown/timeout/cancel은 INCONCLUSIVE; test 실패 FAIL
- 수용 기준: 정상 파괴 patch FAIL, 신규 exploit patch FAIL, cutoff INCONCLUSIVE; safe fixture PASS
- 검증: tests/test_verify.py
- 구현 작업: [T-08](PLAN.md#t-08)

### UI-001 — 데스크톱 IDE
- 중요도: P1 (필수)
- 입력 / 출력: 실제 project/run state → 10개 연결 화면
- 상세 설명·정상 조건: 좌측 navigation, 중앙 작업 영역, 우측 inspector; 어두운 neutral theme, semantic colors, keyboard focus, 1280/1440 desktop
- 예외: 빈 상태, 로딩, 오류, no result, partial, disabled states; 좁은 화면 최소한 overflow 방지
- 수용 기준: 1280x800 및 1440x900 핵심 플로우 실제 브라우저 통과, console error 0, 접근성 labels
- 검증: Playwright tests/e2e/workflow.spec.ts + screenshots
- 구현 작업: [T-09](PLAN.md#t-09), [T-11](PLAN.md#t-11), [T-12](PLAN.md#t-12), [T-13](PLAN.md#t-13), [T-14](PLAN.md#t-14)

### NFR-001 — 재현성·설치
- 중요도: P1 (필수)
- 입력 / 출력: fresh checkout → local app & tests
- 상세 설명·정상 조건: Python/Node 지원 버전 lock, local-only default, documented one-command bootstrap 또는 명확한 steps; no API key 기본
- 예외: 누락 dependency는 actionable diagnostics
- 수용 기준: clean checkout 명령 검증, demo three cases; 동일 AST/config 결과 hash 동일
- 검증: clean env log, CI
- 구현 작업: [T-01](PLAN.md#t-01), [T-15](PLAN.md#t-15)

### NFR-002 — 성능·경계
- 중요도: P1 (필수)
- 입력 / 출력: bounded model → timely result or explicit cutoff
- 상세 설명·정상 조건: default D=8, S=50000 unique states, T=10s; patch candidate cap=200 total 30s; worker isolation/cancel, no UI block
- 예외: 대규모 입력/repeated runs budget enforced; partial status
- 수용 기준: 공개 합성 benchmark 3개×5회 환경 기록; p95 hunt≤10s 또는 cutoff; 취소 후≤2s worker 종료; no OOM
- 검증: tests/test_limits.py; benchmark logs
- 구현 작업: [T-05](PLAN.md#t-05), [T-07](PLAN.md#t-07), [T-14](PLAN.md#t-14)

### NFR-003 — 품질·문서·배포 준비
- 중요도: P1 (필수)
- 입력 / 출력: release tree → passing tests and reproducible submission
- 상세 설명·정상 조건: CI lint/type/test/e2e, core branch coverage≥85%, docs commands checked, repo URL+source zip generated from commit; exact commit manifest
- 예외: failed/zero tests, missing license, dirty generated files block release
- 수용 기준: clean checkout all gates; zip contains README+sources+lock/license, no secrets; extract smoke
- 검증: CI, archive smoke, report
- 구현 작업: [T-14](PLAN.md#t-14), [T-15](PLAN.md#t-15)

### SEC-001 — 입력 및 실행 안전성
- 중요도: P0 (필수)
- 입력 / 출력: untrusted YAML/NL/API → validated data only
- 상세 설명·정상 조건: safe YAML loader with duplicate key/alias/depth/size limits; no eval/exec/shell; AST whitelist; max actors/actions; API loopback CORS, request limits
- 예외: malicious tags, aliases, deep nesting, file path traversal, oversized payload → reject safely
- 수용 기준: malicious fixtures rejected; no file writes outside workspace; no secret in logs/exports
- 검증: tests/test_security.py and dependency audit
- 구현 작업: [T-02](PLAN.md#t-02), [T-04](PLAN.md#t-04), [T-14](PLAN.md#t-14)

### SEC-002 — 개인정보·오픈소스
- 중요도: P1 (필수)
- 입력 / 출력: dependency/source inventory → attribution and safe storage
- 상세 설명·정상 조건: synthetic data default; local storage/export; external AI opt-in, no secrets; dependency/model license review, NOTICE/REFERENCES; choose license explicitly
- 예외: unknown license/critical advisory blocks release; no remote publish without approved scope
- 수용 기준: inventory versions/URLs/license/change notes; scan secrets; safe delete export; LICENSE valid
- 검증: license/audit report, tests/test_security.py
- 구현 작업: [T-10](PLAN.md#t-10), [T-14](PLAN.md#t-14), [T-15](PLAN.md#t-15)

### ALG-006 — SMT 교차 검증/최적화
- 중요도: P2 (선택)
- 입력 / 출력: finite DSL subset → solver constraints & cross-check
- 상세 설명·정상 조건: optional Z3 adapter; independent bounded encoding, compare BFS; unsupported operators explicit
- 예외: UNKNOWN/timeout fallback BFS with labels; no misleading solver proof
- 수용 기준: small fixtures solver/oracle agreement; unsupported/timeout tests
- 검증: tests/test_solver.py
- 구현 작업: [T-16](PLAN.md#t-16)

### FR-014 — 추가 CI/CLI 연동
- 중요도: P3 (선택)
- 입력 / 출력: YAML + bounds → report/exit code
- 상세 설명·정상 조건: optional CLI for headless regression; CI example
- 예외: nonzero on fail/unknown; no arbitrary execution
- 수용 기준: run same example via CLI and API, outputs agree
- 검증: tests/test_cli.py
- 구현 작업: [T-17](PLAN.md#t-17)


## 5. DSL, 데이터 모델, 알고리즘 계약
### 5.1 YAML v1 (설계 예시; 아직 파서 없음)
구조화 guard/effects의 expression은 정수/boolean/enum literal, 선언된 변수, 비교, and/or/not, 제한된 +/−만 허용. parser에서 typed AST로 변환한다. action은 actor와 유한 params를 가진다. 여러 효과는 이전 snapshot으로 평가 후 원자 적용; 동일 대상 multiwrite는 compile error. 조건부 effect는 명시 if. 사용자 지정 contribution은 보상과 독립 ledger이며 actor/항목별 비음수 정수. meta action은 contribution 0, 정상 trace 판정은 사용자가 선언한 normal_actions 또는 명시 golden paths; 일반 행동이라는 이유만으로 자동 정상 분류 금지. normal policy는 별도 버전 고정. reward와 state는 분리해 trace에 기록. 모든 정수 범위 검사; overflow action reject.
```yaml
schema_version: 1
id: club-attendance
actors: [member]
state:
  joined: {type: bool, initial: false}
  attended_in_membership: {type: bool, initial: false}
  lifetime_attended: {type: bool, initial: false}
reward: {min: 0, max: 1000, initial: 0}
contribution:
  attended: {min: 0, max: 10, initial: 0}
actions:
  - id: join
    guard: "not joined"
    effects: [{set: joined, value: true}, {set: attended_in_membership, value: false}]
  - id: leave
    guard: "joined"
    effects: [{set: joined, value: false}]
  - id: attend
    guard: "joined"
    effects:
      - {add_reward: 10}
      - {if: "not attended_in_membership", add_reward: 20}
      - {set: attended_in_membership, value: true}
      - {set: lifetime_attended, value: true}
      - {add_contribution: attended, value: 1}
normal_actions: [join, attend]
invariants: ["reward >= 0"]
```
정상 join+attend×3 = 50, 악용 join+attend+leave+join+attend+leave+join+attend = 90, 기여 3, gap 40. 기본 D=8. patch: 보너스 조건을 not lifetime_attended로 변경하면 동일 pair 50/50; 이는 설계상 수기 oracle이며 실행 증거 아님. Patch engine은 explicit allowlist에 있는 lifetime guard 대체만 허용; 새로운 flag를 만들 때 비용·초기화·업데이트를 별도 edit로 세고 validated AST만 채택. example golden에는 1회/3회 정상 및 legitimate rejoin 경로 포함; 후자는 기대 reward를 설계자가 명시한다(정상 baseline에서 재가입 보너스를 의도하지 않은 경우에만 이 패치 적합). 여러 actor는 독립 actor-scoped state를 명시; 동일 actor/context 비교 및 shared vars/actor schedule을 signature에 포함. 모델 v1은 유한 enum/bool/int, 외부 I/O/실제 시간 없음. step count 기준으로 실제 시간·비용을 대변하지 않는다.
### 5.2 탐색
State=(all variables, actor-scoped flags, reward, contribution vector, terminal/context, normal-prefix flag). BFS depth≤D; state memo key에 depth 또는 최소 depth와 trace/normal classification을 포함해 미래 동등성 유지. 동일 최종 context(사용자가 지정한 relevant final state; membership transient flags 제외 가능), actor, 초기 state hash, contribution vector에 대해 정상 trace의 최고 reward와 비정상 trace의 최고 reward를 비교; baseline 정책은 기본 '최고 정상 reward'로 고정하여 정상 자체의 다양한 보상 허용. 동일 signature에서 normal/non-normal 구분과 reference 존재 여부를 보존하며, baseline reward 자체는 signature에 포함하지 않는다. 비교 대상 final-context 필드는 모델에서 명시하며, 출석 예시의 경우 joined=true만 비교하고 보너스 스코프 관련 flag는 제외한다. 별도 baseline 정책을 구현한다면 사용자 선택과 범위를 report에 명시한다. 위 예에서는 최고 정상 reward=50. 기여를 정규화/합산하여 서로 다른 유형을 섞지 않는다. prefix normal 여부 포함하여 state merge 시 baseline 소실 방지. 정상 reference path가 없으면 no comparable baseline; 별도 invariant violation만 보고. endpoint에서 비교하고 필요하면 terminal constraint 지정. gap=max(0,R_exploit−R_normal), ratio=gap/max(1,abs(R_normal)), score=gap(동일 프로젝트 내) 우선 정렬, ratio·짧은 trace·stable lex ID tie break. 비교 가능한 pair 수, visited, depth, cutoff 이유, bounds 기록. D/S/time/cancel → PARTIAL; exhaustive within bound만 COMPLETE. D에 도달하는 것은 정의된 scope 완료이지 예산 cutoff가 아님. BFS는 상태 그래프 전체가 아니라 명시 범위. property tests는 unpruned path enumeration으로 작은 모델 cross-check.
### 5.3 Replay / Blame
transition log: step, action, actor, guard eval, effect/rule stable IDs, before/after, reward delta, contribution delta. reward ledger를 rule별 합산하여 pair difference waterfall 표시; 간접 상태 조건은 dependency graph로 별도 표시. 원본 trace 삭제 기반 delta debugging 후 양쪽 replay, same signature & gap>0 & valid normal 유지할 때만 축소; 1-minimal은 각 단일 삭제 불가를 의미하고 전역 최소 아님. 추가 counterfactual은 명시적 ablation의 결과이지 원인 증명 아님.
### 5.4 Patch / Verification
허용 mutation: guard 강화(스코프 boolean), per-actor/per-lifetime cap/flag, 중복 지급 조건 차단, 제한된 상수 변경; immutable AST diff, edit cost=변경 AST node 수(+추가 변수/효과). 후보 max 200. golden expected allowed/reward/contribution은 최초 설계 의도와 함께 고정. collateral = failed golden fraction 및 sum absolute reward delta(차단은 별도). objective vector (residual max gap, collateral, edit cost), collateral은 (failed golden count, sum absolute reward delta)의 사전식 비교 쌍으로 정의한다(거부/기여·상태 차이는 failed count에 포함하고 별도 지표로 표시). dominance는 세 목적 모두 ≤이고 하나 이상 <인 경우, 동일 벡터는 stable hash tie로 정렬하되 서로 다른 AST 후보를 잃지 않는다. 빈 비교군/미완료 탐색은 residual gap=0으로 대체하지 않는다. 비교 시 동일 bounds/golden; incomplete candidate는 검증된 frontier와 분리. 현재 baseline보다 추가 불변식 위반은 hard reject; 후보 생성은 자동, 적용은 사람 명시 승인. Verify: schema validity, 모든 golden exact match, 이전 witness 차단 또는 gap=0, fresh hunt COMPLETE with no gap/invariant violation, no new failures. PASS는 명시한 bounds에 한정; FAIL(실제 반례 또는 golden 실패), INCONCLUSIVE(증거 부족/timeout/partial/no baseline coverage)이며 차단된 trace를 성공적으로 무효화했다는 의미와 전체 안전 판정은 구분. 후보가 없으면 정직하게 보고. Z3는 선택적 교차검증으로만; solver의 UNKNOWN은 안전이 아님.

## 6. 시스템 / 기술
React + TypeScript + Vite (desktop UI, typed API), Monaco editor(대안 accessible textarea fallback), React Flow(대안 simple SVG), FastAPI/Pydantic(Python 3.11, typed schemas), PyYAML SafeLoader+Lark 또는 제한 parser, SQLite stdlib(local single user, migration), pytest/Hypothesis/Ruff/mypy, Vitest/ESLint/Playwright. 별도 worker process로 CPU-bound analysis, API는 job status poll; UI abort/cancel. Z3 optional, NetworkX optional for graph helpers, Ollama optional local adapter (LLM 학습 없음); Pydantic AI는 구조화 출력 복잡도가 정당화될 때만. 선택 이유: Python 알고리즘 검증/타입, React IDE interaction, SQLite 재현 가능한 local setup. 대안 Next.js+remote database/Node-only engine은 초기 운영 복잡도 또는 Python solver 연계 때문에 보류. 모든 버전/라이선스는 실제 설치 후 lock/inventory. 직접 구현: DSL semantics, transition, signature grouping/pair, witness reduction, patch grammar/ranking, regression verdict/provenance. 외부 UI/parser/solver는 도구로 명시.
```
frontend/src/{api,components,screens,state}
backend/rulebreak/{dsl,engine,search,blame,patch,verify,graph,report,api,storage,worker}
tests/{unit,integration,oracle}
frontend/tests/e2e/
examples/
docs/evidence/
```
Core → no I/O; API/storage/worker call core; frontend receives typed DTO. CLI optional calls core. Dependency graph derived from AST.
### 데이터 모델 (SQLite, schema migration)
Project(id,name,created_at), Revision(id,project_id,parent_id,canonical_ast,original_yaml,sha256,schema_version,normal_policy,created_at), Scenario(id,revision_id,trace,expected_state/reward/contribution/allowed), Run(id,revision_id,kind,bounds,seed,engine_version,status,visited,cutoff,started_at,finished_at,result_hash), Trace(id,run_id,steps,signature,totals), Pair(id,run_id,normal_trace_id,exploit_trace_id,gap,score), Patch(id,run_id,base_revision_id,ast_diff,candidate_hash,metrics,search_status), Verification(id,patch_id,run_id,golden_results,old_pairs,fresh_search,verdict), Report(schema_version,revision_hash,run_ids,config,results,limitations). JSON fields typed; FKs and transactions; immutable completed versions/run snapshots; no user PII. draft client state transient; persistent only explicit save. cache keyed by canonical AST+normal policy+engine+settings; no stale verification. Job state QUEUED/RUNNING/COMPLETE/PARTIAL/FAILED/CANCELLED; verification verdict separate.
### API v1 proposed
| Method/path | Input → output |
|---|---|
| POST /api/v1/projects; GET /projects | name → project; list |
| POST /projects/{id}/revisions; GET /revisions/{id} | draft + parent → immutable revision; retrieve |
| POST /validate | YAML → AST/diagnostics |
| POST /draft | text + provider selection → candidates/questions |
| POST /interpretations/compare | ASTs + trace → first divergence |
| POST /simulate | revision + actions → trace |
| POST /runs/hunt | revision + bounds → job id (202) |
| POST /runs/patch | pair + settings + golden set → job id |
| POST /runs/verify | patch id + bounds + golden set → job id |
| GET /runs/{id}; POST /runs/{id}/cancel | status/results; cancellation |
| GET /pairs/{id}; GET /revisions/{id}/graph | replay/graph |
| POST /patches/{id}/apply; POST /revisions/{id}/restore | expected parent → new revision; verified patch only |
| GET /runs/{id}/report?format=json/md | versioned report/export |
Actual prefix /api/v1 all rows; JSON typed. 400 invalid YAML/schema, 404 missing, 409 stale/invalid transition, 413 oversized, 422 invalid API body, 429 capacity, 500 generic internal; errors {code,message,path,details,request_id} sanitized. Poll backoff; stale run UI labels. GET must not mutate. local-only by default, no public deployment assumed.
## 7. Bounds, risk and excluded scope
Default max depth 8 (config cap 16), max unique states 50k (cap 200k), hunt 10s (cap 60s), patch 200 candidates/30s aggregate (cap 500/120s), YAML 256KiB, depth 32, aliases rejected, actors≤4, actions≤32, enum≤16, integer finite bounds. Test on recorded hardware; caps are initial decision not measured performance. Cancel worker/process after grace, partial report no safe label. State explosion (full oracle and conservative pruning), fairness definition domain dependent (explicit contribution/normal policy), semantic ambiguity (candidate selection), patch false confidence (fresh same scope plus golden, disclose bounds), licensing (inventory), dependency/offline (manual UI fallback). Security: malicious YAML no code execution, rate/resource limits, no upload to external AI by default. No unrestricted Python rules, actual exploitation, networked real systems, generalized formal proof, multi-tenancy/auth, real-time multiplayer, cloud mandatory, AI model training, video/sensor. Future: symbolic backend, CLI/CI, wider DSL, rule libraries. 
## 8. Decisions / change log
2026-12-04 D-01 repo identity inferred from freshly created rulebreaker and most recent RuleBreak discussion; no core code. D-02 local deterministic Python + React stack, SQLite, bounded BFS first; Z3 optional instead of solver-first for auditable oracle. D-03 structured YAML with explicit fairness signature and normal policy; no unconstrained natural language execution. D-04 desktop 10 screens; source wireframe not recovered. D-05 license MIT recommended, owner confirmation/compatible licenses required before release. D-06 three synthetic fixtures, numeric limits, and coverage chosen as measurable internal engineering defaults, not user-approved facts or measured results. Changes require reason, alternative, impact IDs, date, approval if core, and synchronized PLAN/PROGRESS/EVALUATION.
2026-12-04 D-10. 소유자가 직접 작성한 코드·문서의 MIT License와 2026 Junsuk Lee 저작권 고지를 확정했다. NFR-003·SEC-002의 전수조사 및 산출물 기준은 AGENTS §6, PLAN T-15 및 RUBRIC의 라이선스 완료 증거를 따른다. 외부 구성 요소에는 원래 조건이 적용된다.

## 2026-12-04 · 보드게임 검증 확장

FR-005의 bounded 탐색에 종료 조건을 명시한 모델의 교착·강제 순환 관찰을 추가했다. FR-004의 시뮬레이터로 증인을 재생하고 FR-012 검증에서 남은 진행 경고를 검토 사유로 반환한다. 기존 동일 기여 보상 비교와 24개 필수 요구의 채점 기준은 유지한다. 반례를 찾기 위한 물리 상태와 범위는 [알고리즘 설명](docs/algorithms.md), 외부 규칙에 대한 수용 결과는 [보드게임 평가](benchmarks/reports/boardgames.md)에 기록했다.

## 보드게임 의미 검증 · 추가 사용자 계약

2026-12-04의 추가 요청에 따라 규칙 단독, 사용자 설계 의도, 정상 기준 비교를 지원한다. 반례에는 실제로 실행된 행동, 허용·거부, 상태와 소스 위치를 제공한다. 진행을 막는 수정, 조사하지 않은 상태에 대한 안전 판정, 기준 모델을 사용한 결과의 단독 분석 귀속은 허용하지 않는다. 추가 성능 목표와 분모는 [GOAL](GOAL.md)에 고정한다.

## 2026-12-04 · V2 의미 검증

기존 실행기의 불변 상태와 원자적 전이를 사용한다. 모델의 `obligations` 또는 독립 `SemanticRequest`가 상태 술어, 전이 관계, 권한, 자원 합산, 행동 제한, 응답 기한, 도달 가능성과 진행 의무를 표현한다. 근거·범위·확실성·원문 위치는 반례에 붙는다. 시간 의무의 기억 상태, 기준 모델의 대응 상태도 탐색 키에 포함한다. 실행 상태와 의무를 함께 검사하는 BFS 및 닫힌 강결합요소의 증명을 사용한다. 참조 판본에서 일치해야 하는 관측과 허용 차이를 지정한다. 설정하지 않은 일치 조건은 추가 확인 대상으로 제시한다.

Studio는 `/api/v1/semantic/analyze`, `/replay`, `/repair`에 같은 조건을 전달한다. 편집하거나 조건을 바꾸면 이전 결과는 숨긴다. 수정 탐색은 모델 자체의 의무를 유지하면서 실행 식을 변경하고 도달 그래프와 보호 동작을 검사한다. 미완료 상태는 성공 후보에서 제외한다. 구체적인 성능 및 미지원 범위는 V2 평가에 따른다.

## 전환 전 V2의 구조화 규칙 작성 및 YAML · 2026-12-04

Rule Studio의 폼과 YAML은 같은 Model을 직렬화하고 같은 서버 컴파일러에서 이름, 타입, 실행 가능한 조건을 검사한다. 논리적 의무 위반은 분석 결과로 제공한다. 당시 V2의 필수 흐름에는 빈 프로젝트 생성, 역할과 초기 배치 설정, 조건·효과·설계 의도·종료 규칙 작성, 검증, 원인 이동, 반례 재생, 자동 수정·보존 검사, 버전 저장·복원과 내보내기가 포함됐다. 자연어 초안과 언어 실험은 별도로 기록했다. [전환 전 V2 출시 조건](GOAL_V2.md#previous-v2-release)

공유 상태와 참여자별 상태의 기본값 위에 참여자별 초기 배치를 적용한다. 목록 순서로 평가하는 승패 규칙은 조건에 해당하는 참여자를 찾는다. 승리는 해당 참여자들이 승리하고 나머지가 패배한다. 패배 규칙은 그 반대이며 무승부 규칙은 전체에 적용된다. 첫 번째 일치 규칙이 게임을 종료한다. 기존 terminal 식에 의한 개별 종료도 지원한다.

## 2026-12-05 · C 모드의 추가 상태 관측

Studio의 정상 판본 비교는 보존 의무를 검사한 뒤, 같은 탐색에서 실제로 시도한 수의 상태 차이를 별도 목록에 표시한다. 사용자는 자동 관측, 모든 대응 필드 비교, 추가 관측 끄기 중에서 선택할 수 있다. API 요청에서 `state_observation_mode`를 생략하면 기존 동작을 사용한다. 두 판본에서 대응되는 참여자와 필드, 각 수의 허용 여부, 행동 전후 값으로 관측을 재생한다. 사용자가 허용한 필드는 제외한다. 한쪽만 허용한 행동의 효과도 관찰할 수 있으며 해당 권한 차이를 사용자가 허용하면 이 경로의 추가 보고를 생략한다. 보존 의무의 판정과 추가 관측의 수집 한도는 각각 표시한다.
