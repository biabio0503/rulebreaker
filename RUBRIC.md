# RuleBreak 품질 판정 기준

## 현재 판정 대상 · 2026-12-04 소유자 범위 변경

오프라인 규칙 디버깅 IDE의 실제 사용자 흐름을 판정한다. 이 섹션은 현 단계의 증거 기준을 정하며 이전 평가의 배점·측정값·분모는 아래에 보존한다.

| 판정 대상 | 필요한 실행 증거 |
|---|---|
| 작성과 읽기 | 빈 프로젝트 및 보드게임 예제에서 폼·YAML 왕복, 파일 교환, 규칙서 표시와 입력 오류 복구 |
| 실행과 분석 | 같은 판본의 합법·거부 행동 시뮬레이션, 규칙 단독·설계 의도·정상 기준의 서로 다른 입력과 결과, 범위와 중단 사유 |
| 설명과 재현 | 원인 규칙의 소스, 의존성 그래프, 반례의 참여자·행동·전후 상태와 재생 결과 대조 |
| 사용 기록과 재현성 | 사용자가 직접 바꾼 판본의 저장·비교·복원, 보고서, 오프라인 브라우저 흐름과 설치·회귀 기록 |

자연어·초안·LLM·Ollama·자동 수정·순위화·패치·수정 보존·Patch Lab은 이번 제품 판정에서 제외한다. 제거된 기능이나 미실행 검사를 통과로 집계하지 않는다. 이전 A/B/C 탐지율 및 정밀도·오탐 목표는 후속 독립 성능평가의 기준으로 남긴다. 현재 범위의 합격 여부는 연결된 실행 증거로 판단한다. [현행 목표](GOAL_V2.md)

---

## 이전 내부 품질 평가 v1 · 고정 배점과 추가 기록

이 기준은 서울과기대 OSS 텀프로젝트의 아이디어/창의성·완성도·난이도 상대평가를 대비하는 자체 기준이며 교수자 공식 세부 배점이 아니다. 각 100점, 목표 각각 ≥90. 공식 등급/상대 순위를 예측하지 않는다.
## 구제품 v1의 점수 부여법
각 세부 항목은 아래 평가 목적과 증거를 기준으로 0–100% 달성률을 산정해 배점에 곱한다(소수 1자리, 영역 합산 후 표시; 통과 판정은 반올림 전). 95–100 탁월: 모든 필수 증거와 수용 기준 충족, 독립/재현 검토 및 예외 검증, 의미 있는 개선 증거. 90–94 매우 우수: 모든 핵심 증거 충족, 경미한 비차단 개선만. 80–89 우수: 주요 기능은 증명되었으나 일부 추가 검증/품질 증거 부족. 70–79 보통: 기능은 실제 작동하나 주요 검증·예외·비교 중 여러 공백. 60–69 미흡: 제한된 경로만 작동, 중요한 근거 부족. 0–59 부족: 핵심 미구현·실패·미검증(미구현/미검증 부분은 0). 각 항목에서 동일 구간을 적용하되 B1은 정확한 비율 공식 적용. 점수와 구간 선택 이유/감점/증거 ID를 round별로 명시. 미실행은 NE(미평가); release 계산 시 입증된 점수만 인정, NE=0 lower bound(NE를 가상의 실측 0으로 기록하지 않음). 
### A1 — 기존 서비스와의 차별성 (30점)
- 목적: 기존 서비스와의 차별성을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: Alloy/TLC/OPA/Z3 공식 비교 및 직접 경쟁 프로젝트 검색, 비교표·실행 evidence; integrated pair/patch/verify flow.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: 공식 비교 및 추가 검색 8 / 기능·범위 비교표 8 / 같은 사례 기반 실행 비교 10 / 한계와 prior art 4점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: 기능 나열만, 세계 최초 주장, 라이브러리 기능 귀속.
- 개선: 동일 fixture로 대조, 유사 연구/제품 추가 조사 및 한계 공개.
- 요구사항 연결: FR-005 FR-008 FR-009 ALG-002 ALG-004.

### A2 — 핵심 아이디어 독창성 (30점)
- 목적: 핵심 아이디어 독창성을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: 기여 signature, 정상 vs 악용 paired witness, patch collateral가 서로 연결된 자체 구현; 3 fixture 및 independent oracle.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: 기여·정상 정의 8 / pair 탐색 자체 구현 및 oracle 10 / 보존형 patch 실제 구현 8 / 다중 사례 연결 4점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: 일반 모델체커 래퍼, LLM 조언만, 가상 UI.
- 개선: 보상형 DSL/기여 policy/정상 보호의 구체적 증거.
- 요구사항 연결: ALG-001 ALG-002 ALG-004 FR-012.

