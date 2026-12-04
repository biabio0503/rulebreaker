# AGENTS.md — RuleBreak 개발 헌장

## 0. 미션 / 권한
RuleBreak(저장소 이름 rulebreaker)는 동아리·게임·포인트 제도 등 **사용자가 명시적으로 모델링한 가상 규칙**을 악용할 수 있는 행동 조합을 찾아, 동일 기여 대비 보상 차이를 재현하고 정상 행동을 보존하는 패치를 검증하는 로컬 IDE다. 실제 서비스 침투, 실제 계정 조작, 개인정보 수집은 제외한다. 단순 YAML editor나 LLM 조언 도구로 축소하지 않는다. 모델 학습, 영상, 센서, 외부 데이터셋 불필요. 기본 흐름은 완전 오프라인/합성 예시이며 AI는 초안 보조일 뿐이다.
 
## 1. 문서 우선순위 / 재개
상위 시스템/사용자 지시 우선. 행동 규칙은 이 파일, 요구사항은 [SPEC](SPEC.md), 작업/의존성은 [PLAN](PLAN.md), 점수/차단은 [RUBRIC](RUBRIC.md), 현 상태는 [PROGRESS](PROGRESS.md), 증거 이력은 [EVALUATION](EVALUATION.md), 외부 사용법은 [README](README.md). 실제 코드/실행 결과가 상태의 근거이며 SPEC과 다르면 버그 또는 명시적 변경 요청이지 자동 승인 아님. 충돌은 기록하고 해결.
새 세션/컨텍스트 압축/에이전트 교체 시 반드시 순서대로:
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
각 반복에서 가장 작은 검증 가능한 작업을 완료한다. 계획 작성, 첫 구현, 빌드 성공만으로 종료하지 않는다. 실패 테스트 삭제/skip/xfail/threshold 약화, golden 결과 변경으로 오류 숨기기, 평가 기준 완화, 조작된 로그/스크린샷/점수 금지. 테스트 수정은 실제 사양 변경 또는 테스트 자체 결함의 근거를 남기고 이전 증거 보존. 해결 불가능한 blocker가 있으면 대안을 실험하고 결과 기록 후 필요한 최소 사용자 질문만 남긴다. 예산/권한 종료는 미완료 checkpoint로 표시하며 성공으로 바꾸지 않는다.

## 3. 구조·코딩·데이터
- SPEC의 예정 구조 준수. Python core는 FastAPI/SQLite/UI/LLM에 의존하지 않는다. typed dataclass/Pydantic 경계, 순수 전이 함수, deterministic ordering, explicit integer bounds. Ruff format/lint, mypy; 테스트 가능한 작은 모듈, public 함수 docstring, snake_case. Python 3.11 기준 호환 확인.
- TypeScript strict, 함수형 React, PascalCase component, camelCase variables, typed API schema; unknown 검증, no any/ts-ignore 회피. ESLint/Prettier. 비즈니스 규칙을 UI에서 재구현하지 않는다. schema를 OpenAPI에서 생성/검증.
- core/parser, engine, search, patch, verify, graph, report 분리; API와 persistence adapter, frontend screens. fixtures는 examples/, tests는 tests/ 및 frontend/tests, 증거는 docs/evidence/round-N/; 비밀/로컬 DB/빌드 산출물 gitignore. 모든 신규 경로는 PROGRESS에 실제 위치 기록.
- 상태 키는 미래 행동에 영향을 주는 모든 상태(기여 ledger와 scope flag 포함)를 보존. 기준 trace, golden, 후보 결과를 불변 revision/hash와 연결. 한 탐색의 bounds, cutoff, seed, engine version 기록. 미발견과 증명 구분. guard/effects는 atomic snapshot 기반; YAML은 코드가 아닌 데이터.
- UI: 10개 화면, IDE 좌측 탐색/중앙 편집·분석/우측 inspector; 실제 API로 연결, 키보드/명암/라벨, loading/error/empty/cancel/partial 상태, destructive action 확인 및 undo/restore. 위험 표시는 색+문자. 1280/1440 desktop 우선; 모바일 별도 제품 범위 제외.
- 오류: typed code + actionable message + field path/source span; stack/secret 노출 금지; invalid patch/draft는 저장된 버전을 손상하지 않음. TIMEOUT/CANCELLED/PARTIAL/INCONCLUSIVE를 PASS로 변환 금지.
- 보안: safe YAML with size/depth/alias/duplicate limits, AST whitelist, no eval/exec, shell injection·path traversal 방지, worker budgets; loopback default, explicit CORS, local storage, 최소 로그. AI adapter 선택/명시 opt-in, 사용자 원문·비밀 외부 전송 금지. 인증·다중 사용자·외부 배포는 승인 필요.
- OSS: dependency pin/lock, 공식 URL/버전/라이선스 및 재사용 범위/수정 내역을 README/THIRD_PARTY_NOTICES 또는 REFERENCES에 기록. 코드/모델/폰트/asset도 포함. 출처 불명 또는 비호환 라이선스 사용 금지. 직접 개발 vs 라이브러리 구분. 프로젝트 LICENSE 선택은 기존/사용자 승인 확인 후 확정. 공개 전 license/secret audit 필수.

