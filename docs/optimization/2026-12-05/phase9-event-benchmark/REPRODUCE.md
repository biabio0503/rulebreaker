# Phase 9 실행·재현 명령

저장소 루트에서 실행한다. Python 3.11과 이 저장소의 잠금 의존성을 사용한다. 이 측정의 인터프리터는 `../rulebreaker-phase8/.venv/bin/python`이었다. 단독 체크아웃에서는 `uv sync --locked --extra dev --python python3.11` 후 `py=.venv/bin/python`으로 바꿀 수 있다. Git 이력에는 고정 제품과 Phase 8 공개 보고서 객체가 있어야 한다.

## 사전등록과 입력 검증

```sh
b=docs/optimization/2026-12-05/phase9-event-benchmark
py=../rulebreaker-phase8/.venv/bin/python
out=$(mktemp -d)
git rev-parse 4dd5ba2 fb922c7
git diff --exit-code 4dd5ba2 fb922c7 -- backend frontend benchmarks tests README.md uv.lock
"$py" -B "$b/author/build.py" --out "$out/authored"
diff -rq "$b/inputs/models" "$out/authored/inputs/models"
diff -rq "$b/inputs/contracts" "$out/authored/inputs/contracts"
for name in cases author-certificates family-policies source-register; do
  cmp "$b/oracle/$name.json" "$out/authored/oracle/$name.json"
done
"$py" -B "$b/runner/fingerprint.py" --check
"$py" -B "$b/scoring/preflight.py" --out "$out/preflight.json"
cmp "$out/preflight.json" "$b/grades/preflight.json"
"$py" -B "$b/analysis/certify.py" > "$out/split-audit.json"
cmp "$out/split-audit.json" "$b/oracle/split-audit.json"
"$py" -B "$b/scoring/test_evidence.py"
"$py" -B "$b/analysis/test_metrics.py"
"$py" -B "$b/analysis/seal.py" input --check
```

전용 worktree는 Phase 8 저장소에서 `git worktree add -b feature/event-generalization-benchmark ../rulebreaker-phase9 fb922c7`로 만들었다. 당시 입력을 생성한 순서는 author/build.py → runner/fingerprint.py → scoring/preflight.py → analysis/certify.py → analysis/seal.py input이었다. 작성자 해시와 별도로 독립 SHA-256 목록 183개를 커밋 `a126ac2`에서 동결했다. 최초 수집보다 앞선 이 커밋에서 제품, 분석자, 채점 경계와 예산을 재현할 수 있다.

## 새 예측 두 번 수집하기

```sh
"$py" -B "$b/runner/collect.py" --out "$out/first"
"$py" -B "$b/runner/collect.py" --out "$out/repeat"
"$py" -B "$b/runner/compare.py" "$out/first" "$out/repeat" --out "$out/raw-repeat.json"
"$py" -B "$b/runner/compare.py" "$b/raw/first" "$out/first" --out "$out/raw-vs-published.json"
"$py" -B "$b/scoring/grade.py" "$out/first" "$out/fresh-grades-first.json.gz"
"$py" -B "$b/scoring/grade.py" "$out/repeat" "$out/fresh-grades-repeat.json.gz"
```

최초 측정에서는 `$out/first`, `$out/repeat`에 해당하는 실제 목적지가 각각 `$b/raw/first`, `$b/raw/repeat`였다. 각 수집은 완료 시 새 목적지에 즉시 압축 원본과 해시 영수증을 기록한다. 두 원본이 동결된 다음 채점했다. `raw/repeat-comparison.json`은 비용 외 필드별 비교다. 실제 논리적 실행 150행은 A와 B 각 75회이며 반복을 더하면 300행이다. E1·원인 보조 분석까지 포함한 새 자식 프로세스는 매회 450개, 두 번 합쳐 900개이다. 운영체제, CPU, 파이썬, 라이브러리, worker/제품 지문 및 측정 시각은 environment.json에 있다.

## 보존된 원본부터 채점과 수치 재현

```sh
"$py" -B "$b/runner/compare.py" "$b/raw/first" "$b/raw/repeat" --out "$out/published-repeat.json"
cmp "$out/published-repeat.json" "$b/raw/repeat-comparison.json"
"$py" -B "$b/scoring/grade.py" "$b/raw/first" "$out/first.json.gz"
"$py" -B "$b/scoring/grade.py" "$b/raw/repeat" "$out/repeat.json.gz"
cmp "$out/first.json.gz" "$b/grades/first.json.gz"
cmp "$out/repeat.json.gz" "$b/grades/repeat.json.gz"
"$py" -B "$b/analysis/metrics.py" > "$out/metrics.json"
cmp "$out/metrics.json" "$b/metrics.json"
"$py" -B "$b/reporting/tables.py" report > "$out/report-tables.md"
"$py" -B "$b/reporting/tables.py" comparison > "$out/comparison-tables.md"
"$py" -B "$b/reporting/diagnostics.py" > "$out/diagnostics.json"
cmp "$out/diagnostics.json" "$b/grades/diagnostics.json"
"$py" -B "$b/reporting/verify.py"
"$py" -B "$b/analysis/seal.py" result --check
git diff --exit-code fb922c7 HEAD -- backend frontend tests benchmarks README.md uv.lock
```

원래 채점 목적지는 `grades/{first,repeat}.json.gz`였다. 그 후 `scoring/compare.py`로 `grades/repeat.json`을 생성했다. `first.json.gz`의 각 행에는 독립 재생한 프레임 수, 초기 상태, 소스 위치, 관측값, 발생 지점, 표적 일치, 추가 원인 집합과 계약별 공허 여부가 있다. `raw/{first,repeat}/predictions.json.gz`은 경고와 그래프를 포함한 원시 출력이다. 보드게임 비교는 고정된 Phase 8 공개 V2 다섯 패널의 보존 자료에서 산출한다.
