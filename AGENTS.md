# AGENTS.md — RuleBreak 개발 헌장

## 제출 준비 작업 기준

제품 `4dd5ba2`와 행사 평가 `74fdb46`을 보존한다. UI 개편 전 제출 준비 기준점은 `60e73866155254475ad7780793df249379377948`이다. 당시 UI 작업에서는 [지원 범위](docs/submission-preparation/PRODUCT_SCOPE.md)와 [화면 인수인계](docs/submission-preparation/UIUX_HANDOFF.md)를 사용했다. 과거 실험을 재개할 때는 해당 판본의 아래 지침과 동결 계약을 적용하고, [재현에 필요한 Git 객체](docs/submission-preparation/reproduction/README.md)를 확인한다.

## 0. 2026-12-04 설계 당시의 제품 범위

2026-12-04 소유자 결정. RuleBreak는 사용자가 모델링한 보드게임과 가상 규칙을 로컬에서 실행하고 조사하는 **오프라인 규칙 디버깅 IDE**다. 프로젝트·보드게임 예제 → 폼/YAML 작성·규칙서 → DSL 검증·시뮬레이션 → 규칙 단독(A)·명시적 설계 의도(B) 분석 → 원인·의존성 그래프·반례 재생 → 판본·보고서를 한 제품 흐름으로 연결한다. 실제 서비스나 계정에 대한 분석은 다루지 않는다.

자연어와 초안, LLM·Ollama, 자동 수정 생성·순위화·패치·수정 보존 검증·Patch Lab은 현행 제품에서 제외한다. 기존 데이터·벤치마크·계약·결과와 차단 근거는 재현할 수 있도록 보존한다. 탐지 성능 최적화와 독립 최종 게임은 후속 평가에서 다룬다. 이번 범위의 수용 조건은 [제품 목표](GOAL_V2.md)와 [현행 명세](SPEC.md)에서 확인한다.

## 1. 문서 우선순위 / 재개
상위 시스템/사용자 지시 우선. 행동 규칙은 이 파일, 요구사항은 [SPEC](SPEC.md), 작업/의존성은 [PLAN](PLAN.md), 점수/차단은 [RUBRIC](RUBRIC.md), 현 상태는 [PROGRESS](PROGRESS.md), 증거 이력은 [EVALUATION](EVALUATION.md), 외부 사용법은 [README](README.md). 실제 코드/실행 결과가 상태의 근거이며 SPEC과 다르면 버그 또는 명시적 변경 요청이지 자동 승인 아님. 충돌은 기록하고 해결.
새 세션에서 이전 판단을 복원할 때 아래 순서를 활용한다. 같은 작업의 문맥을 이어갈 때는 직전 체크포인트, 변경된 파일과 실패 근거를 먼저 확인하고, 바뀐 전제와 관련된 문서만 다시 읽는다.
1. AGENTS.md 확인
2. SPEC.md 요구사항 확인
3. PLAN.md 작업과 의존성 확인
4. RUBRIC.md 품질 기준 확인
5. PROGRESS.md 상태와 다음 작업 확인
6. EVALUATION.md 최근 평가와 미해결 문제 확인
7. 실제 코드 및 `git status --short; git branch --show-current; git log -5 --oneline` 확인
8. 문서-코드 불일치·환경·미커밋 변경 확인
9. 의존성 충족된 가장 높은 우선순위 미완료 작업 착수. 중복 구현하지 않는다.

## 2. 필수 자율 루프
1. 현재 상태 및 관리 문서 확인
2. 미완료 작업과 문제점 파악
3. 개선 우선순위 결정
4. 실제 코드 구현 및 수정
5. 프로그램 실행
6. 테스트 및 사용자 시나리오 검증
7. 비판적 자체 평가
8. 발견된 문제 수정
9. 회귀 테스트
10. PROGRESS.md 및 EVALUATION.md 업데이트
11. 완료 조건 확인
12. 미충족 시 반복
문제별로 실패를 재현하고 영향 모듈의 회귀부터 실행한다. 단계 통합·안정 커밋·최종 검증에는 전체 관련 회귀를 실행한다. 원본 로그와 벤치마크 JSON을 보존하고 결과 비교에는 분모·실패 ID·시간·잔여 목표를 사용한다. 각 반복에서 가장 작은 검증 가능한 작업을 완료한다. 계획 작성, 첫 구현, 빌드 성공만으로 종료하지 않는다. 실패 테스트 삭제/skip/xfail/threshold 약화, golden 결과 변경으로 오류 숨기기, 평가 기준 완화, 조작된 로그/스크린샷/점수 금지. 테스트 수정은 실제 사양 변경 또는 테스트 자체 결함의 근거를 남기고 이전 증거 보존. 해결 불가능한 blocker가 있으면 대안을 실험하고 결과 기록 후 필요한 최소 사용자 질문만 남긴다. 예산/권한 종료는 미완료 checkpoint로 표시하며 성공으로 바꾸지 않는다.

