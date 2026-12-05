# Phase 12 회귀 검증

대상은 제품 엔진 `4dd5ba2`, 제출 준비 `60e7386`, 설계 `005787b`에서 시작한 통합 워크스페이스다. 소스·엔진 검증 환경은 macOS arm64, Python 3.11.18, Node 24.22.0, 잠금 버전 Chromium 156.0.8078.4다.

| 검사 | 실행 결과와 범위 |
|---|---|
| 구현 전 기준 | Python 967/967, Vitest 46/46, 타입 검사·빌드, 1440px에서 기존 키보드·보고서 E2E 1/1. 처음에는 샌드박스에서 포트 8011 바인딩이 거부되어 로컬 서버 실행 권한으로 재시험했다. [Python](logs/baseline-python.txt) · [단위](logs/baseline-unit.txt) · [기준 브라우저](logs/baseline-browser.txt) |
| Python 전체 | 967/967, 기존 핵심 분기 3,251/3,708 (87.68%). Ruff 검사·포맷, mypy 제품 105개 파일 통과. FastAPI TestClient의 기존 Starlette deprecation 경고 1건. [전체](logs/integrated-python.txt) · [분기](logs/core-coverage.txt) · [정적 검사](logs/python-lint.txt) · [타입](logs/python-types.txt) |
| 프론트엔드 | Vitest 53/53 (10개 파일), OpenAPI 대조, TypeScript, ESLint, Prettier 및 Vite 빌드 통과. [단위](logs/final-unit.txt) · [정적 검사](logs/frontend-static.txt) · [빌드](logs/final-build.txt) |
| 실제 브라우저 | Chromium 전체 188/188 통과. 기존 76개 작업과 새 워크스페이스 18개를 두 해상도에서 각각 실행해 기존 152건, 신규 36건을 확인했다. 독립 검토에서는 새 작업 18개를 세 해상도에서 반복해 54/54가 통과했다. 두 실행의 표본은 겹친다. [전체 로그](logs/final-browser.txt) · [독립 결과](logs/qa-final.txt) |
| API·CLI·예제 | 실제 API·오라클·CLI 관련 27/27. 4개 카탈로그 모델의 기본 분석 CLI를 별도로 실행했다. 실제 DB 재시작 후 A/B 증인 각각의 행동을 /simulate, /semantic/replay로 확인했다. 외부 연결 시도 0건. [관련 시험](logs/api-cli-oracle.txt) · [CLI 실측](logs/example-cli.json) · [독립 재생](logs/offline-api.json) |
| 의미론 회귀 | Phase 8 기존 공개 원시 결과에 대해 Studio 엔진 패킷 324/324, 단계별 독립 최초 관측 비교 95/95, 그래프 판정 3/3 일치. 기존 Studio·Markdown 표시 비교 98/98, 확정 발생 조건 88/88 일치. [패킷](logs/public-parity.json) · [화면·보고서 검사](logs/public-display.json) |
| 행사·게임 대표 입력 | 환불, 수정, 상태 한도, 추론 위험, 정상 VIP, 커넥트 포의 실제 API·재생을 다시 실행했다. 6개 캡처 전체의 SHA-256이 Phase 11 기준과 일치했다. [판정과 지문](logs/example-api.json) |
| 큰 결과·접근성 | 96수, 긴 식별자, 상태표 90행, 그래프 256노드·326간선과 제한 표기 확인. 세 해상도에서 브라우저 오류 0건. 각 흐름에서 판본 GET·검증·분석 요청이 각 한 번이었고 키보드 단계 이동과 실제 간선 선택을 확인했다. [계수와 소요 시간](logs/scale-browser.json) |
| 재배포 | 원장 272개와 브라우저 패키지 고지 9개·빌드 헬퍼 고지 2묶음을 검사했다. [감사](DEPENDENCY_AUDIT.md) |

공개 평가를 실행하는 backend·benchmarks·Phase 9 입력·오라클·채점기, 기존 예제 및 생성 API 계약의 diff는 Phase 11 기준에서 비어 있다. 새 공식 성능 점수를 산출하는 E0 506회와 행사 전체 A/B 2회 재채점은 실행하지 않았다. 이번 회귀는 동결 원시 판정과 현재 API 반환값을 비교하며 기존 성능 수치는 당시 평가에 귀속된다. 신규 봉인 데이터에 접근하지 않았다.

## 재현 명령

저장소 루트에서 아래 명령을 실행한다. 공개 패킷 도구는 출력 디렉터리에 요약 파일을 쓴다. 원래 평가 기록을 보존하려고 복사한 임시 디렉터리를 사용했다.

```sh
.venv/bin/python -m pytest --cov=rulebreak -q
.venv/bin/python -m coverage json -o /tmp/rulebreak-phase12-coverage.json
.venv/bin/python scripts/check_core_coverage.py /tmp/rulebreak-phase12-coverage.json
.venv/bin/python -m ruff check backend tests
.venv/bin/python -m ruff format --check backend tests
.venv/bin/python -m mypy backend/rulebreak
npm --prefix frontend run api:check
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend run format:check
npm --prefix frontend test -- --run
npm --prefix frontend run build
npm --prefix frontend run e2e
.venv/bin/python scripts/audit_offline_api.py
.venv/bin/python scripts/oss_inventory.py --check
.venv/bin/python scripts/check_license_artifacts.py --frontend frontend/dist
p12_out=$(mktemp -d)
cp -R docs/optimization/2026-12-05/phase8/public-final/capture "$p12_out/capture"
.venv/bin/python scripts/check_public_packets.py --root . --out "$p12_out/capture" --packets-out "$p12_out/studio.jsonl.gz"
node frontend/scripts/check-explanation.mjs "$p12_out/studio.jsonl.gz"
.venv/bin/python docs/design/phase11/evidence/capture.py "$p12_out/examples.json"
```

## 수정과 재검증

초기 통합 회귀 도중 독립 작업자가 J를 별도 요청 순서 시험으로 옮기면서 이미 수집된 두 테스트 이름을 워커가 찾지 못했다. 이 실행은 170/172였고, 새 시험을 고정한 뒤 전체 명령을 처음부터 재실행했다. [중간 로그](logs/browser-regression.txt) · [재실행](logs/final-browser.txt)

독립 검토에서 발견한 실제 원문 가시성, 초기 패널 면적, 판정 사유 확인, 중복 판본 조회 수정 내역은 [시각 검토](VISUAL_QA_REPORT.md)와 [결정 기록](DECISION_LOG.md)에 있다. Chromium 밖의 화면과 장시간 메모리 누수는 측정하지 않았다.

저장소 감사에서 시험 로그 11개가 개발자 홈 절대 경로를 포함한 것을 확인해 그 경로 접두사만 `~/`로 표기했다. 검사 결과, 오류 내용, 시간과 수치는 보존했다. 커밋된 파일은 `.venv/bin/python scripts/audit_tree.py --ref HEAD`로 다시 검사할 수 있다.
