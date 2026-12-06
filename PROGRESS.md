# RuleBreak 개발 현황

## 출처·의존성 및 과거 평가 재현 안내 정리 · 2026-12-06

기준 `9564b95`에 반영된 의존성 원장 272개, 프런트엔드 실행 의존성 10개·실제 번들 9개, 증거 PNG 44개와 SIOT 문서 참고 기록을 다시 대조했다. [README](README.md#기술-스택)에 API 타입 생성 도구와 별도 TypeScript 버전을 추가하고, [외부 고지](THIRD_PARTY_NOTICES.md)에 직접 선언한 실행 의존성 Python 4개·프런트엔드 5개를 구분했다. [출처 문서](REFERENCES.md)는 PyYAML·Pydantic과 자체 DSL 구현의 역할, 현재 SVG 구현 위치를 정정했다. 공개 라이선스 자료 링크는 현재 액션 버전이 들어 있는 검토 스냅샷으로 갱신했다.

브랜치 정리 후 [과거 평가 재현 안내](docs/submission-preparation/reproduction/README.md)를 고정 판본 `60e7386`과 필요한 E2 Git 객체를 검사하는 절차로 수정했다. 해당 E2 객체는 현재 공개 브랜치·태그에서 도달할 수 없어 전체 재현에는 이력이 남아 있는 사본이 필요하다. 현재 제품의 설치·CI와 과거 평가 기록의 범위를 구분하고, 기존 평가 수치와 동결 실행기는 보존했다. [검증 범위와 근거](EVALUATION.md#출처의존성-및-과거-평가-재현-안내-정리--2026-12-06) · [커밋별 main CI](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)

## README 실행·검증 안내 보완 · 2026-12-05

[README](README.md)의 개발 검증 명령이 프로젝트 루트를 유지하도록 프론트엔드 명령을 별도 셸로 묶고, CLI 시작 위치와 새 터미널의 Homebrew 경로 설정을 명시했다. 기본 제공 환불 예제와 축소 작성 실습의 행동·계약 수 및 수정 후 판정 차이를 설명했다. 벤치마크 성능 목표와 CI 품질 검사를 구분하고, 완료된 전체 회귀 기록과 현재 main CI 진입점을 추가했다.

전체 회귀의 명시적 기준은 `e4ada2d`의 성공한 macOS CI다. Python 983개·Vitest 61개·Chromium 204개, 핵심 분기 87.70%와 README CLI·빌드·배포 고지·소스 ZIP 검사가 통과했다. 후속 문서 커밋의 상태는 [main CI 이력](https://github.com/biabio0503/rulebreaker/actions/workflows/ci.yml?query=branch%3Amain)에서 해당 커밋으로 확인한다. 변경 파일은 `README.md`, `PROGRESS.md`, `EVALUATION.md`다. [검증과 변경 근거](EVALUATION.md#readme-실행검증-안내-보완--2026-12-05)

## Phase 16 · 규칙 편집기와 설치 안내

구성 요소를 추가하거나 한글 이름을 작성할 때 원문과 임시 입력을 분리했다. 입력 확정, 서버 검증, 판본 저장, 분석, YAML 내보내기의 연결은 [브라우저 회귀](frontend/tests/e2e/form-input-lifecycle.spec.ts)에서 확인한다. 숫자와 조합기에도 [미확정 입력 처리](frontend/src/screens/formDrafts.tsx)를 적용했다. README에는 Apple Silicon Mac의 설치·재실행 순서를 추가했다. [검증 기록과 전후 화면](EVALUATION.md#phase-16--규칙-편집기-입력-검증)

## 2026-12-05 Phase 15 제출 후보

제품 동결본과 Phase 14 문서를 기준으로 제출용 화면 출처와 배포 고지 링크, JSON 내보내기 스키마, 소스 ZIP의 예제 검증 기록기를 보완했다. 후보 `b6c4ef5`를 압축 해제해 Python 983개·프런트 단위 61개·Chromium 194개 회귀를 통과했다. 상세 수치, 최초 실패와 해결, 평가·봉인 보존 및 실행 환경은 [최종 검증 기록](EVALUATION.md#phase-15--최종-제출-회귀)에 있다. 제출 커밋·태그와 ZIP은 [GitHub 릴리스](https://github.com/biabio0503/rulebreaker/releases)에서 확인한다.

## 2026-12-05 Phase 1–3 통합 채택

`b307b88`에서 공개 E0 506행을 다시 실행했다. 기준선의 적중 98건, 엄격 재생 164건, 독립 단계의 원인 일치 31건과 계약 의무 16건을 보존했다. 보충 대칭성 시험의 표적은 4/4, 정상 경고는 1/3이다. 같은 호스트의 P95는 149.36→186.24ms였다. Python 899개, 브라우저 144개, 프론트 단위 46개가 통과했다. [회귀 기록](docs/optimization/2026-12-05/integration/phase1-3/REGRESSION_REPORT.md) · [다음 단계 기준](docs/optimization/2026-12-05/integration/phase1-3/PHASE4_6_HANDOFF.md)

## 2026-12-05 Phase 1 원인 규칙 추론

제품 `8a7ac87`에서 공개 탐지 98건 중 원인 일치가 15→31건으로 증가했다. 기존 정확 원인 15개, 탐지와 독립 반례는 모두 보존했다. 동결 개발 합성 8개 × A/B에서 최소 원인 목록과 개입을 16/16 검증했다. Phase 2·3 통합 출발점은 재생된 증인에 대한 상세 원인 API다. [성능과 한계](docs/optimization/2026-12-05/experiments/CAUSE-01/RESULTS.md) · [인터페이스와 병합 주의사항](docs/optimization/2026-12-05/experiments/CAUSE-01/INTEGRATION.md)

## 2026-12-05 추론 개발 준비

보고서 `958d1fe`에서 `feature/inference-optimization-2026-12-05`를 분기했다. [단계 계획](docs/optimization/2026-12-05/OPTIMIZATION_MASTER_PLAN.md), [추론 명세](docs/optimization/2026-12-05/INFERENCE_SPEC.md), [평가 계약](docs/optimization/2026-12-05/INFERENCE_BENCHMARK.md)과 합성 평가 자료를 준비했다. [실험 대장](docs/optimization/2026-12-05/EXPERIMENT_INDEX.md)은 experiments/·metrics/·logs/의 용도를, [결정 대장](docs/optimization/2026-12-05/DECISION_LOG.md)은 채택/보류 근거를, [성능 이력](docs/optimization/2026-12-05/PERFORMANCE_HISTORY.md)은 기존 실측을 담는다.

다음은 개발 전용 CAUSE-01의 독립 최소 원인 테스트와 비교 조건을 동결하는 일이다. 제품 변경·추론 성능 측정은 미착수이며, 신규 봉인 3게임은 미개봉이다. [이번 준비 단계의 검증](docs/optimization/2026-12-05/logs/initialization.md)

## 2026-12-05 규칙 단독·설계 의도 기준선

[범위 변경](docs/optimization/2026-12-05/SCOPE_REDUCTION.md) · [실행 결과](docs/optimization/2026-12-05/BASELINE.md) · [병목 분석](docs/optimization/2026-12-05/FAILURE_ANALYSIS.md)

현재 로컬 기준선은 공개 506회, 이전 제출과 동등한 예측·채점 506/506, Python 824/824, Chromium 140/140으로 확인했다. 개발 미탐 116개에 대한 재검산을 완료했다. 다음 실험은 A/B의 최소 원인 식별 및 B 계약 범위다. 기존 정량 게이트의 미달 항목과 신규 봉인 3게임은 [기준선](docs/optimization/2026-12-05/BASELINE.md)에 기록했다.

## 보존된 이전 제출 및 개발 이력

아래 기록은 당시 제품과 평가 계약에 귀속된다.

## 제출 통합 · 2026-12-05

`submission/c-state-final`은 기존 제출판 `7a8c6d6`의 후손으로, 제품 수정 `3887749`와 측정 기록 `450668d`를 포함한다. README에서 모노폴리 판본 비교와 공개 채점 재현 절차를 안내한다. [제출 안내](README.md) · [측정 결과](docs/optimization/C_STATE_DEADLINE.md)

## 탐색 비용과 공개 일반화 검증 · 2026-12-05

V2는 같은 상태에서 시도하는 형제 행동과 검증 조건의 입력을 재사용하고, 불변 상태의 바뀐 부분만 새로 저장한다. 공개 396회에서 P95는 179.51 → 157.96ms, 최대 RSS는 43.77 → 42.91MiB였다. V1을 포함한 예측·채점 516건, V2 원인 44/86과 확정 설명 238/238을 보존했다. 개발 모델의 규칙 변형·정상 예외 99/99, 무병합 경로 검산 42회와 전이 대조 1,358회 통과. Python 847/847, 오프라인 Chromium 144/144. 최종 독립 평가·제출은 후속 단계다. [성능·남은 한계](docs/optimization/SEARCH_RESULT.md) · [재현 도구와 전후 원본](docs/evidence/search-result/) · [엔진 회귀](tests/test_engine.py)

## 원인 추적과 설명 검증 · 2026-12-04

실행 근거로 최초 위반과 종점, 상태를 전달한 관련 규칙, 원인 후보, 판본 치환으로 검증한 원인 집합을 구별한다. 공개 V2의 정확 집합 적중은 탐지 성공 32/86 → 44/86, 전체 양성×모드 32/261 → 44/261이다. C는 32/32, A/B의 엄격 원인 식별은 2/27·10/27로 90% 목표에 미달했다. 관측된 발생 조건 설명은 186/238 → 238/238이다. 479개 반례·2,341개 프레임·기존 표적 적중과 탐지 정밀도·재현율을 보존했다. 다음 원인 평가에는 복수의 해석이 가능한 의무를 구별할 추가 판본 또는 독립 설계 의도가 필요하다. [구현·검사·잔여 사례·재현 명령](docs/optimization/EXPLANATION_RESULT.md) · [독립 근거와 검산 도구](docs/evidence/explanation-result/)

## 재현율 단계 완료 · 2026-12-04

복합 불변식에서 단일 필드만으로 입증되는 수량 위반과, 판본 간 권한 차이가 출발 상태 복귀를 허용하는 경로를 함께 보존한다. 공개 V2에서 카탄과 모노폴리의 미탐을 각각 회수했다. 사전 인증 A는 27/27, 전체 양성 A·B·C는 27/87·27/87·32/87이다. 기존 증인 476개와 원인 적중을 모두 보존했고 정상 오탐은 모드별 0/45였다. V1 공개 역사 계약은 33/80에 도달했다. 현행 B·C 입력과 표적 귀속의 한계는 별도 검토자가 공개 미탐 전부를 재검산했다. 다음 단계는 판본별 의무·관측 범위를 독립적으로 등록하는 일이다. [결과·구현 파일·검사·재현 명령](docs/optimization/RECALL_RESULT.md) · [공개 원시 증거와 합성 실험](docs/evidence/recall-result/) · [개발 시안](docs/evidence/recall-trial/)

## 정밀도 단계 완료 · 2026-12-04

전체 행동 의무와 누락 행동의 인자 바인딩을 수정하고 판본 차이의 양방향 재판정과 경로별 발생 단계를 연결했다. 공개 V2 확정 235/235, 정상 오탐 모드별 0/45, 기존 증인 476/476 보존. A·B 독립 합성 실험은 각 16건에서 오탐·미탐 각각 4개를 모두 해소했다. Python 826/826, Chromium 142/142 통과. 공개 계약의 표적 정밀도와 재현율은 기준선과 동일하다. 다음 미착수 과제는 다른 합법 접두부의 대표 증인 선택이다. [결과·변경 파일·재현 절차](docs/optimization/PRECISION_RESULT.md) · [증인 대조 도구](scripts/compare_public_precision.py) · [추가 회귀](tests/test_semantic_precision.py)

## 최적화 전 실패 분석 완료 · 2026-12-04

`codex/dev` 기준 `7933f67`의 공개 예측 516회를 검산했다. V2 확정 235건은 모두 제공된 의무 위반이었고 등록 표적과 일치한 경고는 104건이었다. 불일치 131건 중 34건에서는 고정 채점의 필드명 검사로 표현하지 못한 직접 인과 연결을 확인했다. 미탐 225개 사례×평가를 조사해 고정 예산에서 수락되는 대체 증인을 Catan과 Monopoly에서 확인했다. 우선 개발 과제는 대표 증인 선택과 선행 원인 추적이다. [실패 분석과 행별 대장](docs/optimization/FAILURE_ANALYSIS.md) · [모드별 기준선](docs/optimization/BASELINE.md)

네 작업 순서·의존성·수용 기준은 [정밀도](docs/optimization/PRECISION_BACKLOG.md), [재현율](docs/optimization/RECALL_BACKLOG.md), [설명](docs/optimization/EXPLANATION_BACKLOG.md), [탐색](docs/optimization/SEARCH_BACKLOG.md)에 기록했다. 후속 개발 효과와 미사용 게임 일반화 성능은 미측정이다.

## 기능 감사 및 최적화 전 기준선 확정 · 2026-12-04

공개 판본에서 최종 제품 기능 20개를 검증했다. 엔진·편집기 수정 `ce93dcc`, 그래프 표시 수정 `93f8205`, 예제 벤치마크 복구 `35d8005`를 반영했다. 전체 Python 808/808, Vitest 36/36, 외부 연결을 차단한 Chromium 142/142, 폼 왕복 8/8이 통과했다. 새 오프라인 설치에서 SQLite 서버를 재시작한 뒤 같은 반례를 재생했다. [기능 판정표](docs/audit/FEATURE_MATRIX.md) · [기능·통합 검사](docs/audit/FUNCTIONAL_TEST_REPORT.md) · [보드게임](docs/audit/BOARDGAME_TEST_REPORT.md) · [오프라인](docs/audit/OFFLINE_TEST_REPORT.md)

공개 게임 132사례, 516회 예측을 고정했다. V2 증인 476개를 독립 실행했고 2,260개 전후 프레임이 전부 일치했다. V2 확정 경고 235개 중 지정한 결함을 재현한 경고는 104개다. 성능 개선은 계획 단계다. [기준선](benchmarks/reports/pre-optimization-baseline.md) · [남은 한계](docs/audit/KNOWN_LIMITATIONS.md) · [개선 우선순위](docs/audit/OPTIMIZATION_BACKLOG.md)

재현 스크립트는 [오프라인 설치](scripts/audit_offline_install.sh), [브라우저 격리](scripts/check_offline_browser.sh), [공개 패널 측정](scripts/run_public_baseline.py), [독립 집계](scripts/summarize_public_baseline.py), [Studio 결과 대조](scripts/check_public_packets.py)에 있다. 신규 게임·결함 검사와 생성한 원시 증거는 [기능 검사 보고서](docs/audit/FUNCTIONAL_TEST_REPORT.md)와 [패널별 원시 결과](docs/evidence/pre-optimization-baseline)에 연결했다.

## 5단계 완료 · 2026-12-04

`codex/dev`의 제품 커밋은 `f3e88cf`다. `parallel-base-v1`에서 분기한 탐지 브랜치를 `2b96f4c`, 설명 브랜치를 `200b20c`로 순서대로 병합했다. Studio의 실제 엔진 결과, 확장 DSL 폼·규칙서, 발생 조건·의존성 그래프·반례·보고서를 연결했다. 신규 컨트롤은 `frontend/src/screens/VerificationCriteria.tsx`, 실제 브라우저 검사는 `frontend/tests/e2e/explanation/live-engine.spec.ts`, 원본 실행 기록은 `docs/evidence/stage5-integration/`에 있다.

Python 685개·Vitest 35개·오프라인 Chromium 138개가 모두 통과했다. 핵심 분기 87.80%, 폼 왕복 8/8, OpenAPI·패키지·라이선스·소스 ZIP 감사 통과. 고정 개발 분할의 결함 재현은 규칙 단독 1/4, 설계 의도 4/4, 정상 기준 4/4다. 규칙 단독의 원인 식별은 0/4였다. 다음 성능 단계에서는 이 기준선과 기존 평가 계약을 사용한다. [통합·성능 기록](docs/evidence/stage5-integration/README.md) · [평가 이력](EVALUATION.md#stage5-integration)

## 3·4단계 병렬 개발 준비 · 2026-12-04

`parallel-base-v1`에서 `codex/detection`(탐지·계약), `codex/explanation`(원인·재생·그래프·보고서), `codex/dev`(통합)가 출발한다. 2단계 제품 커밋은 `c22e5a2`다. 기존 미추적 테스트는 `4552b14`에 원본 그대로 보존했다. 이후 테스트를 포함한 전체 pytest는 610 통과·1 실패다. 3단계 인수 항목인 독립 원인 옵션이 유일한 실패이며 같은 파일에서 Ruff 포맷 차이가 있다.

- 공통 인터페이스는 `docs/parallel/analysis-result.v1.schema.json`, 실측한 정상·결함·교착·순환·도달 불가능 결과는 `docs/parallel/fixtures/`에 있다. `tests/test_parallel_contract.py`와 `frontend/tests/unit/parallel-contract.test.ts`에서 API 재실행·재생과 스키마를 검사한다.
- 작업 파일·변경 요청·병합 절차는 `docs/parallel/`에서 확인한다. 제품 기능 개발은 각 분기 세션의 다음 작업이다. [계약](docs/parallel/CONTRACT.md) · [소유권](docs/parallel/OWNERSHIP.md) · [변경 요청](docs/parallel/CHANGE_REQUESTS.md) · [통합](docs/parallel/INTEGRATION.md) · [검증 기록](EVALUATION.md#parallel-preparation)

## 구조화 작성과 실행 모델 · 2026-12-04

빈 프로젝트에서 폼으로 님 한 더미의 마지막 두 돌 국면을 작성했다. Simulator에서 A가 돌 두 개를 가져가자 A는 승리, B는 패배로 표시됐다. 파일을 내보내 다시 가져오고 폼에서 ID를 변경한 뒤에도 가능한 네 상태에서 모든 선택의 허용 여부와 다음 상태, 승패가 독립 판정과 일치했다.

- 폼에서 게임 설정·자원·초기 배치·상태와 행동을 편집한다. 객체 소유자, 유한 플레이어 대상, 실행 시 적용할 횟수 제한·예외·초기화, 선택적 차례 넘기기를 기존 DSL로 생성한다. 로컬 파서가 기존 식을 조합기로 복원한다. [행동 작성](frontend/src/screens/ActionRules.tsx) · [수식 복원 API](backend/rulebreak/api/expressions.py)
- 폼 변경은 원본 YAML에서 해당 값과 항목을 갱신한다. 주석을 포함한 실행 취소, 파일별 편집 이력, 오류 위치 이동과 마지막 정상 모델, 규칙서에 표시되는 제한·설계 의도를 확인했다. 구조 변경 뒤 들여쓰기나 인용은 달라질 수 있다. [왕복 처리](frontend/src/formYaml.ts) · [작성 가이드와 지원 한계](docs/rule-modeling.md)
- 기존 안정점은 `0d4dc36`이다. 이번 단계에서 Python 603개, Vitest 11개, Chromium 78개가 통과했다. 프로덕션 번들에서도 4개 시나리오를 실행했다. 별도 실행한 기존 미추적 탐색 테스트 1개는 이전과 같은 미구현 옵션으로 실패하며 원본 해시는 유지됐다. [재현 명령·로그](EVALUATION.md#authoring-20261204)
- 후속 범위에는 탐지 성능과 신규 게임 일반화의 별도 평가가 남아 있다. 이번 단계에서 성능 수치를 다시 산정하거나 봉인 평가를 실행하지 않았다. 상대 플레이어의 지역 변수에 직접 쓰기, 확률·비공개 정보, 동적으로 생성되는 게임 객체는 현재 실행 모델의 지원 범위 밖이다.

## 현행 범위 전환 · 2026-12-04

소유자가 프로젝트·예제에서 시작해 규칙을 작성·검증·실행하고, 세 분석 모드의 원인과 반례를 조사한 뒤 판본·보고서를 남기는 오프라인 IDE로 범위를 확정했다. 폼·YAML과 규칙서, 시뮬레이터, 의존성 그래프, 독립 재생 및 판본 관리 구현을 재사용한다. 공개 제품에서는 자연어·초안·LLM·Ollama·자동 수정·후보 순위·패치·수정 보존·Patch Lab을 제외한다.

전환된 작업 트리에서 Python 588개, Vitest 5개, Chromium 66개가 통과했다. OpenAPI 대조·타입·린트·빌드·라이선스 검사도 통과했다. 커넥트 포의 실제 반례를 재생하고 YAML을 직접 고쳐 재검사했으며, 이전 규칙의 `patch_allowlist`도 폼 왕복과 저장에서 보존했다. 별도 런타임 전용 설치에서 `httpx` 없이 기본 API가 실행됐다. [검증 이력](EVALUATION.md#product-scope-20261204)

이전 미추적 [독립 원인 탐색 테스트](tests/test_semantic_independent_causes.py)는 요구하는 탐색 옵션이 구현되지 않아 실패한다. 해당 파일을 보존하고 이번 Python 검사에서만 명시적으로 제외했다. 다음 개발 단계는 새 범위에 맞는 기능 및 오류 처리 보완을 수행하고, 탐지 성능 개선과 독립 최종 평가는 별도 목표로 진행한다. 후속 목표를 확정하기 전에는 과거 벤치마크를 새 완료 조건으로 간주하지 않는다. 최신 소스의 Linux 전체 브라우저 회귀와 원격 CI는 이번 작업에서 실행하지 않았다. [현재 명세](SPEC.md) · [기존 공개 검산](benchmarks/v2/results/structured-replication-360a671/README.md)

---

## 2026-12-04 19:23 KST · 소유자 요구사항 변경 인계

기존 목표는 소유자 요청으로 일시정지했다. 19:23 인계 시점에는 다음 목표의 범위와 완료 조건이 미확정이었다. 아래 수치는 각 표에 명시한 제품 버전의 실측치다.

| 인계 기준 | 브랜치·커밋 또는 상태 |
|---|---|
| 마지막 전체 통합 회귀 통과본 | `7e1d7d382592ea9e95599d0100d34d867c00b5d5`. 별도 소스 트리에서 macOS Python 546/546, Chromium 64/64, Vitest 5/5. Linux Python 546/546, Vitest 5/5와 빌드 통과 |
| 마지막 기능 커밋 | `d6203a0`. 보호 시나리오별 수정 전후 결과를 UI와 JSON으로 제공. 관련 Python 35개와 커넥트 포 Chromium 2/2 통과 |
| 인계 문서 작성 직전 HEAD | `db784df56b8ccce8cce700d73a1d3cf8aac18b46`, 브랜치 `codex/dev`. 로컬 원격 추적 참조 `origin/codex/dev`는 `9a7eed9`이고 이 시점에 100커밋 앞섰다 |
| 미커밋 상태 | 문서 작성 직전 추적 파일 수정과 스테이징은 0개. 미추적 파일 [독립 원인 탐색 실패 테스트](tests/test_semantic_independent_causes.py) 1개는 작업 트리에 보존했다. 이 파일은 Git 사본이나 ZIP에 자동으로 포함되지 않는다 |

### 완료한 기능과 재사용할 구현

| 기능 | 재사용 위치와 검증 범위 |
|---|---|
| 구조화 폼·YAML·규칙서 | 공통 DSL로 참여자·역할·상태·배치·행동·조건·턴·승패를 작성하고, YAML 가져오기·내보내기와 한국어 규칙서 미리보기를 제공한다. 잘못된 입력은 위치를 표시하고 마지막 정상 모델을 보존한다. 등록 기능 26/26 핵심, 전체 39/39, 고정 UI 과제 Chromium 18/18. [작성 가이드](docs/rule-modeling.md) · [독립 기능표](benchmarks/v2/authoring/RESULTS.md) |
| 실행·진단·재생 | 참여자별 초기값, 우선순위 승패, 독립 설계 의도, 판본 비교, 도달 상태·권한·자원·진행 조건 검증, 소스 위치와 반례 재생을 구현했다. 확인한 반례와 전체 탐색 여부를 별도로 보고한다. [의미 검증 엔진](backend/rulebreak/verify/semantic_v2.py) |
| 수정·보존 검증 | 자원·원장·초기값·승패를 고치고 원래 정상 행동을 재검사한다. 판본 간 다른 이름을 정렬하며, 가능한 두 수정의 동작이 다르면 실제 선택과 관측값을 제시한다. [수정 엔진](backend/rulebreak/patch/semantic_v2.py) · [원래 시작점과 수정 시작점의 대조](backend/rulebreak/patch/semantic_setup_play.py) |
| 실제 사용 흐름 | 프로젝트와 판본 저장·복원, 시뮬레이션, 반례·수정 결과·보호 시나리오의 JSON 내보내기까지 연결했다. 커넥트 포 종료 국면은 독립 보드 계산기로 수리 후 가능한 19개 종료 경로를 검사했다. 기존 동아리·퀘스트·봉사 예제와 V1 평가도 보존했다. [예제](examples/README.md) · 당시 브라우저 시험 파일 `semantic-protection.spec.ts` |

### 실제 측정 성능

A는 규칙 단독, B는 별도 설계 의도, C는 정상 기준과 판본 정책을 입력받는다. V2는 `7e1d7d3` 통합 평가와 `360a671` 재측정을 사용했다. V1의 엄격 수정은 원래 채점기를 사용한다.

| 고정 평가 | 탐지·정밀도·오탐 | 엄격 수정 및 보존 |
|---|---|---|
| V1 기존 100개 결함·50개 정상 | 재현 33/100, 사례 정밀도 33/38, F1 47.83%, 오탐 0/50, 반례 재생 52/52 | 규칙 단독 11/100, 전체 제안 후보의 정상 경로 98/115 |
| V2 신규 공개 A | 개발·검증 합계 전체 재현 2/7, 사전 판별 가능 2/2, 정밀도 2/2, 정상 오탐 0/5 | 0/7. 승인 0개로 승인 후보 보존율 미산출 |
| V2 신규 공개 B·C | 각 모드에서 개발 4/4·검증 3/3 재현, 정밀도 7/7, 정상 오탐 0/5 | 각 모드에서 원인 식별·엄격 수정·승인 보존 7/7. 독립 반례 재생 B 10/10, C 11/11 |
| V2 기존 150건 | A·B·C 재현 각각 25/100, 21/100, 30/100. 정밀도 25/36, 21/28, 30/78. 정상 오탐 각 0/50 | 엄격 수정 각각 0/100, 1/100, 10/100. 승인 후보 보존 1/2, 2/2, 12/16 |
| 별도 사전 등록 59건의 A | 결함 42개·정상 17개. 내장 규범을 위반한 6개 모두 재생. 정상 오탐 0/17 | 같은 문법을 지원하는 초기판 0/42에서 1/42. 넓은 범위의 단독 수정 개선은 미입증 |

기존 C 승인 후보 중 네 건은 변경 기능을 직접 행사하는 사전 등록 보호 경로가 없다. 이 네 실제 수정은 독립 실행기로 도달 상태와 모든 선택을 비교한 결과 4/4 동등했고, 등록된 정상 관측 20/20도 일치했다. 기존 A 승인 후보에 남은 정상 상태값 불일치 한 건은 수정 전부터 존재했고, 원래 일치한 9/9 기록은 유지됐다. [모드별 전체 집계와 원본](benchmarks/v2/results/structured-integrated-7e1d7d3/README.md) · [독립 재측정과 증거 한계](benchmarks/v2/results/structured-replication-360a671/README.md)

### 중단한 작업과 미완료 항목

- 인계 시점 작업 트리에서 Python **586개 통과, 1개 실패, 건너뜀 0개**와 Vitest **5/5 통과**를 재확인했다. 유일한 실패는 미추적 테스트가 요청한 `independent_invariant_causes` 옵션을 현재 검증기가 제공하지 않아 발생한 `TypeError`다. 이 실험은 같은 불변식을 서로 다른 행동이 독립적으로 깨뜨릴 때 각각의 최단 반례를 보이는 작업이다. 구현과 광범위 탐색의 성능·회귀 검증이 남아 있다.
- `7e1d7d3` 이후의 모든 기능을 합친 전체 Chromium 회귀, 최신 GitHub CI 및 최종 제출 커밋·ZIP 일치 검증은 미실행이다. 준비 중이던 Linux Chromium 검증 이미지 빌드는 인계 때 취소했다. Linux의 Python·프런트엔드 단위 및 빌드 통과 기록은 위에 따로 남겼다.
- 새 실제 게임 3종의 독립 최종 평가는 미개봉이다. 보존된 평가 계약, 등록 데이터, 실패 사례 및 승인 근거를 다음 목표에서 참조할 수 있다. [독립 보관 기록](benchmarks/v2/sealed-final.md) · [반복별 인계 기록](ITERATIONS.md#owner-pause-20261204)

---

아래는 소유자의 목표 변경 전 개발 이력이다.

## 전환 전 V2 개발 체크포인트

V1의 역사적 차단 판정을 보존하고 당시의 V2 목표를 적용했다. 계약 동결은 `5f7b752`, 의미 검사와 명시 의무는 `c3900b7`·`a8802f5`, 수정은 `e8d7f19`, Studio·HTTP는 `58c4ef3`이다. 제품 담당자와 별도 평가 담당자가 작업했다. 새 게임 개발·검증에서 설계 의도 탐지는 각각 4/4·3/3, 수정은 2/4·1/3이다. 자유 서술 및 원인 식별도 당시 기준에 미달했다. 이 시점에는 봉인 최종을 실행하지 않았다. [전환 전 V2 계약](GOAL_V2.md#previous-v2-release)

구현은 `backend/rulebreak/{verify,patch}/semantic*.py`, `backend/rulebreak/api/semantic.py`, `frontend/src/screens/SemanticPanel.tsx`에 있다. `benchmarks/v2/`의 익명 실행기 및 독립 채점기로 개발 지표를 남긴다. 언어, 정상 행동 보존, 원인 위치의 다음 실험과 명령은 [반복 기록](ITERATIONS.md)을 따른다.

## V1 추가 보드게임 목표의 당시 상태

V1 추가 보드게임 목표는 **당시 고정 채점 조건에서 달성 차단**으로 기록됐다. 규칙 단독의 실측은 33/100, 가능한 상한은 37/100이고 요구 재현율은 90/100이다. 단독 수정 11/100, 기준 제공 수정 92/100, 공식 문장 의미 성공 6/20이며 새로운 3게임 45건에는 제품을 실행하지 않았다. [당시 V1 목표](GOAL.md) · [개발 기록과 재현 명령](ITERATIONS.md) · [독립 증명](benchmarks/reports/historical-ceiling.md)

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

## 당시 체크포인트 · 제품 9e6c796

자연어 단일 절 6/20, 보드게임 기준 제공 수정 92/100, 단독 수정 11/100을 별도 재현했다. 기존 채점기와 네 경고가 인정하는 원인 재현은 최대 37/100이다. 정상 변형을 결함으로 단정하는 비교 모드의 위험과 정상 경로 미보존 후보의 증거도 저장했다. 사용자 흐름·라이선스·새 설치를 확인했고 개발 게이트 미달로 봉인 세트는 열지 않았다. 다음 실행과 증거는 [ITERATIONS](ITERATIONS.md) 및 [Round 19](EVALUATION.md)에 있다.

## 보드게임 제출 후보 · 제품 76da36b

저장 직후 화면 전환 회귀를 수정한 제품에서 GitHub Linux와 소스 ZIP을 새로 설치한 macOS 모두 Python 323개, Vitest 4개, Chromium 30개가 통과했다. 고정 탐지 성능과 개발 게이트는 앞의 판정대로 차단 상태다. 다음 세션의 재실행 명령과 조건은 [반복 기록](ITERATIONS.md)에 있다. [원격 CI](https://github.com/biabio0503/rulebreaker/actions/runs/47280974946) · [배포 파일 검사](EVALUATION.md)

## 21차 체크포인트 · 보드게임 검증

`ffd8482`에서 참가자별 잔량·차례·선공·조건부 이동의 동작, 설계 의도에서 읽은 값의 원인과 관측값을 검증했다. 이전 코드는 서로 다른 두 선택을 같은 결과로 돌려도 수정을 통과시킬 수 있었다. 이를 재현한 결함과 실제 상태값을 덮는 진단 결함을 모두 고치고 독립 재실행했다. Python 359개 통과. 누적 분기 992/1148(86.41%). 고정 목표는 여전히 차단 상태이며 분모와 봉인 게임은 유지했다. 다음 단계는 자유 서술의 누락 정보 확인 및 원문의 명사와 실행 매개변수 연결이다. [반복 및 재실행 명령](ITERATIONS.md) · [독립 자연어 시험](benchmarks/experiments/prose-paraphrases/README.md)

이어진 `79ffe3e`에서 초과 이동 규칙에 관한 질문과 원문 편집을 실제 백엔드·브라우저에 연결했다. 독립 트랙에서 설계자가 택한 금지·정지 양쪽 결과를 저장과 재생까지 확인했다. 새 설치에서 Python 361개, Vitest 4개, 두 크기의 Chromium 32개가 통과했다. 공식 원문의 6/20 및 규칙 단독 33/100은 유지된다. [실제 화면](docs/evidence/round-21/track-clarification-1440.png) · [21차 평가](EVALUATION.md)

Ubuntu의 예제 전환 회귀를 실제 요청 지연으로 재현해 고쳤다. 관련 시나리오의 두 해상도·세 번 반복 18개가 통과했다. 고정 게임 지표와 세 게임의 봉인 상태는 그대로다. [회귀와 결과](EVALUATION.md)

## 22차 체크포인트 · 2026-12-04

`6311a5f`에서 보상 비교점이 없는 보드의 탐색 누락과 산술 오류 후 잘못된 완료 표시를 고쳤다. 원문의 이름을 실제 행동 매개변수에 저장하고, 동일한 실행 ID에 다른 대상이 대응된 두 모델에 대해 비교 미확정을 반환한다. 공식 원문 의미 확인은 8/20, 자유 서술 24건은 0/24다. 규칙 단독 재현율 33/100의 이론 상한 37/100을 별도 735,445개 경로로 재확인했다. 새 봉인 게임 실행 0회. 최종 완료 조건 미달. [구현과 재현 명령](ITERATIONS.md) · [모드별 측정과 차단 판정](EVALUATION.md)

## V2 구조화 입력 단계 · 2026-12-04

`codex/dev`의 재개 지점은 `ed42483` 및 원래 미커밋 변경이다. 32개 후속 커밋을 보존했다. 현재 게이트는 [V2 목표](GOAL_V2.md), 작성 항목과 분모는 [고정된 작성 계약](benchmarks/v2/authoring/CONTRACT.md)에 있다. 독립 최종 세트는 미개봉이다. `c48c5fb`에 참여자별 초기 배치·전역 승패를 추가했고 `60de71f`에서 저장 전에 의무 식·대상·타입 오류의 YAML 위치를 찾도록 고쳤다. 설계 의도의 결과값은 game_result로 판정한다. 테스트·측정 근거는 EVALUATION과 ITERATIONS의 후속 항목에 기록한다.

## V2 구조화 02 · 작성과 의미 검증 통합

공개 개발 체스 승격 국면 4개 결함과 검증 체커스 승관 국면 3개 결함에서 `17eebab`의 B·C 각각 탐지·원인·엄격 수정 7/7을 확인했다. A의 사전 판별 가능 재현은 2/2, 전체 재현은 2/7, 엄격 수정은 0/7이다. 기존 100개 결함에서는 같은 V2 채점의 단독 수정이 복원 기준과 모두 0/100이다. `17eebab`이 기존 패널에서 승인한 2개 후보 중 1개만 독립적인 정상 행동 보존을 통과했다. 봉인된 새 보드게임은 미개봉이다. [초기 평가](benchmarks/v2/results/structured-baseline/README.md) · [공개 개발·검증 보고서](benchmarks/v2/results/structured-repair-3b37132/new-diff.json)

`da1bf98` 소스에서 두 화면 크기의 작성 검증 18/18, 핵심 등록 항목 26/26, 전체 등록 항목 39/39를 확인했다. 규칙서·반례 예시는 `docs/evidence/round-23/`에 있다. `13cc1f7`부터 API·화면·보고서는 확정 반례와 탐색 범위를 별도 제공한다. 다음 검증 대상은 단독 수정의 정상 행동 보존, 미리 고정한 추가 비교의 분모, 전체 Chromium에서 발견된 저장 후 판본 작업 흐름이다. [독립 작성 결과](benchmarks/v2/authoring/RESULTS.md)

## 2026-12-05 최종 제출 평가

최종 제품 a4ac8d7에서 공개 V1 182회·V2 486회, 기준 7933f67에서 같은 668회를 다시 실행했다. 개발·검증 게이트 미달로 신규 게임 봉인을 유지했다. 핵심 기능 20/20과 오프라인 Chromium 144/144를 확인했다. 배포 스냅숏과 ZIP의 해시·원격 판정은 ZIP 옆 최종 확인서로 식별한다. [최종 보고서](docs/optimization/FINAL_EVALUATION.md) · [원시 예측·독립 검토·실행 로그](docs/evidence/final-evaluation/)

## 2026-12-05 공개 미탐 원인 실험

제출판 `7a8c6d6`에서 분기한 `feature/public-recall-diagnosis`의 제품은 `0565dbd`다. 공개 668개 예측을 재현한 뒤 커넥트 포 3수 거부와 공동배송 24수 보상 위반을 직접 재생했다. 가드에서 항상 거부되는 인자 조합을 제거해 공동배송 0.5초 발견을 0/4에서 4/4로 높였다. 기존 공개 주평가의 신규·손실·정상 오탐은 각각 0건이며 기존 게이트는 미달이다. 봉인된 게임의 성능은 미측정이다.

선택 축약은 `backend/rulebreak/verify/semantic_checks.py`, 최초 확장 경계는 `backend/rulebreak/verify/semantic_v2.py`, 합성 회귀 7개는 `tests/test_semantic_static_choices.py`에 있다. 재현 명령과 판정은 [실험 보고서](docs/optimization/PUBLIC_RECALL_EXPERIMENT.md), 독립 채점·원시 기록·기각한 실험 패치는 [실험 증거](docs/evidence/public-recall/)에 있다.

## 2026-12-05 공개 V1 미탐 세 건 복구

종료 결과에 위반 값이 반영되는 경로와 서로 다른 조건에 막힌 교착의 대표 경로를 보존했다. 실험 브랜치 `feature/public-recall-diagnosis`의 검증 제품은 `92a1eb4`다. 깊이 8의 옛 final에서 1/20 → 4/20, V1 주평가에서 34/100 → 37/100을 달성했다. 기존 적중 손실과 정상 오탐은 0건이며, 비표적 V1 주평가 경고는 4개 늘었다. V2는 A 28/107, B 28/107, C 38/107로 이전과 같다. 봉인 게임 성능은 미측정이다. [직접 재생·실패 시안·채점](docs/optimization/V1_THREE_REPLAY.md) · [최소 회귀 테스트](tests/test_v1_witness_selection.py) · [반례와 독립 검산](docs/evidence/v1-three/)

## 2026-12-05 공개 V2 모드별 미탐 진단

실험 브랜치 `feature/v2-public-witnesses`에서 기준 `92a1eb4`와 개발 분할에서 고정한 후보 `584db65`를 공개 예측 668건에 각각 두 번 실행했다. 모노폴리의 48번째 시도에서 누락된 매도 반례를 복원했지만, 등록 결함과 연결된 V2 사례는 늘지 않았다. C의 확정 경고만 11개 늘어 후보를 기각했다. `50fc54e`의 제품·테스트 트리가 기준판과 일치한다. 추가 상태 보존 의무를 준 개발 진단은 별도 실험으로 남겼다. [개발 수순·전후 실측·재현 명령](docs/optimization/V2_PUBLIC_MISSES.md) · [고정 후보와 공개 증거](docs/evidence/v2-public/)

## C 모드의 재생 가능한 추가 상태 관측 · 2026-12-05

`feature/c-state-observations`에 C 상태 선택 엔진 `7011a80`, 개발 동결 기록 `a29e2b9`, Studio 표시·재생 `25065fb`을 추가했다. 공식 C 38/107과 기존 두 손실 사례의 확정 수순을 유지했다. 사용자 필드 입력 없이 모노폴리 2수에서 정상 (4, 3), 후보 (4, 2)를 두 엔진과 브라우저에서 재생했다. 별도 결과 재현은 전체 필드 98/107, 집중 방식 99/107이고 공식 점수에 합산하지 않는다. 8개 등록 결함은 남았다. 벽시계 한계에 가까운 합성 입력과 자동으로 알 수 없는 설계 의도를 보고서에 기록했다. [측정 결과와 한계](docs/optimization/C_STATE_OBSERVATIONS.md) · [실제 Studio 출력](docs/evidence/c-observations/example/monopoly.png)

## C 모드의 마감 직전 계약 경고 · 2026-12-05

`feature/c-state-observations`의 기준 `5bad20a`에서 첫 필수 권한 위반까지 346개의 보조 전이를 임시 보관하는 비용을 분리했다. 수정 `3887749`는 기존 증거를 보관한 뒤 같은 마감 안에서 완료된 전이만 다시 계산한다. 8ms의 명시/집중 적중은 기준 148/25회, 수정 159/157회(각 192회)였다. 공개 기존 판정 668/668, 집중 99/107, 개발 밖 37/43을 보존했다. 집중 worker P95는 253.0→298.5ms였다. 수정판의 후보 포함을 권고하며 신규 게임은 봉인 상태다. [방법·범위·비용·판정](docs/optimization/C_STATE_DEADLINE.md) · [새 측정기·원본 로그](docs/evidence/c-deadline/)

## 2026-12-05 · Phase 3 설계 계약 커버리지

Phase 0에서 분기한 전용 브랜치의 제품 `b2bd696`에서 B 분석·API·CLI·Studio에 계약 커버리지를 연결했다. 공식 채점 506/506 일치, 기존 B 적중 28/107을 보존했다. [구현 접점과 통합 시 확인 사항](docs/optimization/2026-12-05/experiments/COVERAGE-03/PHASE_3_INTEGRATION.md) · [독립 전수표와 비용](docs/optimization/2026-12-05/experiments/COVERAGE-03/RESULTS.md)

## 2026-12-05 · Phase 7 귀속과 탐색 효율

전용 브랜치 `feature/phase7-precision`의 제품 `4bbfde0`에 실제 행동 인자별 최초 위반, 독립 그래프 검산, 마감 시 보호 증거 및 명시 반례 보존을 채택했다. 엔진 효과 기록과 재생의 중복 실행을 줄였다. 기준선과 최종 506행의 결과가 일치하고 독립 재생은 164/164다. 선택 분석 개발 중앙값은 163.54→135.54ms, 공개 E0 중앙값은 103.43→108.87·107.67ms였다. 기존 교차평가 정밀도·탐지 게이트는 미달이며 신규 게임 3개는 봉인 상태다. 새 제품 회귀는 `tests/test_phase7_precision.py`, 평가·비교·재현 자료는 아래 보고서에 있다. [채택 결과](docs/optimization/2026-12-05/phase7/REPORT.md)

## 2026-12-05 · Phase 8 최종 후보

`feature/phase8-final`의 최종 제품은 `4dd5ba2`다. 최초 기준선 `ceb8405`, 기능 동결 `8a8e5d3`. 넓은 정수 범위에서 검산된 단일 위치를 보존했고 전이 의무 여러 개가 같은 관측을 공유하도록 했다. 계약과 충돌하지 않는 두 원인 중 하나를 임의로 우선한 시안은 기각했다. 제품 변경은 `backend/rulebreak/verify/{cause_analysis,cause_catalogue,semantic_checks}.py`, 독립 대조는 `tests/test_phase8_integration.py`에 있다.

공개 506행에서 A·B 탐지 각각 28/107, 전 모드 정확 원인 31/98, 정상 확정 오탐 0/170, 원시 증인 독립 재생 164/164를 확인했다. 19조건 제거 실험, E1 및 E2, Python 967개·프론트 단위 46개·Chromium 152개, 새 설치 및 패키지 검사를 완료했다. 교차 B와 V1 등 공식 게이트가 미달이며 신규 3게임은 봉인했다. 추가 설계 의도가 필요한 미탐, 자원 추론 비용, 별도 자동수정·언어 게이트가 남았다. [최종 평가와 실행 자료](docs/optimization/2026-12-05/phase8/FINAL_EVALUATION.md) · [기능별 제거](docs/optimization/2026-12-05/phase8/ABLATION_REPORT.md)

## 2026-12-05 · Phase 9 행사 규칙 일반화

제품 `4dd5ba2`를 고정하고 전용 브랜치 `feature/event-generalization-benchmark`에서 행사 5개 분야·25계열·75개 모델을 추가했다. 입력·정답·채점 규칙 동결은 `a126ac2`, 채점 전 원시 예측 동결은 `5e93dc1`이다. 전체와 독립 분할을 분리해 150행씩 두 번 실행했다. A는 15/50(적격 15/15), B는 41/50을 찾았다. 독립 B는 21/25, 정상 확정 오탐은 0/15였다. 두 분야를 지원하는 유한 규칙 디버거와 행사 우선 시연을 제안했다. 다음 측정은 별도 운영자가 작성한 신규 규정과 계약에서 수행한다. [보고서](docs/optimization/2026-12-05/phase9-event-benchmark/EVENT_BENCHMARK_REPORT.md) · [방향 제안](docs/optimization/2026-12-05/phase9-event-benchmark/PRODUCT_DIRECTION.md)

## 2026-12-05 · 제출 준비

제품 `4dd5ba2`와 행사 보고 `74fdb46`에서 제출 브랜치를 분기했다. [저장소 감사](docs/submission-preparation/REPOSITORY_AUDIT.md)에 Git·파일·원격 보존 범위를, [UI 인수인계](docs/submission-preparation/UIUX_HANDOFF.md)에 현재 8개 화면과 재검증 경로를 기록했다. 다음 작업은 행사 환불과 커넥트 포의 첫 진입 개선이다. 현재 범위와 과거 연구 게이트는 [문서 안내](docs/submission-preparation/DOCUMENTATION_POLICY.md)에서 구분한다.

## 2026-12-05 · Phase 11 규칙 디버거 UX 설계

제출 준비 `60e7386`에서 `feature/phase11-ux-design`을 분기했다. [Phase 12 인수인계](docs/design/phase11/PHASE12_HANDOFF.md)에 설계 문서 16개, [오프라인 프로토타입](docs/design/phase11/prototype/index.html), [실제 UI 감사](docs/design/phase11/UX_AUDIT.md), [두 해상도의 화면 검토](docs/design/phase11/WORKSPACE_LAYOUT.md)와 재현 명령을 연결했다. 8개 기존 화면을 조작하고, 실제 API 캡처 6개로 17개 설계 상태와 여섯 과제를 확인했다. 원문/결과 불일치와 선택·포커스 문제를 고쳐 독립 회귀 8건을 통과했다. 다음 작업은 공통 상태·컴포넌트 계약을 통합한 뒤 A/B/C 담당 영역을 구현하는 것이다. 기존 제품은 제출 준비 판본에 있다.

## 2026-12-05 · Phase 12 규칙 분석 워크스페이스

설계 기준 `005787b`에서 `feature/phase12-workspace`를 분기해 편집·분석·반례 구현을 통합했다. 마지막 제품 코드 `3774007`에서 환불 예제의 반례 재생, 실제 규칙으로 이동, 수동 수정, 동일 조건 재검증을 브라우저로 확인했다. 기존 판본과 보조 도구의 진입점을 보존했다. [실제 화면 전후 비교](docs/design/phase12/comparison.html) · [구현 결과](docs/design/phase12/IMPLEMENTATION_REPORT.md) · [실행과 인수인계](docs/design/phase12/PHASE13_HANDOFF.md)

## 2026-12-05 · 결함 설명과 디버깅 연결

`feature/phase12-workspace`의 `488c070`에서 분석 결과 소비 계층을 개선했다. `frontend/src/components/explanation/findingExplainer.ts`는 원본 witness·해시가 일치하는 상세·상태 프레임을 결정적으로 설명하며 엔진은 수정하지 않았다. 발견 목록과 문제·발생 조건·행동열·기대/관측·상태 변화·원인 후보, 계약 커버리지의 분자/분모를 표시한다. 선택된 결함의 행동·관측 변수를 저장 판본 그래프에 표시하고 디버거·탐색기의 경로를 연결한다. 새 단위 테스트는 `frontend/tests/unit/explanation/finding-explainer.test.ts`, 실제 환불 브라우저 확인은 `frontend/tests/e2e/workspace-scenarios.spec.ts`에 있다. 결과와 남은 범위는 [검토 기록](docs/design/finding-explainer-review.md)을 참고한다.


## Phase 12.1 · 결함 중심 디버깅

분석기의 판정 뒤에 기대 결과를 추출하는 `backend/rulebreak/api/expectations.py`, 검사기의 `frontend/src/components/explanation/FindingComparison.tsx`, 실행·결함·반례 단계 선택을 공유하는 `frontend/src/workbench/debugger/selection.ts`를 추가했다. 환불과 커넥트 포에서 기대·실제 비교, 관련 규칙 탐색과 반례 복귀를 확인했다. [검증 범위와 한계](EVALUATION.md#phase-121--결함-설명과-패널-연동) · [대표 화면](docs/design/phase12-1/after/). 전체 회귀, 최종 UI 검수와 제출 패키징은 다음 제출 단계에 남겨 두었다.

## Phase 13 · 제품 UI·UX 확정

기준 `1dfd855`에서 실제 로컬 API와 Chromium으로 환불·커넥트 포·수정 판본 재검증을 완료했다. 판본 식별, 첫 실행 상태와 계약 판정 문구를 수정하고 기존 워크스페이스의 기능과 디자인을 동결했다. 이후 변경은 제출을 막는 심각한 문제에 한한다. [검수 결과](EVALUATION.md#phase-13--최종-uiux-검수) · [대표 화면 8개](docs/design/phase13/screens/). Phase 14는 별도 지시를 기다리며 최종 전체 회귀는 Phase 15에 남겨 두었다.

## Phase 14 · 최종 README와 기술 문서

Phase 13 동결 판본 `b78f0ae`에서 문서 브랜치 `feature/phase14-documentation`을 분기했다. [README](README.md)에 환불 규칙의 입력·반례·수정본, 커넥트 포 시연, 여섯 기술 흐름도, 모드별 검사 근거와 공식·독립 평가의 분모를 정리했다. [문서 작성 참고자료](REFERENCES.md#문서-작성-참고자료)에 SIOT README를 기록했다. [문서 검수 결과](EVALUATION.md#phase-14--readme-검수)

## Phase 16 · 규칙 작성 설명서

[README](README.md#규칙-작성-방식)에서 새 모델의 기본 작성 방식과 가져오기·폼 편집 용도를 안내한다. [YAML 실습](docs/rule-modeling.md), [GUI 편집](docs/guides/gui-editor-guide.md), [분석과 디버깅](docs/guides/analysis-guide.md), [DSL 레퍼런스](docs/guides/dsl-reference.md)를 연결했다. [실습 모델과 계약](docs/guides/refund-practice/)은 빈 프로젝트에서 작성해 각각 내보낸 파일이다. [폼 입력 화면](docs/guides/screens/)은 실제 브라우저에서 촬영했고 분석 화면은 Phase 13 자료를 재사용했다. [검증 기록](EVALUATION.md#phase-16--작성-실습-재현) · [실습 분석 응답](docs/evidence/phase16/refund-practice-result.json)
