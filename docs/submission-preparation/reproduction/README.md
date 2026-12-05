# 새 디렉터리에서 평가 재현

전체 Git 이력을 받는 일반 clone에서 `feature/submission-polish`를 체크아웃한다. 과거 통합 보고 객체를 확인한다. 단일 브랜치로 받은 경우 `git fetch origin feature/integration-phase4-6`을 실행한다. 루트에 잠금된 Python 3.11 가상환경과 프런트 의존성을 먼저 설치한다. 채점용 Python 3.14.7 및 자식 프로세스 RSS를 읽을 수 있는 환경이 필요하다.

```sh
git cat-file -e '2b1a623^{commit}'
scratch=$(mktemp -d)
UV_PROJECT_ENVIRONMENT="$scratch/deps" uv sync --locked --extra dev --no-install-project --python python3.11
bash docs/submission-preparation/reproduction/reproduce.sh "$scratch/results" "$scratch/deps/bin/python" "$(command -v python3.14)"
```

E0는 182+162+162회를 수집하고 원시 예측·채점·재생을 대조한다. 행사는 75개 모델의 A/B를 두 번 실행한다. E1과 독립 그래프, E2는 고정한 기존 실행기·채점기를 사용한다. 비교에서 비용 필드만 제외하고 원시 측정은 보존한다. [이번 실행과 동결 결과](../REGRESSION_REPORT.md)

`e2.sh`는 `2b1a623`의 수집기·채점기와 `phase7/run_e2.sh`를 사용한다. 기존 Phase 8 래퍼는 로컬 Phase 5 전체 아카이브를 읽는다. 공개용 비교 묶음은 `684dfdf:docs/optimization/2026-12-05/experiments/EXPAND-05` 아래 세 원본 tar의 다음 멤버를 바이트 그대로 담았다. 묶음의 소유자 필드는 비웠고 [SHA-256](SHA256SUMS)으로 확인한다.

| 원본 run.tar.gz | 비교에 필요한 멤버 |
|---|---|
| synthetic-v1 | e2-7abfbef/freeze.json, e2-7abfbef/grades.json.gz |
| supplement | scored.json, raw/paired-contracts.json, raw/decisions.json |
| reviewed-only | assessment/scored.json, opportunities.json, raw/paired-contracts.json, raw/family-contracts.json |

공개 실행에는 개인 경로가 담긴 이전 실패 덤프가 필요하지 않다. 로컬 전체 자료는 원래 `684dfdf` 및 원래 manifests에 보존했다. 봉인 게임은 이 절차의 입력에 포함되지 않는다.
