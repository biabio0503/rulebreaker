# 실험 대장

| ID | 조건·분할 | 진행 상태 | 입력·결과 |
|---|---|---|---|
| AB-506 | E0 공개 전 분할, 제품 `ceb8405` | 기존 실측 | [동결 실행](capture/) · [기준선](BASELINE.md) |
| SYN-v1 | E1/E2 합성 개발·검증 | 자료 동결 `48b28c4`, E1 실측·E2 미측정 | [입력 분리·자료 해시](experiments/synthetic-v1/README.md) · [채점 계약](INFERENCE_BENCHMARK.md) |
| CAUSE-01 | 개발·공개 E0 | 제품 `8a7ac87` 채택 | [원인 및 개입](experiments/CAUSE-01/RESULTS.md) |
| SYM-02 | 사전등록 E1·보충 개발/시험 | 제품 `89bdb65` 채택 | [후보 동결](experiments/SYM-02/FREEZE.md) · [결과](experiments/SYM-02/E1_RESULTS.md) |
| COVERAGE-03 | 고정 의무·개발 전수표·공식 B | 제품 `b2bd696` 채택 | [독립 실측](experiments/COVERAGE-03/RESULTS.md) |
| INTEGRATION-1-3 | E0·E1·커버리지·8개 제거 조합 | 제품 `b307b88` 채택, 공식 성능 게이트 미통과 | [비교](integration/phase1-3/PERFORMANCE_COMPARISON.md) · [결정](integration/phase1-3/INTEGRATION_DECISION.md) · [인수인계](integration/phase1-3/PHASE4_6_HANDOFF.md) |

실행마다 `experiments/<ID>/`에 사전등록과 원시 자료의 위치·해시를 기록하고, `metrics/<ID>/`에 행별 판정/집계, `logs/<ID>/`에 실행·독립 검토 로그를 보관한다. 기존 `capture/`, 루트 `metrics.json`과 기준선 `logs/`의 기존 파일은 고정 증거다. 대용량 또는 평가자 전용 자료는 관리자가 보관하고 재검증 가능한 위치와 지문만 공개한다. 실패, 무효, 보류, 롤백에도 ID를 남긴다.

### CAUSE-01 시작 명령

저장소 루트에서 아래 명령으로 개발 자료의 형식·컴파일을 확인하고 기존 개발 채점 행에서 고정 비교 집단을 다시 센다. 기준선 분석 엔진을 다시 실행할 필요 없이 시작할 수 있다.

```sh
opt=docs/optimization/2026-12-05
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=backend .venv/bin/python "$opt/experiments/synthetic-v1/verify.py" --split dev --compile
python3 - <<'PY'
import gzip
import json
from pathlib import Path

root = Path("docs/optimization/2026-12-05/capture")
rows = []
for panel in ("crosswalk-dev", "v2-dev"):
    with gzip.open(root / panel / "rows.json.gz", "rt") as src:
        rows.extend(json.load(src))
for mode in ("rules", "intent"):
    hits = [r for r in rows if r["mode"] == mode and r["detected"]]
    print(mode, sum(r["cause"] for r in hits), "/", len(hits))
PY
```

기대 출력은 A(`rules`) 1/23, B(`intent`) 6/20이다. 후보를 만든 뒤에는 [기준선의 공개 CLI 재현 절차](BASELINE.md)를 새 출력 경로에서 사용한다.

## CAUSE-01 완료

개발 194행의 시도 3종과 제한 조건 회귀, 신규 합성 8모델의 A/B 개입 검산, 직전·고정 후보 각각 공개 506회 실측을 보존했다. [사전등록](experiments/CAUSE-01/PROTOCOL.md) · [실패와 수정](experiments/CAUSE-01/DEVELOPMENT.md) · [채택 결과](experiments/CAUSE-01/RESULTS.md)

### COVERAGE-03 · 계약 커버리지

[개발용 전수표·채택 조건](experiments/COVERAGE-03/PROTOCOL.md)과 [동결 해시](experiments/COVERAGE-03/protocol.sha256)에 정적·동적·통합 비교 및 기존 공식 506회 보존 기준을 등록했다.

## Phase 7 · 결함 귀속, 정밀도 및 탐색 효율

기준선 `885dd6f`에서 단독 가설과 통합 후보를 반복 측정하고 `4bbfde0`을 제품 후보로 채택했다. 공개 정확도와 신규 기능 평가의 판정을 보존했다. 구문 캐시와 추정 반례 일괄 지연은 기각했다. [사전등록](phase7/PROTOCOL.md) · [채택·기각·실측 보고서](phase7/REPORT.md) · [개발 귀속 진단](phase7/ATTRIBUTION.md)

## Phase 4–8 완료된 실험

|ID|제품·자료 이력|최종 재검산|
|---|---|---|
|RESOURCE-04 · EXPAND-05 · LIVE-06|`583a7be` · `7abfbef` · `c371296`. 독립 보고 `53521b0` · `684dfdf` · `5bbe8b7`, 2차 통합 감사 `2b1a623`|[자원·채택·그래프의 현행 실측](phase8/inference/RESULTS.md)|
|PHASE7|제품 `4bbfde0`, 실험 기록 `a2f7050`|[기존 실험과 기각 사유](phase7/REPORT.md) · [귀속 제거 대조](phase8/ABLATION_REPORT.md)|
|P8-CAUSE · P8-EDGE · P8-RANK|보호 단일 개입 `e5060c8`, 관측 재사용 `2bc8481` 채택. 자원 귀속 `30a8cbe` 기각|[사전등록](phase8/PROTOCOL.md) · [동일 입력 반대 설계 대조](phase8/rank_trial.py) · [개발 집계](phase8/rank-dev-comparison.json)|
|P8-ABLATION|7모델 · 19조건 · 3회 및 넓은 도메인 12회|[단독·상호작용·제거 결과](phase8/ABLATION_REPORT.md)|
|P8-FINAL|기능 동결 `8a8e5d3`, 배포 후보 `4dd5ba2`|[최종 평가와 재현](phase8/FINAL_EVALUATION.md) · [전수 품질 검사](phase8/quality/REPORT.md)|

## 제출 준비 기준

Phase 8 제품 `4dd5ba2` 위에서 Phase 9 행사 평가 `74fdb46`를 완료했다. 방향과 근거는 [분야 비교](phase9-event-benchmark/DOMAIN_COMPARISON.md) 및 [제출 결정](../../submission-preparation/PRODUCT_DIRECTION.md)에 있다. 위 기록과 당시 실험의 판정을 보존한다.