## 3. 구조·코딩·데이터
- SPEC의 예정 구조 준수. Python core는 FastAPI/SQLite/UI/LLM에 의존하지 않는다. typed dataclass/Pydantic 경계, 순수 전이 함수, deterministic ordering, explicit integer bounds. Ruff format/lint, mypy; 테스트 가능한 작은 모듈, public 함수 docstring, snake_case. Python 3.11 기준 호환 확인.
- TypeScript strict, 함수형 React, PascalCase component, camelCase variables, typed API schema; unknown 검증, no any/ts-ignore 회피. ESLint/Prettier. 비즈니스 규칙을 UI에서 재구현하지 않는다. schema를 OpenAPI에서 생성/검증.
- core/parser, engine, search, patch, verify, graph, report 분리; API와 persistence adapter, frontend screens. fixtures는 examples/, tests는 tests/ 및 frontend/tests, 증거는 docs/evidence/round-N/; 비밀/로컬 DB/빌드 산출물 gitignore. 모든 신규 경로는 PROGRESS에 실제 위치 기록.
- 상태 키는 미래 행동에 영향을 주는 모든 상태(기여 ledger와 scope flag 포함)를 보존. 기준 trace, golden, 후보 결과를 불변 revision/hash와 연결. 한 탐색의 bounds, cutoff, seed, engine version 기록. 미발견과 증명 구분. guard/effects는 atomic snapshot 기반; YAML은 코드가 아닌 데이터.
- UI: 프로젝트·작성·실행·분석·재생·판본·보고서 사이를 이동할 수 있도록 구성한다. 실제 API로 연결, 키보드/명암/라벨, loading/error/empty/cancel/partial 상태, destructive action 확인 및 undo/restore. 위험 표시는 색+문자. 1280/1440 desktop 우선; 모바일 별도 제품 범위 제외.
- 오류: typed code + actionable message + field path/source span; stack/secret 노출 금지; invalid patch/draft는 저장된 버전을 손상하지 않음. TIMEOUT/CANCELLED/PARTIAL/INCONCLUSIVE를 PASS로 변환 금지.
- 보안: safe YAML with size/depth/alias/duplicate limits, AST whitelist, no eval/exec, shell injection·path traversal 방지, worker budgets; loopback default, explicit CORS, local storage, 최소 로그. 모델 서버 없이 오프라인 분석. 사용자 원문·비밀 외부 전송 금지. 인증·다중 사용자·외부 배포는 승인 필요.
- OSS: dependency pin/lock, 공식 URL/버전/라이선스 및 재사용 범위/수정 내역을 README/THIRD_PARTY_NOTICES 또는 REFERENCES에 기록. 코드/모델/폰트/asset도 포함. 출처 불명 또는 비호환 라이선스 사용 금지. 직접 개발 vs 라이브러리 구분. 프로젝트 MIT 적용과 외부 구성 요소별 검토에는 §6을 적용한다. 공개 전 license/secret audit 필수.

## 4. Git / 테스트 / 검토
- main 안정 상태 유지; feature/<task-id>-name 또는 codex/dev 작업 브랜치. git diff 확인, 사용자 작업 덮어쓰기 금지. 작은 의미 있는 커밋 `feat(T-05): ...`, `test(T-05): ...`, docs; force push/reset --hard/무단 삭제 금지. 원격 main 병합/공개 범위 확대/유료 배포/제출은 사용자 확인. 로컬 개발·테스트·작은 의존성 추가는 자율.
- 구현 전 재현 테스트/수용 기준 확인. 단위, 독립 oracle/property, integration, UI Playwright, 보안, 성능, clean-clone smoke. 각 요구사항에 테스트 연결. P0/P1 tests skipped/zero collected = 미검증. 핵심 branch coverage 85% 이상; coverage가 정확성을 대체하지 않음.
- 예정 명령은 PLAN의 품질 gate 참조. 실제 commands가 달라지면 이유와 README/PLAN 함께 업데이트. 기록: 커밋/dirty hash, 환경, 명령, exit code, pass/fail/skip, log 경로, bounds, seed, 브라우저 viewport. 실제 launch 및 E2E 확인. fixture는 synthetic과 real 실행 결과를 구분.
- 독립 서브에이전트가 사용 가능하면 DSL/검색 oracle, UI, 보안/라이선스, rubric 채점을 읽기 전용 독립 검토로 분리. 쓰기 병렬 작업은 서로 다른 파일/branch/worktree, API 계약 선행, 메인 에이전트가 통합 및 회귀. 독립 에이전트 미지원이면 별도 검토 패스로 표시(독립이라고 부르지 않음).
- 요구사항 변경, 제품 핵심 목표/DSL 의미/보안 경계/평가 배점/필수 범위 축소, 삭제·라이선스·유료 서비스·공개 배포 등 되돌리기 어렵거나 영향 큰 결정만 사용자 확인. 기술적 대안/가역적 개선은 결정 로그에 이유·대안·영향 기록. 외부 서비스 없이 진행 가능한 작업을 우선한다.