### A3 — 문제 해결 방식 참신함 (25점)
- 목적: 문제 해결 방식 참신함을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: 탐색→최소 trace→blame→Pareto→fresh verification, 모호 해석 비교 실제 작동.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: 최소 재현·blame 6 / 자동 patch 생성·Pareto 7 / fresh regression 7 / 해석 비교 5점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: hardcoded patch, 한 예제 전용, 단순 규칙 lint.
- 개선: 새 사례/negative tests, 알고리즘 비교·제약 설명.
- 요구사항 연결: FR-006 FR-008 FR-012 ALG-003 ALG-005.

### A4 — 실제 사용 가치 (15점)
- 목적: 실제 사용 가치을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: 대상 사용자 3 synthetic use cases, offline first use, actionable report; 사용자 시나리오 관찰(자체/독립 구분).
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: 대상과 사용 문제 3 / 3 사례 실행 6 / 초회 offline 사용 4 / 보고서 및 한계 2점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: 사용 과정 불명확, 입력 전제 누락, 사용자 검증 없는 과장.
- 개선: clean first-run walkthrough, scope와 손실 설명.
- 요구사항 연결: FR-001 FR-003 FR-011 FR-013.

### B1 — 기획 기능 구현율 (25점)
- 목적: 기획 기능 구현율을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: 필수 requirement VERIFIED 수/전체 필수 수 비율 ×25; 하위 P0/P1 미검증 0.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. B1은 예외: 25 × VERIFIED 필수 ID 수 / 전체 필수 ID 수, 점수 구간은 산출 비율 그대로.
- 감점: 작동하지 않는 UI, 임시 데이터, status 부풀림.
- 개선: 모든 ID의 acceptance evidence 및 실제 code/test link.
- 요구사항 연결: ALL mandatory.

### B2 — 안정성 및 예외 (25점)
- 목적: 안정성 및 예외을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: malformed, no baseline, new exploit, stale version, cancelled/timeout, offline and resource tests; no Critical/High.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: invalid input·예외 6 / 정상 보존·새 반례 7 / persistence 및 동시 수정 5 / timeout/cancel/offline 7점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: partial을 safe 표시, crash, data corruption, error 누락.
- 개선: negative tests와 fail closed, worker isolation.
- 요구사항 연결: SEC-001 ALG-005 NFR-002 FR-010.

### B3 — UI/UX (20점)
- 목적: UI/UX을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: 10 실제 화면 및 end-to-end workflow, 1280/1440 screenshots, keyboard focus/error/empty/partial; console logs.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: 10 화면 실제 연결 8 / 핵심 E2E 5 / 2 viewport·layout 4 / keyboard·상태·오류 3점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: static mock, unreadable or disconnected screens.
- 개선: browser replay and polished UX; fix focus/layout.
- 요구사항 연결: UI-001 FR-002 FR-004 FR-005 FR-006 FR-007 FR-008 FR-009 FR-010 FR-011.

### B4 — 테스트 및 검증 (20점)
- 목적: 테스트 및 검증을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: unit/property/oracle/integration/E2E/security/perf clean CI logs; core branch≥85%, regression tests.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: 단위/property 5 / 독립 oracle 5 / API/E2E 5 / security/perf/coverage/CI 5점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: skip/empty suite, only happy path, fake output.
- 개선: independent brute-force oracle, mutation cases, clean run.
- 요구사항 연결: ALG-002 ALG-004 ALG-005 NFR-003.

### B5 — 문서화 및 편의 (10점)
- 목적: 문서화 및 편의을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: fresh clone README commands verified, source/lock/license notices/limits, ZIP smoke, report examples.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: clean run·설치 4 / README/limits/examples 3 / release ZIP/license notices 3점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: fake screenshots/deploy URL, missing references.
- 개선: test instructions on clean env, license inventory, versioned evidence.
- 요구사항 연결: NFR-001 NFR-003 SEC-002.

### C1 — 핵심 알고리즘 및 로직 (30점)
- 목적: 핵심 알고리즘 및 로직을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: typed DSL, transition, bounded BFS pair/oracle, reduction, Pareto, fresh verification; correctness and complexity explanation.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: typed DSL/transition 7 / state search & pair 9 / replay/blame 4 / patch/Pareto 6 / fresh verify 4점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: library/LLM wrapper as own algorithm, unsafe dedup, hardcoded results.
- 개선: oracle, benchmark, state-key proof reasoning and tests.
- 요구사항 연결: ALG-001 ALG-002 ALG-003 ALG-004 ALG-005.

### C2 — 소프트웨어 아키텍처 (25점)
- 목적: 소프트웨어 아키텍처을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: pure core, typed DTO/API, worker isolation, immutable revisions, migrations, deterministic trace; modular tests.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: core separation 7 / API contracts 5 / immutable storage 5 / worker/cancel 5 / deterministic evidence 3점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: UI recomputes engine, global mutable state, inconsistent schema.
- 개선: dependency boundaries, interface contracts and restart tests.
- 요구사항 연결: FR-001 FR-010 NFR-001 SEC-001.

