# 합성 추론과 독립 대조 재현

제품은 `8a8e5d3626a7b24acadc58700a70723f59b58a45`에서 고정했다. 이 커밋의 백엔드와 Phase 8 평가 스크립트가 있는 체크아웃에서 실행한다. 작업자에게는 모델·공급 계약·탐색 한도 또는 보호 수순 등 해당 조건에서 허용한 입력만 제공한다. 정답 대조는 기존 평가자가 수행한다. 역할과 프로세스를 분리한 로컬 실행으로, 외부 인적 맹검 효과는 측정하지 않았다.

다음 명령은 잠금 파일에 설치한 Python 3.11과 과거 제품·평가자 Git 객체를 사용한다. `SCORER_PY`에는 Python 3.14.7 실행 파일의 절대 경로가 필요하다. E2의 피크 메모리 평가에는 로컬 자식 프로세스의 RSS를 조회할 권한이 필요하다.

```sh
rev=8a8e5d3626a7b24acadc58700a70723f59b58a45
f=docs/optimization/2026-12-05/phase8/inference
scratch=$(mktemp -d)
uv sync --locked --extra dev --python python3.11
UV_PROJECT_ENVIRONMENT="$scratch/deps" uv sync --locked --extra dev --no-install-project --python python3.11
bash "$f/run.sh" "$rev" "$scratch/evidence"
bash "$f/e2.sh" "$rev" "$scratch/deps/bin/python" "$SCORER_PY" "$scratch/e2-work" "$scratch/e2"
.venv/bin/python "$f/compare.py" "$scratch/evidence" docs/optimization/2026-12-05/phase7 "$scratch/phase7-comparison.json"
```

- `run.sh`는 사전등록 및 자료 SHA-256과 E1 채점기 대조를 먼저 확인한다. 동결 E1은 최초 제품·후보 끔·후보 켬을 수집한다. 자원 보충 개발·검증에서는 최초 제품, Phase 1–3 통합판, 후보 끔, 대칭 켬, 자원 추론 켬을 같은 모델로 실행한다. 원래 동결 패널에서는 자원 추론을, 공개 개발 입력에서는 자원과 대칭을 실행한다. 각 단계의 완료 출력과 채점 파일은 [새 측정 자료](evidence/)에 있다.
- 그래프는 독립 유한 전이표로 도달·종료·폐쇄·부분 확장을 확인한다. 계약 커버리지와 공허성에는 주 탐색 모니터와 별도 전수표를 사용한다. 원인 분석은 검산된 개입과 보호 수순 조건을 요구한다. 보충 대칭 시험은 고정 배포본의 오라클과 채점기 SHA를 확인한 뒤 개발·시험을 각각 채점한다.
- `e2.sh`는 Git 객체 `2b1a623`에서 기존 수집·채점 명령을 복원한다. 사전 작성 방식, 출력 검토, 보충 제안 채널, 승인 계약만 채택한 조건을 차례로 실행한다. 이전 Phase 5 참조는 `684dfdf`에서 추출한다. [E2 요약](e2/summary.json)에 독립 채점, 입력·채택 계약 지문, 과거와 짝지은 행 수를 기록했다. [E2 원시 출력과 채점](e2/raw.tar.gz)은 제품의 제안·반례와 채택 결정을 포함한다.
- [직전 통합판과 비교](phase7-comparison.json)는 실행시간·RSS를 뺀 채점 결과를 같은 모델·조건끼리 비교한다. 같은 호스트에서 다른 검증이 함께 실행됐다. 단일 실행 비용은 각 평가의 요약과 원시 출력에서 확인할 수 있다. 이 실행으로 지연 개선량을 추론하지 않는다.

최초 수집 도중 합성 오라클 재현 명령을 래퍼에 추가해 기존 bash 프로세스가 자원 패널 뒤에서 종료코드 2로 멈췄다. 이 시도는 임시 경로에 보존했다. 오라클 모듈 위치를 지정하고, 고정한 래퍼와 빈 디렉터리에서 처음부터 다시 실행해 종료코드 0을 확인했다. E2도 별도 프로세스에서 종료코드 0을 확인했다. [실행 로그 지문](logs.json) · [중단 시도](inference-interrupted.log) · [최종 수집](inference.log) · [E2 채점](e2.log)

공개 로그에서는 로컬 경로를 치환했다. 원본과 공개 로그의 지문은 실행별로 남겼다. 동결된 원시 예측은 바이트 단위로 보존했고, E2 보관 파일에서는 macOS 파일시스템 메타데이터를 제외했다. 이 디렉터리에서 `shasum -a 256 -c MANIFEST.sha256`로 공개 파일을 검산할 수 있다.