## 5. 기록/완료
PROGRESS: 작업 단위·세션 종료마다 상태, 실제 파일/테스트, verified count, 다음 작업, blocker 업데이트. EVALUATION: 매 품질 gate 및 수정-재검증 주기 append-only; 기존 round 덮어쓰기 금지(오류는 정정 추가). SPEC/PLAN 변경은 changelog와 downstream 영향 기록; RUBRIC은 사용자 승인 없이는 변경 금지. README는 실제 실행 가능 내용만.
현재 범위의 완료는 포함된 기능의 실제 실행, 오류·중단 상태의 정확성, 오프라인 통합 흐름과 회귀 증거로 판정한다. 설치·보안·라이선스·패키지 결과는 검증한 커밋과 함께 기록한다. 기존 평가 점수는 해당 당시의 기준에 귀속한다. 미검증 항목이 있으면 체크포인트와 다음 검사를 남긴다. 제출 예정 2026-12-06 23:59 KST; 제출 행위 자체는 하지 않는다.
## 6. 외부 구성 요소와 라이선스

- 프로젝트 소유자가 정한 자체 저작물의 라이선스는 MIT, 저작권 표기는 `Copyright (c) 2026 Junsuk Lee`다. 루트 LICENSE 및 패키지별 사본을 유지한다. 외부 코드, 파일에 포함된 하위 구성 요소, 모델, 데이터, 폰트, 이미지, 원본 고지에는 각 권리자의 조건을 유지한다.
- 라이브러리 추가·갱신 전 직접/간접 관계, 사용 위치, 공식 저장소와 정확한 릴리스, 권리자 원문, SPDX 식, 배포 파일, 수정을 확인한다. npm 무결성 또는 공식 Python 배포본의 해시를 확인하고 실제 배포 원본 안의 LICENSE·COPYING·NOTICE·파일 헤더까지 읽는다. 메타데이터와 원문이 다르면 차이와 판정 근거를 남긴다. 작성자·유지보수자를 근거 없이 권리자로 기재하지 않는다.
- 의존성 증거는 `docs/third-party/{python,npm}.json`, 도구·Actions·모델·에셋은 `docs/third-party/tools.json`, 원문은 `LICENSES/`에 기록한다. `REFERENCES.md`에서 의존성 사용, 복사·변경, 알고리즘 참고, 문서 참고, 직접 작성 범위를 구분한다. 외부 파일을 복사·수정했다면 원위치·버전·해시·변경 부분·기존 고지·재배포 의무를 함께 기록한다.
- MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, ISC 등 정책에 명시된 허용적 조건을 우선한다. GPL·AGPL·LGPL·MPL·SSPL·비상업적 조건·독자 라이선스·미확인 권리는 자동 채택하지 않는다. 기존 검토는 기록한 버전, 아카이브, 사용 위치 및 산출물에만 적용한다. 서로 다른 SPDX 선택지, 추가 약관, 예외 또는 배포 형태가 바뀌면 다시 검토한다. 권한 확인이나 조건 변경이 필요한 경우 소유자의 결정을 기록한 뒤 진행한다.
- Ollama 실행 파일과 각 모델 가중치는 별도 구성 요소다. 배포될 모델이 생기면 실제 모델 이름·태그·digest·원본 모델 카드·라이선스·재배포/사용 제한·추가 고지를 별도로 확인한다. 외부 모델을 새 의존성처럼 검증하지 않은 채 다운로드하거나 번들에 넣지 않는다.
- 변경 후 `scripts/oss_inventory.py`로 표를 갱신하고 `--check`로 검증한다. 릴리스에서는 실제 브라우저 빌드, Python wheel/sdist, 해당 커밋의 소스 ZIP을 검사한다. 새 버전의 원본과 일치하지 않는 고지, 미심사 조건, 원저작자 표시 유실 또는 ZIP 누락이 있으면 릴리스를 차단하고 근거를 PROGRESS/EVALUATION에 기록한다.

