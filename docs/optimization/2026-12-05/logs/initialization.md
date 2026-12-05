# 추론 개발 준비 검증 · 2026-12-05 KST

검사 대상은 보고서 커밋 `958d1fe`에서 분기한 로컬 최적화 작업 트리다. 아래 횟수는 이번 무결성 검사와 평가자료 검산의 결과다. E0 제품 재실행과 E1/E2 제품 성능 측정은 수행하지 않았다.

| 검사 | 관측한 결과 |
|---|---|
| 기준선 보존 | 기준선 브랜치와 원래 작업 트리 HEAD가 `958d1fe30418f28198bd11ea7f1188a694a65d1b`다. 기존 날짜 폴더의 추적 파일 82개를 보존했다. 캡처 Git tree는 `a0286c59eee52a6b21167c0b1a703c77eeae1b5a`다. |
| 원시 예측·채점 및 환경 | `environment.json`의 캡처 파일 35/35와 평가·잠금 파일 21/21의 SHA-256 일치. 기존 평가 데이터 네 묶음의 파일 수와 지문 모두 일치(정답 13, 변이 182, 게임 24, 카탈로그 6개 파일). |
| 공개 개발 대조 | V1 개발 90행·교차 개발 180행·신규 공개 개발 14행 모두 원시/채점 행 키 일치. V1에서는 29행을 탐지하고 2행의 원인이 맞았다. 교차 패널은 탐지 38행·원인 3행, 신규 공개 패널은 탐지 5행·원인 4행이었다. A/B 원인 개선의 고정 비교 집단은 43개 탐지 중 정확 원인 7개다. 검증·공개 최종의 개별 오답은 개발 과제 선정에 사용하지 않았다. |
| 기존 독립 채점기 | 기준선 환경의 Python 3.11로 `python -m pytest -p no:cacheprovider -q benchmarks/v2/test_scoring.py` 실행, 3 passed. |
| 실행 경계 | 기준선 대비 제품·공식 평가 경로 변경 0건. 신규 봉인 3게임의 비공개 디렉터리는 접근하지 않았다. |

## 합성 자료 검산

코퍼스 커밋은 `48b28c4`, manifest SHA-256은 `d2b192f87f7c04a5de1c5c3d2ff16ae0130aa73cb8c2bee397894cb955280cb4`다. 개발과 검증에 각 2가족을 두고 가족마다 양성 1·정상 1모델을 배정했다. manifest에 등록한 파일 24개가 모두 일치했다.

- 평가 작성자는 규칙 원본 8개와 계약을 결합한 모델 8개를 컴파일했다. 입력 쌍 8개 모두 기존 `/api/v1/semantic/intent-file`의 계약 파서·바인더도 통과했다. 사전 검토에서 초안의 모델 ID가 평가 사례 ID와 같음을 발견했다. 결과 수집 전에 모든 제품 원문의 ID를 같은 값으로 바꾸고 사례·가족 ID 유출 검사를 추가한 뒤 파일을 동결했다.
- 두 번째 검토자는 제품을 호출하지 않고 독립 `benchmarks/oracle.py::Reference`로 유한 상태를 전수 조사했다. 도달 상태 70개·행동 시도 455개(승인 62, 거부 393), 계약 기회 65개(성립 32, 위반 4, 제외 29), 공허한 모델×계약 2개, 보호 수순 18개와 각 모델의 등록 예외가 키와 일치했다. 양성 4개에서 최단 관측과 단일 원인 표현의 차이를 확인했다.
- 이 검산은 고정 입력과 키의 의미 일치에 대한 것이다. 가족당 독립 라벨 작성자는 한 명이며 두 검토 역할이 같은 OS 계정을 쓴다. 복합 원인, 복수의 동등 원인, 새로운 실제 게임 일반화와 추론 엔진의 출력 성능은 미측정이다.

## 재검사

저장소 루트에서 기존 공개 캡처와 채점 도구의 바이트를 읽기 전용으로 대조할 수 있다.

```sh
python3 - <<'PY'
from hashlib import sha256
from pathlib import Path
import json
import subprocess

root = Path("docs/optimization/2026-12-05")
baseline = json.loads((root / "environment.json").read_bytes())
for folder, field in [(root / "capture", "raw_capture_sha256"),
                      (Path("."), "evaluation_and_lockfile_sha256")]:
    for name, expected in baseline[field].items():
        assert sha256((folder / name).read_bytes()).hexdigest() == expected, name
    print(field, len(baseline[field]))
for group, expected in baseline["data_manifests"].items():
    names = subprocess.check_output(["git", "ls-files", "-z", "benchmarks/" + group])
    files = [Path(n.decode()) for n in names.split(b"\0") if n]
    hashes = {p.as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}
    packed = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    assert len(files) == expected["files"]
    assert sha256(packed).hexdigest() == expected["sha256"], group
    print(group, len(files))
PY

git rev-parse feature/ab-baseline-2026-12-05
git rev-parse HEAD:docs/optimization/2026-12-05/capture
git diff --exit-code 958d1fe HEAD -- backend frontend benchmarks scripts BENCHMARK_V2.md
```

[합성 자료의 검산과 독립성](../experiments/synthetic-v1/README.md) · [추론 평가 계약](../INFERENCE_BENCHMARK.md)

합성 검산은 평가자가 저장소 루트에서 실행한다. 여기서 `PYTHONPATH`는 같은 리비전의 DSL 또는 독립 오라클만 가리킨다. 검증 분할의 개별 라벨은 출력하지 않는다.

```sh
opt=docs/optimization/2026-12-05
corp="$opt/experiments/synthetic-v1"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=backend .venv/bin/python "$corp/verify.py" --split all --compile
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=benchmarks .venv/bin/python "$opt/experiments/audit_synthetic_v1.py" "$corp"
(cd "$corp" && shasum -a 256 -c manifest.sha256)
(cd "$opt" && shasum -a 256 -c metrics/protocol-v1.sha256)
```
