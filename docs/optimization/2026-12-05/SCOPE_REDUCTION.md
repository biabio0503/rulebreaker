# 2026-12-05 제품 범위 변경

## 복구 지점

시작 시 상위 폴더에는 같은 저장소의 작업 트리 여섯 개가 있었다. 각 트리의 `git status --porcelain=v1 -b`에서 로컬 수정과 미추적 파일은 없었다. 가장 최근의 제출본을 부모로 선택하고 별도 작업 트리 `rulebreaker-ab-baseline`과 로컬 브랜치 `feature/ab-baseline-2026-12-05`를 만들었다.

| 시작 작업 트리 | 브랜치 | HEAD |
|---|---|---|
| rulebreaker | submission/2026-12-05 | 7a8c6d6 |
| rulebreaker-submission-final | submission/c-state-final | f8d8d4e |
| rulebreaker-recall | feature/c-state-observations | 450668d |
| rulebreaker-detection | codex/detection | 777a42e |
| rulebreaker-cycle-trial | feature/public-recall-cycle-trial | 74ec989 |
| rulebreaker-explanation | codex/explanation | 445709a |

부모 커밋은 `f8d8d4ed4697beb0943f9d72ed0e8463327dcaca`다. 해당 커밋에는 이전 제품, 벤치마크 프로그램, 원시 C 예측·채점·개발 문서가 들어 있다. 기존 제출 ZIP과 원격 제출 브랜치를 보존했다. [복구 명령](../../history/README.md) · [이전 공식 캡처](../../evidence/c-deadline/fix-official/)

## 변경 내역

| 영역 | 변경 및 유지한 기능 |
|---|---|
| 편집기와 사용자 입력 | 모드 선택, 기준 YAML 입력, 판본 정렬·필수/허용 관측, 상태 차이·양쪽 재생 및 보고서 표시를 제거했다. A의 규칙 입력과 B의 독립 설계 조건, 저장 판본 이력·복구는 계속 제공한다. |
| 엔진과 API | 정상 모델을 함께 실행하는 전이·상태 관측·차이 귀속 경로를 제거했다. 단일 모델의 상태·행동·모니터, 그래프 폐쇄, 계약 평가, 소스 귀속, 반례와 재생을 유지한다. |
| 코드 계약 | OpenAPI와 프론트 타입, 패킷 스키마, fixture에서 정상 모델과 수순·프레임 필드를 제거했다. 구 모드·구 필드는 요청 검증에서 거부한다. |
| CLI·회귀·CI | 판본 비교 전용 평가 명령과 해당 모드의 실행 테스트를 제거했다. A/B·보상 탐색·재생 및 동일 모델의 정상 행동 대조는 유지한다. CI 경로와 독립 판정기의 회귀를 점검했다. |
| 공개 데이터와 게이트 | V1 다섯 분할 182회, V2 두 모드 각 162회. 익명 입력, 정답과 예산, 사전 적격성 인증을 유지한다. 판본 비교 제품 검증에 사용하던 정상 모델은 독립 채점기가 등록 결함 귀속을 판정할 때만 필요하다. |
| 기록과 문서 | README 첫 분석, 명세·계획·판정표·현황·평가·API 문서를 두 모드에 맞췄다. 예전 스크린샷·실행 로그·평가 대장은 이전 계약과 커밋으로 식별한다. |

기존 판본의 원격 제출, 새 봉인 평가와 탐지 알고리즘 변경은 이번 작업의 범위 밖이다. [새 평가 계약](../../../BENCHMARK_V2.md) · [검증 및 측정](BASELINE.md)
