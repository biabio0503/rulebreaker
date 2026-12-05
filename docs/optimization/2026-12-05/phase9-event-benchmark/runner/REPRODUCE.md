# 제품 실행과 예측 동결

저장소 루트에서 Python 3.11과 저장소의 잠금 의존성을 사용한다. 이 실행에서는 Phase 8의 잠금 환경인 형제 worktree의 Python을 재사용했다. 아래 명령은 새 경로에 결과를 보존한다.

```sh
b=docs/optimization/2026-12-05/phase9-event-benchmark
py=../rulebreaker-phase8/.venv/bin/python
out=$(mktemp -d)
"$py" -B "$b/runner/fingerprint.py" --check
"$py" -B "$b/runner/collect.py" --out "$out/first"
"$py" -B "$b/runner/collect.py" --out "$out/repeat"
"$py" -B "$b/runner/compare.py" "$out/first" "$out/repeat" --out "$out/repeat-comparison.json"
```

새 체크아웃은 저장소 루트에서 `uv sync --locked --extra dev --python python3.11`로 환경을 만든 뒤 `py=.venv/bin/python`을 사용한다. 동결한 본 실행은 `out="$b/raw"`를 사용했다. 보고서용 `environment.json`은 first의 환경 파일 사본이다. 각 캡처의 `freeze.json`은 실행 시각, 코드 및 각 실제 stdin의 SHA-256, 압축된 원시 예측과 환경 파일의 SHA-256을 포함한다. 행 키는 `<익명 ID>/A` 또는 `<익명 ID>/B`다.

사전 등록 시에는 같은 스크립트를 `--check` 없이 한 번 실행해 `inputs/revisions.json`을 생성했다. 컴파일러가 계산한 정규 모델 지문을 독립 그래프 인증서 검증에 사용한다. 이 단계는 엔진·검증 모듈이 로딩되면 오류를 낸다.

## 프로세스가 읽은 입력

수집기는 공개 `inputs/models`, `inputs/contracts`와 고정 Git 객체를 읽는다. 매회 고정 커밋 `4dd5ba2b830bafd845a8d8c4d591f9ea8a77836a`에서 `backend/rulebreak`, `benchmarks/worker.py`, `benchmarks/v2/worker.py`만 임시 디렉터리에 추출한다. 한 행마다 새 인터프리터를 띄운다. worker가 익명 모델 원문과 해당 모드 request를 표준 입력으로 받는다. A에는 `mode=rules`와 예산만, B에는 `mode=intent`와 예산 및 해당 설계 계약의 properties가 들어간다. 두 모드의 candidate 바이트는 같다.

제품은 빈 작업 디렉터리에서 `-I -B` 옵션으로 실행한다. 기존 공식 worker의 Python audit hook이 허용하는 파일 읽기 경로는 추출한 backend, Python 환경, 표준 라이브러리다. 네트워크 연결과 하위 프로세스 실행도 차단한다. 이 경계는 Python 애플리케이션 수준이며 모든 역할이 같은 OS 계정을 사용했다.

## 평가 단위와 비용

- **E0**는 고정 커밋의 V2 worker가 실행한 `verify_semantic` 원본 패킷이다. 깊이 24, 12,000 상태, 1,000,000 전이 시도, 탐색 3초를 A와 B에 동일하게 적용했다. B의 rule-check 옵션도 기존 V2의 기본값이다. 비교용 `elapsed_ms`는 worker가 입력을 읽은 직후부터 제품 모듈 로딩·컴파일·검증까지 측정한다. 별도 `cost.e0_wall_ms`는 부모 프로세스가 자식 생성부터 출력 회수까지 측정한다. `rss_bytes`는 worker 자체의 프로세스 최대 RSS다. 한 worker의 wall 제한은 18초, 최대 RSS 합격선은 역사적 V2 방식으로 반환 뒤 512 MiB를 검사한다. 제한 위반은 해당 분모에 남긴다.
- **E1**은 모드당 추가 worker 1개에서 대칭성 검사, 자원 보존 가설, 생존성 그래프, 계약 확장 제안과 그 가설의 잠재 위험 검사를 순서대로 실행한 원본 패킷이다. 그래프 질의에 외부 목표를 더하지 않는다. 각 제품 호출은 같은 탐색 예산을 받아 내부 한도를 적용하고 이 worker 전체에 별도 18초를 적용한다. 개별 채널이 끝날 때마다 표준 출력에 쓴다. 중단된 경우 완료된 채널과 중단 사유를 함께 보존한다. E0와 중복된 확정 경고가 E1 결과에 담길 수 있다. 계약 제안에 대한 채택은 수행하지 않았다.
- **원인 분석**은 모드당 추가 worker 1개다. 같은 입력의 E0를 다시 계산하고 확정 경고마다 제품의 `analyze_causes`를 실행한다. 평가자의 보호 수순은 제품에 제공하지 않는다. `cause.recomputed_findings`에 이 worker가 실제 받은 원인 분석 입력을 남겨 E0 증인과 대조할 수 있다. 각 `analyses[].index`가 그 목록의 경고를 가리킨다. 개입이 원인 자체를 입증했는지는 `minimal_sets`, `complete`, `scope`로 확인한다. E0 기본 원인 귀속 점수에는 E0 자체의 `findings[].causes`를 사용한다.
- 실행은 모드당 위의 세 자식 프로세스를 순서대로 사용한다. 따라서 한 번의 본 평가가 150행, 450 자식 프로세스이고 두 번의 수집은 총 300행, 900 자식 프로세스다. 재현 비교에서는 각 채널의 `elapsed_ms`와 `rss_bytes`, 부모의 wall 측정만 제외하며 전체 원본은 보존한다.