## 7. 후속 성능 연구의 재개 지침

[GOAL](GOAL.md), [ITERATIONS](ITERATIONS.md)와 실제 평가 코드를 확인한다. 공개 V1 182회, V2 규칙 단독·독립 설계 의도 각 162회의 입력과 분모를 구별한다. A 전체 양성과 사전 인증 양성을 함께 보고한다. 두 모드에서 위반 조건·원인·독립 재생을 검사한다. 고정 판정에 맞추어 원본 경고 의미·기능 테스트·분모를 변경하지 않는다. 구현 프로세스는 새 봉인 세트, 평가용 개별 정답과 변이 위치를 읽지 않는다. 6 nimmt!와 로스트 시티는 회귀용이다. 새 최종 평가는 개발 게이트를 충족한 고정 제품에 한 번 실시한다. 사용자가 준 조건, 조건부·전체 탐색의 범위, 실패한 실험, 보호 시나리오가 없는 경우를 기록한다.

## 8. 추론 최적화 단계의 공통 규칙

- 제품 `ceb8405`, 보고서 `958d1fe`, 기준선 브랜치 `feature/ab-baseline-2026-12-05`와 원시 예측·채점·로그를 보존한다. 최적화는 별도 브랜치에서 진행한다. C 모드, 참조 판본을 받는 제품 입력·실행 경로를 복원하지 않는다.
- E0 공식 506회의 데이터·라벨·분할·분모·적격성·채점기·탐색 예산·게이트를 임의 변경하지 않는다. E1 위험, E2 채택 계약과 제안은 별도 조건으로 보고한다. 게임명·사례 ID·특정 변수명·고정 좌표에 의존하는 탐지/귀속 하드코딩을 금한다.
- 평가자의 정답, 정상 원본, 변이 위치, 보호 시나리오와 채점기를 제품 엔진·worker의 읽기 경계 밖에 둔다. 수집 전에 분할·판정·해시를 동결한다. 개발 분할에서만 가설·임계값을 수정한다. 검증·공개 최종 사례별 튜닝을 금한다. 신규 봉인 3게임은 원래 개발·검증 게이트를 독립 확인한 후 관리자가 고정 후보로 한 번 개봉하는 절차를 따른다.
- 확정에는 명시 의무 또는 필연적 모순과 검산 가능한 증거가 필요하다. 불완전 탐색을 완전으로 표시하지 않는다. 합법·거부·면제를 포함한 정상 동작, 기존 정확한 표적·원인·반례를 회귀로 보존한다. 이전 적중 손실을 신규 적중으로 상계하지 않는다.
- §6에 따라 외부 코드와 참고 알고리즘의 출처·버전·라이선스·재사용/수정 범위를 기록한다. 미실행 실험은 미측정으로 표시한다. 문서·테스트 작성, 판정 불가, 봉인 상태에서 수치를 추정하지 않는다.
- 단계마다 실패 분석 → 개선 가설 → 독립 테스트 → 구현 → 개발 벤치마크 → 결과 분석 → 수정 → 재평가 → 채택 또는 롤백을 반복한다. 첫 구현에서 종료하지 않는다. 실패 실험도 원시 자료와 이유를 남긴다. 후보를 동결한 뒤 주요 회귀를 실행하고 채택 또는 롤백 근거 및 커밋을 남긴다. [단계 계획](docs/optimization/2026-12-05/OPTIMIZATION_MASTER_PLAN.md) · [실험 대장](docs/optimization/2026-12-05/EXPERIMENT_INDEX.md)

## Phase 1–3 통합 이후의 공통 작업 기준

Phase 4–6은 제품 `b307b887888289d9ab9362a57ac18e11200e1801`에서 분기한다. 원인 분석에는 재생된 증인과 보호 수순을 넘기고, 대칭 가설에는 도달한 형제 수의 실행 근거를 남기며, 명시 계약의 커버리지는 주 탐색의 모니터에서만 집계한다. 기존 E0와 사전등록 E1을 별도로 채점하며 공식 개발·검증 게이트는 미통과이고 신규 3게임은 봉인 상태다. [공통 인터페이스와 분담](docs/optimization/2026-12-05/integration/phase1-3/PHASE4_6_HANDOFF.md)
