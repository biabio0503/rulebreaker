# Round 21 독립 설치와 실브라우저 QA

검증 대상은 제품 커밋 `dbb731a42da173d75561933e4381b2dcb2d0b681`이다. 2026-12-04 macOS 26.7.3 arm64 호스트의 새 경로 `/private/tmp/rulebreak-round21-9ncse3ah`에서 개발 작업 사본과 분리했다. 호스트의 CPython 3.11.18과 Node 24.22.0, npm 11.19.1을 사용했다. 다운로드 캐시, Python 가상환경, node_modules, Playwright 브라우저 설치 경로, 데이터베이스, 서버 프로세스와 빌드 출력은 이 QA 실행에서 새로 생성했다.

## 소스와 설치

- Git 소스 ZIP은 5,864,723바이트이며 SHA-256은 `b8460f0cb1a5a3da73340de6e6a9d3ce6a18e5beabad63f2cff487bcfe15900a`이다. 커밋 주석과 CRC, 추적 파일 1,033개의 Git blob ID를 모두 확인했다. 별도 임시 bare 복제본에 패키지의 release audit을 실행해 추가·누락·비밀·내용 불일치 판정 0건을 확인했다.
- 압축을 푼 경로에 기존 .git, 가상환경, node_modules, dist, SQLite가 없음을 확인했다. 초기 추출 도구가 ZIP의 일부 권한 필드를 000으로 적용해 읽기 오류가 났다. 같은 커밋의 Git 모드(일반 파일 1,032개, 실행 파일 1개)를 복원해 다시 설치했다. 같은 ZIP을 표준 `unzip`으로 별도 디렉터리에 다시 풀자 1,033개의 내용과 모든 권한이 바로 일치했다.
- uv 0.13.12로 locked sync를 수행해 58개 Python 패키지, npm ci로 147개 npm 패키지를 설치했다. import 경로와 가상환경이 모두 임시 사본을 가리켰다. README의 상대 경로 링크 36개(디렉터리 1개 포함)가 실제로 존재했다.

## 단위·통합 및 배포 검사

| 검사 | 관찰 결과 |
| --- | --- |
| Python 전체 | pytest 358 passed, 0 skipped, 16.26초. 핵심 분기 986/1144 (86.19%). Starlette TestClient의 httpx 사용 중단 예정 경고 1건. |
| 보드 문법·보드 API·초안 무결성 | 세 테스트 파일을 별도로 재실행해 67 passed, 0 skipped. 이 67개는 전체 358개에 포함된다. |
| 정적 검사 및 SPA | Ruff와 mypy 제품 파일 57개, 프런트엔드 ESLint·TypeScript 통과. Vitest 2개 파일, 4 passed. Vite 프로덕션 빌드 통과. 가장 큰 JS 청크 501.44 kB, gzip 142.19 kB 크기 경고가 있었다. |
| 고지 | 검증 도구에서 의존성 270개와 원문 해시, 도구 기록 21개, 고정한 GitHub Actions 3개를 확인했다. 브라우저 배포물에서 MIT와 모듈 7개·빌드 도우미 2개 고지, wheel·sdist에서 MIT 메타데이터와 선언한 고지 원문 일치를 확인했다. |
| 배포 파일 | wheel 128,319바이트, SHA-256 `871e1b9548cddc7726d98bbc176c581ba7da776b531ba18d8bd85c562e0f0d0b`. sdist 156,067바이트, SHA-256 `032f353cc9c2b3d508b879009f01c746649f3dd36704774551eda77c71cbd43d`. |
| 설치형 wheel | 소스 트리 외부의 새 Python 가상환경에 wheel과 lock에 맞는 런타임 의존성을 설치했다. `python -I`가 해당 site-packages에서 패키지를 읽었고 내장 예제 3개와 보호 시나리오 5·3·3개를 로드했다. 23개의 부품을 3명 중 2번부터 세 개씩 가져가는 새 영문 규칙에서 1번의 선행 시도는 거절되고 2·3번의 행동은 허용되어 잔량이 23→20→17로 바뀌었다. |

## Chromium 회귀

Playwright 1.64.1이 다운로드한 Chrome Headless Shell 156.0.8078.4(revision 1248)로 11개 테스트 파일을 실행했다. 1280×800에서 15개, 1440×900에서 15개, **30 passed, 0 skipped, 52.2초**였다. 새 버전 저장 직후 반환된 버전을 재요청 없이 시뮬레이터에서 여는 회귀가 두 폭에서 통과했다. 보드 사용자 흐름은 자연어 후보 → 기준 비교·반례 재생 → 수정·재검증 → 저장 → 종료 경로 → 설계 의도 위반의 경과·기한 관측값 순으로 통과했다.

