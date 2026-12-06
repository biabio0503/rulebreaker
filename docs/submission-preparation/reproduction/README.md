# 새 디렉터리에서 과거 평가 재현

이 절차는 UI 개편 전 제출 준비판 `60e73866155254475ad7780793df249379377948`에서 수행한 평가를 재현한다. `reproduce.sh`는 제품 기준 `74fdb466b1ad75571c44aa0057cf5d0c79597365`와 backend·benchmarks·frontend/src가 같은지 검사하므로 아래 고정 커밋에서 실행한다. 최신 제품의 설치·품질 검증은 [루트 README](../../../README.md)를 따른다.

전체 재현에는 E2 수집기·채점기를 보존한 `2b1a623754e194b9521e0280194a0344d8746d3b` 객체도 필요하다. 2026-12-06 KST 확인 시점에는 이 커밋이 현재 원격 브랜치 7개와 태그 2개의 어느 이력에도 포함되어 있지 않았다. GitHub API에서 커밋을 조회할 수 있었지만, 일반적인 새 clone에 필요한 객체가 들어 있거나 SHA로 fetch할 수 있음을 검증한 것은 아니다. 해당 객체를 포함한 기존 Git 사본이나 검증된 이력 백업이 있어야 전체 재현을 진행할 수 있다. 소스 ZIP에는 Git 이력이 없으므로 이 조건을 대신하지 않는다.

별도의 깨끗한 Git 사본에서 아래 객체 검사를 먼저 실행한다. 필요한 커밋과 원시 묶음이 있으면 고정 판본을 체크아웃한다. 이 판본의 루트에 잠금된 Python 3.11 가상환경과 프런트 의존성을 설치하고, 채점용 Python 3.14.7 및 자식 프로세스 RSS를 읽을 수 있는 환경을 준비한다.

```sh
(
  set -e
  git cat-file -e '60e73866155254475ad7780793df249379377948^{commit}'
  git cat-file -e '2b1a623754e194b9521e0280194a0344d8746d3b^{commit}'
  git cat-file -e '2b1a623754e194b9521e0280194a0344d8746d3b:docs/optimization/2026-12-05/integration/phase4-6/e2/raw.tar.gz'
  git checkout --detach 60e73866155254475ad7780793df249379377948
)
```

객체 검사나 체크아웃이 실패하면 다음 명령을 실행하지 않는다. 필요한 이력을 확보하고 위 검사를 통과한 뒤, 고정 판본의 의존성 설치를 마쳤을 때 전체 평가를 시작한다.

```sh
(
  set -e
  test "$(git rev-parse HEAD)" = 60e73866155254475ad7780793df249379377948
  git cat-file -e '2b1a623754e194b9521e0280194a0344d8746d3b:docs/optimization/2026-12-05/integration/phase4-6/e2/raw.tar.gz'
  scratch=$(mktemp -d)
  UV_PROJECT_ENVIRONMENT="$scratch/deps" uv sync --locked --extra dev --no-install-project --python python3.11
  bash docs/submission-preparation/reproduction/reproduce.sh "$scratch/results" "$scratch/deps/bin/python" "$(command -v python3.14)"
)
```

E0는 182+162+162회를 수집하고 원시 예측·채점·재생을 대조한다. 행사는 75개 모델의 A/B를 두 번 실행한다. E1과 독립 그래프, E2는 고정한 기존 실행기·채점기를 사용한다. 비교에서 비용 필드만 제외하고 원시 측정은 보존한다. [당시 실행과 동결 결과](../REGRESSION_REPORT.md)

`e2.sh`는 `2b1a623`의 수집기·채점기와 `phase7/run_e2.sh`를 사용한다. 기존 Phase 8 래퍼는 로컬 Phase 5 전체 아카이브를 읽는다. 공개용 비교 묶음은 `684dfdf:docs/optimization/2026-12-05/experiments/EXPAND-05` 아래 세 원본 tar의 다음 멤버를 바이트 그대로 담았다. 묶음의 소유자 필드는 비웠고 [SHA-256](SHA256SUMS)으로 확인한다.

| 원본 run.tar.gz | 비교에 필요한 멤버 |
|---|---|
| synthetic-v1 | e2-7abfbef/freeze.json, e2-7abfbef/grades.json.gz |
| supplement | scored.json, raw/paired-contracts.json, raw/decisions.json |
| reviewed-only | assessment/scored.json, opportunities.json, raw/paired-contracts.json, raw/family-contracts.json |

공개 실행에는 개인 경로가 담긴 이전 실패 덤프가 필요하지 않다. 로컬 전체 자료는 원래 `684dfdf` 및 원래 manifests에 보존했다. 봉인 게임은 이 절차의 입력에 포함되지 않는다.