## 4. Git / 테스트 / 검토
- main 안정 상태 유지; feature/<task-id>-name 또는 codex/dev 작업 브랜치. git diff 확인, 사용자 작업 덮어쓰기 금지. 작은 의미 있는 커밋 `feat(T-05): ...`, `test(T-05): ...`, docs; force push/reset --hard/무단 삭제 금지. 원격 main 병합/공개 범위 확대/유료 배포/제출은 사용자 확인. 로컬 개발·테스트·작은 의존성 추가는 자율.
- 구현 전 재현 테스트/수용 기준 확인. 단위, 독립 oracle/property, integration, UI Playwright, 보안, 성능, clean-clone smoke. 각 요구사항에 테스트 연결. P0/P1 tests skipped/zero collected = 미검증. 핵심 branch coverage 85% 이상; coverage가 정확성을 대체하지 않음.
- 예정 명령은 PLAN의 품질 gate 참조. 실제 commands가 달라지면 이유와 README/PLAN 함께 업데이트. 기록: 커밋/dirty hash, 환경, 명령, exit code, pass/fail/skip, log 경로, bounds, seed, 브라우저 viewport. 실제 launch 및 E2E 확인. fixture는 synthetic과 real 실행 결과를 구분.
- 독립 서브에이전트가 사용 가능하면 DSL/검색 oracle, UI, 보안/라이선스, rubric 채점을 읽기 전용 독립 검토로 분리. 쓰기 병렬 작업은 서로 다른 파일/branch/worktree, API 계약 선행, 메인 에이전트가 통합 및 회귀. 독립 에이전트 미지원이면 별도 검토 패스로 표시(독립이라고 부르지 않음).
- 요구사항 변경, 제품 핵심 목표/DSL 의미/보안 경계/평가 배점/필수 범위 축소, 삭제·라이선스·유료 서비스·공개 배포 등 되돌리기 어렵거나 영향 큰 결정만 사용자 확인. 기술적 대안/가역적 개선은 결정 로그에 이유·대안·영향 기록. 외부 서비스 없이 진행 가능한 작업을 우선한다.

## 5. 기록/완료
PROGRESS: 작업 단위·세션 종료마다 상태, 실제 파일/테스트, verified count, 다음 작업, blocker 업데이트. EVALUATION: 매 품질 gate 및 수정-재검증 주기 append-only; 기존 round 덮어쓰기 금지(오류는 정정 추가). SPEC/PLAN 변경은 changelog와 downstream 영향 기록; RUBRIC은 사용자 승인 없이는 변경 금지. README는 실제 실행 가능 내용만.
완료는 RUBRIC 모든 hard gate, 필수 요구사항 및 P0/P1 작업 VERIFIED, 세 영역 각각 ≥90의 증거 기반 점수, clean clone 실행, 회귀/E2E/보안/라이선스/제출 ZIP 검증 충족 시. 선택 기능은 미구현이면 명시. 미충족 또는 blocker면 DONE 금지, checkpoint 남김. 제출 예정 2026-12-06 23:59 KST; 제출 행위 자체는 하지 않는다.