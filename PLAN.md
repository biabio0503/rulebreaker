# 개발 계획

현재 작업 순서는 [UI/UX 인수인계](docs/submission-preparation/UIUX_HANDOFF.md)의 첫 시연 개선, 접근성·재생 회귀, 최종 README와 제출물 검토다. 아래 표와 단계 계획은 당시의 개발 순서로 보존한다.

| 단계 | 완료를 판정하는 근거 |
|---|---|
| 상태 보존 | 제출 브랜치·커밋과 기존 변경 내역을 기록하고 새 작업 트리에서 분기한다. |
| 제품 범위 전환 | UI·OpenAPI·엔진·재생·테스트·CLI에서 한 게임 모델만 입력받는다. A는 규칙 자체, B는 별도 설계 계약을 검사한다. |
| 회귀 검증 | Python 전체·고정 채점기·분기 커버리지, 프론트 단위·Chromium, 스키마·정적 검사·빌드, API 및 CLI를 실행한다. |
| 공개 기준선 | 기존 분할과 탐색 한도로 506건을 수집한다. 예측을 동결하고 독립 채점·재생, 설명 정확도와 제거 전 동일 입력의 결과를 확인한다. |
| 후속 연구 | 개발 분할의 원인별 빈도·재현 근거와 위험에 따라 우선순위를 정한다. 성능 변경은 다음 작업에서만 실험한다. |

기준선 측정 절차는 [평가 계약](BENCHMARK_V2.md), 실행 명령은 [README](README.md), 후속 과제는 [최적화 계획](docs/optimization/2026-12-05/OPTIMIZATION_PLAN.md)에 있다. 이전 버전은 보존된 제출 커밋 `f8d8d4ed4697beb0943f9d72ed0e8463327dcaca`에서 같은 경로로 열 수 있다.

## 2026-12-05 후속 추론 개발

[8단계 개발 계획](docs/optimization/2026-12-05/OPTIMIZATION_MASTER_PLAN.md)에 의존성·구현 후보·회귀·채택 조건을 기록했다. 1단계는 개발에서 이미 탐지한 A/B 43행의 최소 원인 집합을 비교하는 실험으로 시작한다. [평가 동결과 독립 채점](docs/optimization/2026-12-05/INFERENCE_BENCHMARK.md)을 적용하고 [실험 대장](docs/optimization/2026-12-05/EXPERIMENT_INDEX.md)에서 실패와 재평가를 추적한다.

1단계 후보 `8a7ac87`의 [채택 기록](docs/optimization/2026-12-05/experiments/CAUSE-01/RESULTS.md)과 [병렬 단계의 통합 계약](docs/optimization/2026-12-05/experiments/CAUSE-01/INTEGRATION.md)을 다음 개발의 기준으로 삼는다. 대칭성·계약 커버리지는 각 단계의 독립 평가로 진행한다.

## 2026-12-05 Phase 1–3 통합 완료 및 다음 분기점

`b307b88`에서 세 단계의 채택 기능을 통합했다. Phase 4 자원 보존량, Phase 5 계약 확장, Phase 6 도달성·활성은 이 제품에서 각각 독립 분기한다. 공식 B 게이트는 미통과이며 다음 단계도 같은 공개 분모에서 적중과 손실을 보고한다. [통합 결정](docs/optimization/2026-12-05/integration/phase1-3/INTEGRATION_DECISION.md) · [담당 범위와 검산](docs/optimization/2026-12-05/integration/phase1-3/PHASE4_6_HANDOFF.md)
