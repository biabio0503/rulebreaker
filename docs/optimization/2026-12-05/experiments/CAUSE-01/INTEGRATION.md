# Phase 1 통합 안내

검증한 제품 커밋은 `8a7ac87`이다. 공통 기반 `66bf2c8` 이후의 커밋을 이력 순서로 통합한다. 실험용 `d4e9275`만 단독으로 적용하면 역추적한 모든 위치를 원인으로 제출하게 된다. 통합 후 [Phase 1 결과](RESULTS.md)의 보존 검사를 반복한다.

## 소비자가 쓸 계약

- `rulebreak.verify.cause_analysis.analyze_causes(compiled, request, witness, goldens=(), *, cancelled=None)`는 한 규칙 판본·분석 계약·기존 증인에서 `CauseAnalysis`를 산출한다. HTTP·UI·평가 라벨에 의존하지 않는다. 실제 정상 동작을 명시할 수 있는 호출자는 `GoldenCase`를 전달한다.
- `POST /api/v1/semantic/causes`는 기존 `SemanticInput`에 `candidate_hash`와 전체 `witness`를 더한 입력을 사용한다. 서버는 현재 규칙 지문과 증인의 재생을 확인한다. 변경된 모델은 409, 재생 불일치는 422다. 과거 결과를 재생할 때는 그 시점의 원인 투영으로도 영수증을 검산한다. Studio는 사용자가 선택한 증인에 대해서만 상세 검사를 요청한다.
- `first_violation_step`은 초기 상태 0부터 세고, `observation_sites`는 관측한 계약 위치다. `direct_move`는 최초 위반 시점의 수, `predecessors`는 관련 값을 만들거나 제어한 앞선 수들이다. `candidates`에는 원문 위치와 가능한 누락 위치가 들어간다.
- `minimal_sets`의 내부 목록은 **함께** 바꿔야 하는 위치를, 외부 목록의 서로 다른 항목은 **대체 가능**한 집합을 나타낸다. `interventions`는 같은 순서의 실제 소스 변경 대표와 검사한 계약 상태·전이·보호 대조 수를 준다. `scope`, `complete`, `interventions_tested`, `protected_checked`를 함께 표시한다. 제시된 개입을 엔진이 자동 적용하지 않는다.
- 최소성은 동일 모델의 초기화·계약을 고정한 뒤, 도출한 유한 개입 계열 안에서 작동하는 위치 집합의 **포함 최소성**이다. 전체 DSL에서 유일한 설계 의도를 식별했다는 뜻은 아니다. 위치를 최대 두 곳, 정수 값 열거는 최대 32개, 대체안 256개와 시험 개입 512개 이내에서 조사한다. 수정 후 원래 수순에서 의무가 실제로 성립하고, 원래 계약과 정상 수순이 보존돼야 한다. 정상 대조·시간·상태·깊이·개입 예산 부족, 지원 밖 의무 또는 성공 개입이 없는 경우 `complete=false`와 근거를 사용한다.
- 기본 E0 `SemanticWitness.causes`는 기존 형식의 원문 위치 목록이다. E0 정답 위치 점수와 상세 개입의 최소성은 별개다. E1/E2 분류, `CONFIRMED` 의미, 탐색 예산 및 위치 좌표의 기준은 기존 계약을 따른다.

## 다른 분석과 병합할 때

Phase 2와 Phase 3는 각자 자신의 가설과 계약의 증거를 만들고, 재생 가능한 기존 의미 증인이 있을 때 위 진입점을 호출할 수 있다. 잠재 위험이나 계약 제안을 기존의 확정 위반으로 합산해서는 안 된다. 새 분석이 생성 스키마 또는 Studio 분석 화면을 함께 바꾸면 백엔드 모델을 먼저 병합하고 TypeScript/OpenAPI를 프로젝트 생성기로 다시 생성한 뒤 원본과 대조한다. 이 단계의 실험·지표·로그 위치는 각각 `experiments/CAUSE-01`, `metrics/CAUSE-01`, `logs/CAUSE-01`이다. 기준선·다른 Phase·신규 봉인 게임의 경로에 결과를 쓰지 않는다.

## 재현

저장소 루트와 설치된 프로젝트 Python을 사용한다. 같은 디렉터리로 재수집하면 원본을 덮으므로 새 경로를 지정한다. 소스의 정확도는 각 시행의 직렬 worker 원시 파일과 공식 채점에서 계산한다. 비용을 비교할 때는 다른 Phase의 부하와 CPU·메모리 조건을 함께 기록한다.

```sh
o=docs/optimization/2026-12-05
p="$o/experiments/CAUSE-01"
dest=$(mktemp -d)
.venv/bin/python scripts/run_public_baseline.py all --revision 8a7ac87 --jobs 1 --out "$dest/public"
.venv/bin/python "$p/compare_causes.py" "$o/capture" "$dest/public" --scope all --out "$dest/paired.json"
.venv/bin/python scripts/summarize_public_baseline.py --out "$dest/public" --metrics "$dest/official.json"
git archive 8a7ac87 backend | tar -x -C "$dest"
.venv/bin/python "$p/measure.py" --repo "$dest" --python .venv/bin/python --mode both \
  --analyzer rulebreak.verify.cause_analysis:analyze_causes --require-exact --out "$dest/detail.json"
```

통합 후 공통 스키마 생성은 `frontend`에서 `npm run api:generate`, 생성 결과 검증은 `npm run api:check`를 사용한다.
