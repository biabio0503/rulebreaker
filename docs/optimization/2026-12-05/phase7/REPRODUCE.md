# 재현

제품은 4bbfde0918db78176fc114560d67d8b18fc48dd4에서 고정했다. 아래 명령은 이 제품 트리와 보고서의 phase7 스크립트, 잠금 파일로 설치한 Python 3.11 환경을 사용한다. 평가할 때에는 비어 있는 결과 경로에서 실행한다. 기존 결과가 있으면 새 작업 사본을 사용한다. 공식 채점기와 동결 데이터를 수정하지 않는다. 다음처럼 보고서가 있는 저장소에서 고정 제품의 새 작업 트리를 만들고 실행 스크립트만 복사하면 결과 경로가 비어 있다. 해당 저장소에는 과거 보고서 커밋 2b1a623과 684dfdf도 있어야 한다.

```sh
D=docs/optimization/2026-12-05/phase7
REV=4bbfde0918db78176fc114560d67d8b18fc48dd4
REPRO=$(mktemp -d)
git worktree add --detach "$REPRO/product" "$REV"
cp "$D"/*.py "$D"/*.mjs "$D"/*.sh "$REPRO/product/$D/"
cd "$REPRO/product"
uv sync --locked --extra dev --python python3.11
npm ci --prefix frontend
npm ci --prefix scripts/contracts
```

브라우저 검증은 README의 Chromium 설치 절차를 따른다.

```sh
D=docs/optimization/2026-12-05/phase7
REV=4bbfde0918db78176fc114560d67d8b18fc48dd4
P=.venv/bin/python
mkdir -p "$D/logs"
"$P" "$D/measure.py" --candidate "$REV" --runs 7 --out "$D/final-trials.json"
bash "$D/run_public.sh" "$REV"
"$P" "$D/public_probe.py" "$REV" "$D/e0" "$D/public-probe.json.gz"
"$P" "$D/public_probe.py" --v1-duties "$REV" "$D/e0" "$D/v1-duties.json.gz"
"$P" "$D/measurement_summary.py"
bash "$D/run_inference.sh" "$REV"
node "$D/compare_overlap.mjs"
"$P" scripts/audit_public_explanations.py "$D/e0" "$D/explanations.json"
"$P" "$D/development.py"
"$P" scripts/check_public_packets.py --root . --out "$D/e0" --packets-out "$D/studio.jsonl.gz"
node frontend/scripts/check-explanation.mjs "$D/studio.jsonl.gz" > "$D/studio.json"
"$P" "$D/compare.py"
"$P" "$D/paired.py" "$REV"
"$P" "$D/regression_history.py"
"$P" -m pytest -q --cov=rulebreak --cov-branch --cov-report=json:.bootstrap/coverage.json
bash "$D/check_oracles.sh"
npm --prefix frontend run e2e -- tests/e2e/explanation/cause-analysis.spec.ts --reporter=line
```

E2는 제품이 설치되지 않은 잠금 의존성 전용 Python과 별도 채점 Python 3.14.7을 사용한다. 아래의 `DEP_PY`, `SCORER_PY`, `E2`는 각각 두 인터프리터의 절대 경로와 새 평가 디렉터리다. `REFS`에는 Phase 5 보고 커밋 684dfdf의 EXPAND-05에서 synthetic-v1/run.tar.gz, supplement/run.tar.gz, reviewed-only/run.tar.gz를 synthetic, supplement, reviewed로 각각 푼다. reviewed-only의 동결 측정기는 제품 자식 프로세스의 RSS를 ps로 읽는다. 모델·계약·보호 입력만 제품 프로세스에 전달한다.

```sh
bash "$D/run_e2.sh" "$REV" "$DEP_PY" "$SCORER_PY" "$E2"
SCORER_PYTHON="$SCORER_PY" bash "$E2/commands/reviewed.sh" "$DEP_PY" "$PWD"
"$SCORER_PY" "$E2/commands/summarize.py" "$REFS"
```

기준선 885dd6f는 별도 제품 커밋이고 감사 보고서 2b1a623에는 원시 비교 자료가 있다. 실제 실행 순서는 개발 단독 시험 → 첫 동결 후보 38fb9d3 506회 → 기준선 재측정 → 첫 후보 반복 → 별도 합성 경계 문제 수정 → 최종 개발 반복 실험 → 최종 후보 506회 두 번 → 계측 506회 → 선택 기능 평가다. 공식 3회 실행 스크립트는 기준선 재측정 시점을 선택할 수 있다.

로그는 실행 결과를 보존하면서 로컬 경로와 터미널 제어 문자, 줄 끝 공백을 정리했다. 변환 전후 SHA-256을 [로그 지문](log-digests.json)에 기록했다. 공식 원시 예측·채점·동결 파일은 생성된 바이트를 그대로 보존했다. 공개 81쌍 짝측정은 E2 채점 완료 후 독립 실행했다.