실행 중 새로 저장된 두 폭의 수정 후보 PNG도 직접 열어 확인했다. 수정 전 잔량의 변화 7→5, 소스 식 `pile_1 - 2`→`pile_1 - 3`, 검사 범위·보호 시나리오 미제공·8개 재탐색 상태와 적용 버튼이 보였다. 테스트 종료 후 `.last-run.json`의 실패 목록은 비었고 8000·5173·8011·4173에 남은 리스너가 없었다. 제품 소스, 스냅샷, CI 기준은 변경하지 않았다.

## 실제 README 서버와 화면 점검

새 Uvicorn(8000)과 Vite(5173)를 실행했다. 직접 호출한 health와 5173 프록시 양쪽에서 HTTP 200·`{"status":"ok"}`였고 HTML의 React 루트와 실제 내장 예제 3개를 확인했다. 첫 실행은 README 기본 파일을, 재진단은 작업 전용 별도 SQLite 파일을 사용했다.

공식 Chrome for Testing 156.0.8078.4에서 두 화면 크기마다 프로젝트를 만들고 한국어 ‘돌 7개에서 1개 또는 3개 가져가기’ 문장을 Studio에 입력했다. 생성한 후보를 명시적으로 반영한 뒤 응답 기한 1수 안에 남은 돌이 0개가 되어야 한다는 의도를 검사했다. 브라우저가 실제 `/api/v1/draft`와 `/api/v1/board/analyze`에 요청했고 각 호출이 200을 반환했다.

| 실제 캡처 | 관찰 |
| --- | --- |
| 1280×800 | 기대 조건 칸은 다음 줄에 놓였다. ‘확인된 차이’, 기대 true·실제 false와 관측표의 남은 돌 6, 경과 1, 기한 1, 판정 사유 deadline을 구별해 읽을 수 있었다. 문서 너비 1280px. |
| 1440×900 | 기대 조건까지 같은 행에 표시되었다. 기한 레이블은 두 줄이고 다른 필드와 겹치지 않았다. 동일하게 6·1·1·deadline이 표시되었고 문서 너비 1440px이었다. |

첫 새 브라우저에서 탭 아이콘 `GET /favicon.ico`가 404여서 콘솔 오류 0개를 요구한 별도 점검은 실패했다. 오류 URL을 수집해 재실행하니 1280에서 favicon 404 한 번, 같은 브라우저의 1440 컨텍스트에서 콘솔 오류 0건이었다. 두 화면에서 실행 중 JavaScript 예외는 관찰되지 않았다. 캡처는 임시 경로의 `observed-1280.png`, `observed-1440.png`로만 보관했다. SHA-256은 각각 `fac5e565c78f7a383e53f6807cc3abf58a5346c5303b9e41f507c59e15ad48eb`, `e06297ed0069ecfd29db2316c673cdc75d1c9b18582d825ae87c64bfda69e42a`이다.

## 재현 명령

준비물은 Git, Python 3.11, Node 24와 npm이다. 호스트의 기존 가상환경을 활성화하지 않은 상태로 실행한다. 아래에서 `QA`는 각 실행마다 새로 생성하는 임시 경로다.

```bash
SHA=dbb731a42da173d75561933e4381b2dcb2d0b681
QA=$(mktemp -d)
git archive --format=zip -o "$QA/source.zip" "$SHA"
git clone --bare --no-local --no-tags --single-branch . "$QA/history.git"
unzip -q "$QA/source.zip" -d "$QA/source"
cd "$QA/source"
export PIP_CACHE_DIR="$QA/pip-cache" UV_CACHE_DIR="$QA/uv-cache"
export npm_config_cache="$QA/npm-cache" PLAYWRIGHT_BROWSERS_PATH="$QA/browsers"
python3.11 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.13.12
.bootstrap/bin/uv sync --locked --extra dev --python python3.11
npm ci --prefix frontend
.venv/bin/pytest -q --cov=rulebreak --cov-branch --cov-report=json:"$QA/coverage.json"
.venv/bin/python scripts/check_core_coverage.py "$QA/coverage.json"
npm run lint --prefix frontend
npm run typecheck --prefix frontend
npm test --prefix frontend -- --run
npm run build --prefix frontend
.bootstrap/bin/uv build --out-dir "$QA/dist"
.venv/bin/python scripts/oss_inventory.py --check
.venv/bin/python scripts/check_license_artifacts.py --frontend frontend/dist --python-dist "$QA/dist"
GIT_DIR="$QA/history.git" .venv/bin/python scripts/audit_tree.py --ref "$SHA" --zip "$QA/source.zip" --release
cd frontend
npx playwright install chromium
npm run e2e -- --reporter=line
```

README 기본 화면은 저장소 루트에서 두 터미널로 `.venv/bin/uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000`과 `npm run dev --prefix frontend`를 실행해 확인한다. 자동 브라우저 시험은 별도의 8011·4173 서버를 직접 기동한다. 이 기록의 범위는 고정 커밋의 단일 macOS 환경이다.