### C3 — 기술적 문제 해결 (25점)
- 목적: 기술적 문제 해결을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: state explosion bounds, ambiguity handling, resource cancel, collateral, regression and no false assurance; evidence of failure fixes.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: state explosion/limits 7 / ambiguity 5 / collateral & new exploit 7 / adverse test and measured fixes 6점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: solver alone, unbounded search, timeout PASS, no negative tests.
- 개선: independent oracle, adversarial cases, recorded before/after metrics.
- 요구사항 연결: FR-003 FR-012 ALG-002 ALG-005 NFR-002.

### C4 — 확장성·유지보수 (20점)
- 목적: 확장성·유지보수을 RuleBreak 실제 산출물로 평가.
- 구체적 만점 기준/필수 증거: typed AST versioning, fixture/plugin adapter interfaces, lock/CI, code lint/types, docs traceability; meaningful modularity.
- 구간별 적용: 위 공통 6개 구간을 이 항목의 필수 증거 충족 수준으로 적용; 90점 이상 비율은 모든 핵심 증거 필수. 핵심 검증 누락은 최대 79%; 핵심 기능 미구현/미검증 부분 0. 95% 이상은 재현/독립 대조까지 충족.
- 세부 증거 배점: typed versioned interfaces 6 / maintainable separation 5 / tests/CI/locks 5 / traceability and contribution 4점. 각 하위 배점은 완전 검증 시 전액, 부분 검증은 검증된 세부 수용 기준의 비율만, 미구현/미검증은 0(NE 별기); 항목 구간 제한도 동시에 적용하고 감점 근거 기록.
- 감점: unnecessary complexity, duplicated logic, unsupported feature claims.
- 개선: stable contracts, tests and contributor docs; optional solver/CLI only if useful.
- 요구사항 연결: NFR-001 NFR-003 SEC-002 ALG-001.

A=A1+A2+A3+A4=100, B=B1+B2+B3+B4+B5=100, C=C1+C2+C3+C4=100.
## 구제품 v1의 완료 차단 조건
- P0/P1 requirement 또는 task 미VERIFIED, core scenario failure, 테스트 failure/skip/zero(필수 범위), core branch coverage <85%, clean clone 실행/빌드/API/E2E 실패.
- Critical/High unresolved(데이터 손실, 보안 취약점, 잘못된 PASS, 재현 불가 핵심 기능, 사용 불가 포함), partial scope 숨김, incorrect baseline/score, 정상 손실 자동 적용.
- 라이선스/출처/저작권 누락, 비호환 또는 미확인 재사용, 공개 repo/README 필수 조건 불충족, secret/개인정보 노출, 제출 ZIP/commit smoke 미검증.
- 점수 조작, 허위 실행 결과, 임의 배점/필수 범위 변경, 테스트 우회, 불필요 복잡성 가점, 외부 라이브러리 자체 성과 주장, 근거 없는 독창성 금지. 
- A/B/C 각 ≥90, 동시에 위 gates 모두 충족. 미검증은 완료 불가. 선택 기능은 미구현 상태 그대로 공개. 독립 리뷰 불가 시 자체 별도 리뷰와 한계 표시(독립 점수 위조 금지).
## 심각도
Critical: secret/실행 injection/데이터 파괴/잘못된 안전 보증; High: 핵심 workflow/수용 기준 실패 또는 정상 보존 오류; Medium: 제한적 기능/UX/성능 문제(핵심 gate 영향 시 High로 상향); Low: 문구·경미한 polish. EVALUATION에서 각 issue ID, req/task, reproduce, evidence, fix, regression 연결.
## 변경 통제
2026-12-04 초기 배점 사용자 지시 반영. 배점, hard gates, 통과 기준, 필수 범위는 사용자 승인 없이 완화 금지. 실제 기능 요구 변경 시 SPEC change log와 영향 기록.
## 2026-12-04 · 소유자가 지정한 라이선스 완료 증거

NFR-003·SEC-002·T-15와 기존 B5·C4 및 배포 차단 조건에 적용한다. 배점 및 통과 문턱은 유지한다. 직접 작성한 부분의 MIT 원문과 패키지 선언, 버전·원문·고지·사용/재배포 범위가 연결된 전수 목록, 변경된 의존성에 대한 실패 검사, 외부 코드·문서·알고리즘·에셋·모델 구분을 확인한다. 빌드 결과와 제출 커밋 ZIP에서 배포 의무가 적용되는 원본 고지를 실제로 검사한 결과가 있어야 한다. 미확인 권리·필요한 승인·누락된 고지는 해결 전까지 배포 성공으로 인정하지 않는다.

## 전환 전 V2의 구조화 입력 검증 · 2026-12-04

당시 V2 평가에서는 빈 프로젝트 작성, 폼·YAML 실행 의미 동등성, 반례·수정·정상 행동 보존 및 오프라인 재검증을 각각 측정했다. 자연어 변환은 당시에 선택 실험이었다. 이 결과와 배점은 전환 전 계약에 귀속한다. [당시 완료 조건](GOAL_V2.md#previous-v2-release)
