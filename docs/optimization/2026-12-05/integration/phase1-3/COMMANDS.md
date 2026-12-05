# 실행 위치와 재현

모든 명령은 통합 worktree 루트에서 실행한다. Python 3.11과 Node 24, lockfile에 맞는 프로젝트 가상환경, 프론트 및 OpenAPI 생성기용 node_modules를 사용한다. 원시 수집기는 기존 목적지를 거부하므로 재현에는 새 worktree와 비어 있는 결과 경로를 쓴다. 아래 명령은 실제 기록 경로를 보여 준다. 재수집할 때는 결과 디렉터리를 `D` 환경 변수로 내보내고, 실행 스크립트 자체는 체크아웃한 원래 경로에서 호출한다. 비교·보고서 조립용 Python 스크립트는 자신의 디렉터리에 놓인 증거를 읽는다. 로그의 경로와 행 끝 공백을 정리한 경우 원본과 배포본의 지문을 [로그 해시](log-normalization.json)에 남겼다.

```sh
D=docs/optimization/2026-12-05/integration/phase1-3
E=docs/optimization/2026-12-05/experiments
REV=b307b887888289d9ab9362a57ac18e11200e1801
.venv/bin/python scripts/run_public_baseline.py all --revision 8bcce9e --jobs 1 --out "$D/phase12"
.venv/bin/python scripts/summarize_public_baseline.py --out "$D/phase12" --metrics "$D/phase12.json"
bash -x "$D/run_evaluation.sh" "$REV"
bash -x "$D/run_supplement.sh" "$REV"
.venv/bin/python "$D/compare_captures.py"
.venv/bin/python "$D/compare_features.py"
.venv/bin/python "$D/ablation.py"
bash "$D/run_quality.sh" "$REV"
sh scripts/audit_offline_install.sh
scripts/check_offline_browser.sh
```

`run_quality.sh`와 오프라인 설치에는 `RULEBREAK_UV`(설치된 uv 실행 파일), `RULEBREAK_PYTHON`(3.11), `UV_CACHE_DIR`, `npm_config_cache`를 로컬에 맞춰 지정한다. 개발 비용 비교에는 고정 후보의 [paired_cost.py](../../experiments/COVERAGE-03/paired_cost.py), 같은 합성 입력의 [trial_cost.py](trial_cost.py)를 사용했다. 최초 후보 `15e86ad`와 비용 실험 `2aaaec2`의 작업 트리 경로를 차례로 전달하면 5회 교차 순서 × 호출 100회의 가족 분류를 비교할 수 있다.

기준선 첫 실행에서 macOS `time -lp` 부가 시스템 통계 조회가 수집·채점 완료 직후 차단됐다. 10개 패널과 원시 해시·분모를 검산한 뒤 `resume-after-baseline`으로 집계부터 계속했다. 벽시계는 `time -p`, 개별 RSS는 원래 worker가 기록했다. Python 패키지 설치 검증과 외부망 차단 Chromium은 로컬 소켓을 허용하는 환경에서 실행했다. 경로를 포함한 진단 로그는 배포 가능한 상대 표기로 정리한다. 예측·채점 파일의 동결 바이트는 이 처리에서 제외한다.

마감 검사와 보고서 조립에 사용한 명령은 다음과 같다.

```sh
bash "$D/run_e1_comparisons.sh"
.venv/bin/python "$D/repeat_slow_rows.py"
.venv/bin/python "$D/summarize_integration.py"
git archive --format=zip -o .bootstrap/report.zip HEAD
.venv/bin/python scripts/audit_tree.py --ref HEAD --zip .bootstrap/report.zip --release
```

제품 동결 뒤에 추가한 제어 시계 경계 회귀 2개는 보고서 커밋에 포함한다. 최종 Python 899개는 이 두 검사를 포함하며 제품 소스와 배포 대상은 동결 제품과 같다.
