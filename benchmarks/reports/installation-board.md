# 보드게임 확장판의 소스 ZIP 설치 검증

2026-12-04에 제품 커밋 `9e6c796cdc9ae058d8c637e702704c6f96db42fb`에서 새 Git 아카이브를 만들었다. 압축을 푼 사본에서 Python 테스트 **323개**, Vitest **4개**, Chromium Playwright **28개**가 통과했다. 건너뛴 테스트는 0개였다. README의 실제 서버에서도 한국어 규칙 입력부터 오류 재현, 수정, 재검증까지 확인했다.

## 원본과 설치 환경

- 소스 ZIP은 5,083,608바이트이며 SHA-256은 `0f9912a8a9198efa5458d469506d6215270ffc8b66353933a47596a40ea17776`이다. ZIP의 커밋 주석이 일치했고 CRC 검사를 통과했다. 파일 966개 각각의 Git blob ID를 `git ls-tree -rz`와 대조했다. 누락, 추가 및 내용 불일치는 각각 0개였다.
- 새 경로 `/private/tmp/rulebreak-board-install-27zottha/source`에서 시작했다. 압축 입력에는 `.git`, `.bootstrap`, `.venv`, `node_modules`, SQLite 데이터 파일이 없었다. 설치 후 Python의 `sys.prefix`는 이 사본의 `.venv`, 제품의 import 경로는 이 사본의 `backend/rulebreak`였다.
- 시험 호스트는 macOS 26.7.3 arm64, CPython 3.11.18, Node 24.22.0, npm 11.19.1이다. 기존 호스트의 Python 실행 파일을 새 작업 디렉터리에서 `python3.11`로 지정했다. 다운로드 캐시는 재사용했고 가상환경 두 개와 프런트엔드 의존성 디렉터리는 새로 만들었다. uv 0.13.12의 locked sync가 58개 패키지를, npm ci가 147개 패키지를 설치했다.
- 캐시 전용 npm 설치에는 고정된 `typescript-eslint` tarball이 없었다. uv 빌드에도 setuptools 메타데이터 조회가 필요했다. 레지스트리 접근을 허용한 README 설치가 통과했다. Chromium revision 1248과 ffmpeg는 호스트에 설치된 Playwright 캐시를 사용했다. 이 실행에서 측정한 플랫폼은 macOS arm64 하나다.

## 재현 명령

다음 명령은 빈 임시 경로에서 같은 제품 커밋을 설치한다. 호스트에 Python 3.11과 Node 24가 있어야 한다. 검증 시 아카이브의 실행 권한도 유지했다.

```bash
QA_DIR=$(mktemp -d)
git archive --format=zip -o "$QA_DIR/source.zip" 9e6c796cdc9ae058d8c637e702704c6f96db42fb
unzip -q "$QA_DIR/source.zip" -d "$QA_DIR/source"
cd "$QA_DIR/source"
python3.11 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.13.12
.bootstrap/bin/uv sync --locked --extra dev --python python3.11
npm ci --prefix frontend
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:"$QA_DIR/coverage.json"
.venv/bin/python scripts/check_core_coverage.py "$QA_DIR/coverage.json"
.bootstrap/bin/uv build --out-dir "$QA_DIR/dist"
npm run build --prefix frontend
npm test --prefix frontend -- --run
cd frontend
npx playwright install chromium
npm run e2e -- --reporter=line
```

## 실행 결과

| 확인 항목 | 관찰한 결과 |
| --- | --- |
| Python | pytest 323 passed, 15.63초. 코어 branch 968/1126 (85.97%). Ruff 통과, mypy 제품 모듈 57개 통과. Starlette TestClient의 httpx 사용 중단 예정 경고 1개. |
| 프런트엔드 | ESLint, TypeScript 검사, Vitest 2개 파일의 테스트 4개, Vite 프로덕션 빌드 통과. 가장 큰 JS 청크 500.55 kB, gzip 142.00 kB로 Vite 크기 경고가 있었다. |
| 실제 브라우저 | 테스트 전용 8011/4173에서 1280×800과 1440×900 각각 14개, 총 28개 통과. 51.3초. 각 화면 크기에서 문장 입력과 수정, 저장, 종료 가능성 확인을 실행했고 오델로와 커넥트 포 반례도 재생했다. |
| README 기본 서버 | 두 터미널에 해당하는 별도 프로세스에서 `.venv/bin/uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000` 및 `npm run dev --prefix frontend`를 실행했다. API와 5173 프록시 양쪽의 health가 HTTP 200과 `{"status":"ok"}`를 반환했다. 5173 HTML에서 React 루트 요소를 확인했다. 처음 만든 SQLite 파일은 추출 경로에 생성되었다. |
| 실제 HTTP 보드 흐름 | 공용 창고에 돌 7개, 한 번에 1개 또는 3개, 초과 금지, 마지막 돌에서 종료하는 한국어 문장을 전송했다. 초안 1개와 확인 요청이 반환되었다. 3개를 꺼낼 때 2개만 차감하도록 YAML 하나를 바꾸자 정상 기준 모드에서 `CONFIRMED`, 실제 잔량 5와 기준 잔량 4를 확인했다. HTTP 수리 응답의 후보를 새 분석 요청으로 다시 보내자 8개 상태를 방문하고 `PROVEN`, 반례 0건을 반환했다. 네 번의 POST가 모두 HTTP 200이었다. |
| Python 배포물 | sdist 145,291바이트, SHA-256 `c513fa77ba0c6c8566d05d8998973498d2832d219f8ef0508ae9716c3ddc59e2`. wheel 123,872바이트, SHA-256 `823116e71379415252c8dbac02c9448639339565993833240207bcaf736364e5`. |

빌드한 wheel을 소스 트리 밖의 별도 가상환경에 locked 런타임 제약으로 설치했다. 격리 모드 `python -I`로 그 환경의 `site-packages`에서 제품을 읽었다. 내장 예제 3개와 보호 시나리오 5·3·3개를 로드하고 세 모델을 컴파일했다. wheel에서 한국어 창고 규칙을 생성해 3, 3, 3, 1개 가져가기를 실행했다. 잔량은 4, 1, 1, 0이었고 세 번째 행동이 거부된 뒤 네 번째 행동에서 종료했다.

이 보고서는 위 커밋의 로컬 설치, 빌드 및 재생 결과다. 자연어 모델링 정확도와 결함 검출률은 별도 평가에서 측정한다. 공개 레지스트리 배포나 원격 CI를 수행하지 않았다.
