# RuleBreak Phase 1–3 통합 보고

기준선은 `ceb8405`, 기준선 보고는 `958d1fe`, 평가 계약을 동결한 Phase 0은 `66bf2c8`이다. 세 채택 보고 커밋의 실제 공통 조상도 `66bf2c8`이다. [최종 판단](INTEGRATION_DECISION.md) · [성능 비교](PERFORMANCE_COMPARISON.md) · [회귀 검증](REGRESSION_REPORT.md)

|순서|제품 및 독립 근거|통합|
|---|---|---|
|1 원인 추론|`8a7ac87` 제품, `c90cb07` 보호 회귀, `8a3f2ab` 채택, `25dd81a` 개발과 보류 분할 효과 정정|`2153d10`|
|2 행동 대칭성|`89bdb65` 제품, `630fed5` 동결, `841fc18` 최종 보고|`8bcce9e`|
|3 계약 커버리지|`b2bd696` 제품, `6fd57f3` 최종 증거|`15e86ad`|
|비용 최적화|프로파일 기반 시도 `2aaaec2`, 공개 개발 194행 대조 및 합성 가족 분류 짝비교|`b307b88` 동결 제품|

통합 브랜치는 `feature/integration-phase1-3`이다. 각 제품 SHA와 보고 HEAD의 backend 트리를 대조하고 채택된 기능뿐 아니라 원래 실험 자료를 보존하는 순차 merge를 만들었다. 기존 브랜치와 worktree는 유지했다. 조사 당시 로컬·서버 브랜치와 worktree별 HEAD·미커밋 파일은 [환경](environment.json), [브랜치](logs/branches.txt), [worktree](logs/worktrees.txt)에 있다. 임시 Phase 1 UI와 Phase 3 static/dynamic/presentation 트리의 변경은 가져오지 않았다.

## 독립 검토와 제외한 시도

- Phase 1은 실제로 밟은 경로에서 관측 위치, 입력을 생산한 선행 행동, 원인 후보 및 국소 개입을 구분한다. 이전에 맞힌 원인의 손실을 일으킨 포괄적 역방향 슬라이스 `d4e9275`는 최종 귀속 전략에서 기각됐다. 원래 적중을 보존한 제자리 쓰기·반복 경계 비교를 유지했다. 개입은 유한한 후보 목록과 최대 두 소스 위치, 주어진 보호 수순에 한정된다. [개발 기록](../../experiments/CAUSE-01/DEVELOPMENT.md) · [고정 결과](../../experiments/CAUSE-01/RESULTS.md)
- Phase 2의 `3b9230a`는 중간 원인 실험에서 분기한 접두사·AST·초기 의존성 대조다. 채택 브랜치는 Phase 0에서 별도로 시작한다. 역할 정렬과 실제 도달 형제 실행이 있는 후보가 보충 개발 13개 표적 중 10개를 맞혔다. 초기 AST 후보는 8개였다. 의도적으로 다른 가격·능력과 같은 입력의 상반된 의도를 규칙만으로 결정할 수 없다. [후보 동결](../../experiments/SYM-02/FREEZE.md) · [보충 및 원래 E1](../../experiments/SYM-02/E1_RESULTS.md)
- Phase 3의 `8a73dee`는 이전 실험 가지다. 실제 B 탐색 관측기, 단락 읽기 처리, 거부된 수의 전제 상태 및 JSON 쌍의 경계 수정이 모두 들어간 `b2bd696`을 선택했다. 정적 언급·가능한 범위·실제 적용·공허·제한 미도달은 독립된 값이다. [채택 및 실패 이력](../../experiments/COVERAGE-03/RESULTS.md)
- 단계 4–6 기능과 E2 계약 자동 채택은 구현하지 않았다. 기존 A/B 탐지, Phase 1의 최소성 판정, Phase 2의 위험 경고와 Phase 3의 커버리지 주장은 각각의 평가 계약으로 채점했다.

## 충돌과 실행 경계

[전체 파일별 분석](CONFLICT_MATRIX.md)에 분기점 이후 변경 파일 463개를 기록했다. Phase 1+2에서 자동 병합된 과거 영수증 복원 코드가 추정 의무에서 예외를 냈다. Phase 3 병합 때 직접 충돌한 7개 파일은 엔진, Studio 화면·Markdown, OpenAPI 생성물 2개, 평가·실험 문서 2개였다. 엔진에서는 앞선 단계의 원인 순위·이전 영수증 재생과 Phase 3의 관측 중복 방지를 보존했다. UI에서는 세 섹션을 함께 표시하고 양쪽 변경을 적용한 Python 모델에서 OpenAPI를 다시 생성했다. 실제 실패와 수정은 [회귀 보고](REGRESSION_REPORT.md)에 있다.

컴파일한 AST를 읽어서 역할·변수·의무를 묶는다. 명시 의무의 기본 BFS는 원래 모니터 이력을 포함한다. 명시 의무가 있을 때는 먼저 해당 탐색을 마치고 남은 예산에서 도달 보드별로 추정 가설을 비교한다. 커버리지는 원래 B 모니터에서만 누적한다. 원인 조회는 원래 증인을 재생하고 필요할 때만 보호된 개입을 검사한다. 표시용 제한 그래프와 전체 쓰기 인덱스, 동적 경로 의존성은 각자 다른 근거를 보존한다. API, CLI, Studio 사용 지점은 [인수인계](PHASE4_6_HANDOFF.md)에 기록했다.

## 실행 자료

`baseline/`은 같은 호스트 기준선 재수집, `phase12/`는 중간 버전, `before-optimization/final/`은 순차 병합 직후, `final/`은 최종 제품의 506행 원시 예측·채점 결과다. `e1-*/`, `symmetry-*`, `coverage*`, `cause.json`은 조건별 원시 및 독립 판정이다. [평가 명령](run_evaluation.sh), [보충 패널](run_supplement.sh), [시스템 검증](run_quality.sh), [추가 실행 기록](COMMANDS.md)을 사용했다. 등록된 원본 자료는 각 단계의 디렉터리에 남아 있다.
