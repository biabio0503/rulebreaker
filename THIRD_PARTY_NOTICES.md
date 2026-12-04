# RuleBreak 외부 소프트웨어 목록

이 목록은 2026-12-04 KST 개발 사본의 의존성과 사용 범위를 기록한다. 각 패키지의 저작권과 라이선스는 원저작자에게 있다. 프로젝트 자체의 라이선스는 소유자가 결정할 예정이다.

[전체 의존성 목록](docs/third-party/dependencies.csv)에는 정확한 버전, 라이선스, 공식 배포 페이지, 원본 아카이브 URL, 잠금 파일의 항목, 판정 근거와 RuleBreak의 수정 여부가 들어 있다. Node 패키지는 운영체제별 선택 패키지를 포함한다. 같은 버전이 두 잠금 파일에 들어가면 사용 범위마다 한 행을 남겼다.

| 범위 | 항목 수 | 프로젝트에서의 사용 |
| --- | ---: | --- |
| Python 실행 | 18 | FastAPI, Pydantic, PyYAML, Uvicorn, 선택적 로컬 모델 통신에 사용하는 HTTPX과 전이 의존성. 모델 구조 검증, YAML 읽기, API와 서버 실행에 사용 |
| Python 개발·검증 | 40 | pytest, Hypothesis, coverage, Ruff, mypy, pip-audit와 전이 의존성 |
| 프런트엔드 실행 | 8 | React, React DOM과 AJV 등. UI 렌더링과 API 응답 스키마 검증에 사용 |
| 프런트엔드 개발·테스트 | 170 | Vite, TypeScript, ESLint, Prettier, Vitest, Playwright와 빌드 대상별 패키지 |
| OpenAPI 도구 | 33 | 별도 잠금 파일의 openapi-typescript와 전이 의존성. 로컬 API 명세에서 타입 파일 생성 |

RuleBreak가 작성한 부분은 규칙 표현식과 전이 의미, 기여도 비교, 행동열 분석, 연동 코드, 합성 예시 및 검증 시나리오다. 패키지 소스에 적용하는 외부 패치는 현재 트리에 없다. Python 배포본의 METADATA·라이선스 파일과 npm 잠금 항목을 대조했다. 각 배포본 안의 LICENSE, NOTICE, COPYING에는 하위 구성요소의 추가 고지가 들어갈 수 있다. 예를 들어 pip wheel은 여러 공급업체 고지를 포함한다. packageurl-python 0.17.6은 wheel 메타데이터와 PyPI에서 MIT를 명시하고 wheel 파일 목록에 독립 LICENSE 파일은 없다. [공식 배포 메타데이터](https://pypi.org/pypi/packageurl-python/0.17.6/json)

## 재생성

루트에서 잠금 파일을 적용한 Python 개발 환경을 사용한다. 스크립트는 저장소의 두 npm 잠금 파일과 Python wheel 메타데이터를 읽는다. 아래 두 번째 명령은 추적 파일의 변경 없이 일치 여부를 확인한다.

```sh
.venv/bin/python scripts/oss_inventory.py
.venv/bin/python scripts/oss_inventory.py --check
```

Python 원본·wheel 해시는 uv.lock에, npm 패키지의 integrity 값은 각 package-lock.json에 있다. macOS에 설치되지 않는 Windows용 colorama 0.4.6은 고정된 원본 버전의 BSD-3-Clause 라이선스를 사용했다. [colorama 원본 고지](https://github.com/tartley/colorama/blob/0.4.6/LICENSE.txt)

## 설치·검증 도구

| 도구와 확인한 버전 | 사용 범위와 라이선스 출처 |
| --- | --- |
| CPython 3.11.18 | 백엔드 런타임. PSF 라이선스와 배포본의 역사적·하위 고지가 적용된다. 검증 환경은 uv가 다운로드한 python-build-standalone 빌드를 사용했다. [Python 라이선스](https://docs.python.org/3.11/license.html) · [빌드 배포처](https://github.com/astral-sh/python-build-standalone) |
| SQLite 3.54.1 | 검증한 Python sqlite3 모듈의 실제 런타임 버전. SQLite 핵심 코드는 public domain이다. [SQLite 저작권 안내](https://www.sqlite.org/copyright.html) |
| setuptools 83.0.0 | 격리된 Python 빌드 백엔드. MIT. [배포 정보](https://pypi.org/project/setuptools/83.0.0/) · [원본 라이선스](https://github.com/pypa/setuptools/blob/main/LICENSE) |
| uv 0.13.12 | 잠금·가상환경 도구. Apache-2.0 OR MIT. 설치본에서 두 라이선스를 확인했다. [Apache](https://github.com/astral-sh/uv/blob/main/LICENSE-APACHE) · [MIT](https://github.com/astral-sh/uv/blob/main/LICENSE-MIT) |
| Node.js 24.22.0 / npm 11.19.1 | 개발·빌드 런타임과 패키지 설치. Node는 MIT와 포함 구성요소별 고지, npm CLI는 Artistic-2.0 및 자체 전이 의존성별 고지가 있다. [Node LICENSE](https://github.com/nodejs/node/blob/v24.22.0/LICENSE) · [npm LICENSE](https://github.com/npm/cli/blob/v11.19.1/LICENSE) |
| Chromium headless shell 156.0.8078.4, Playwright revision 1248 | 브라우저 검증. Chromium과 개별 하위 라이선스를 포함한 브라우저 배포본의 LICENSE.headless_shell에서 확인할 수 있다. [Chromium 소스](https://chromium.googlesource.com/chromium/src/) · [Playwright 브라우저 관리](https://playwright.dev/docs/browsers) |
| FFmpeg, Playwright revision 1013 | 로컬 브라우저 도구 캐시에 있는 미디어 도구. macOS 배포본의 COPYING.LGPLv2.1을 확인했다. [FFmpeg 라이선스 안내](https://ffmpeg.org/legal.html) |
| Git 2.50.1 | 소스 이력과 검증 아카이브. GPL-2.0-only 및 개별 파일 고지. [Git 원본 고지](https://git-scm.com/about/free-and-open-source) |
| z3-solver 4.15.4.0, Z3 4.15.4 | 독립 출석 사례 비교에서 사용한 비교용 솔버. Microsoft MIT. 모델 수식과 비교 스크립트는 이 프로젝트에서 작성했다. [실험 근거](docs/evidence/round-1/comparison/README.md) · [해당 버전 라이선스](https://github.com/Z3Prover/z3/blob/z3-4.15.4/LICENSE.txt) |

CI는 GitHub가 배포한 checkout v4, setup-python v5, setup-node v4 액션을 호출한다. 각각 GitHub와 기여자의 MIT 라이선스를 명시한다. 워크플로 파일은 이 저장소에서 작성했다. [checkout](https://raw.githubusercontent.com/actions/checkout/v4/LICENSE) · [setup-python](https://raw.githubusercontent.com/actions/setup-python/v5/LICENSE) · [setup-node](https://raw.githubusercontent.com/actions/setup-node/v4/LICENSE)

선택적 로컬 모델 연결은 사용자가 별도로 운영하는 Ollama의 로컬 API를 사용한다. 저장소에 Ollama 실행 파일·모델 가중치를 포함하지 않는다. 로컬 모델을 추가할 때에는 그 모델의 배포자가 정한 사용 조건을 확인한다. [Ollama 라이선스](https://github.com/ollama/ollama/blob/main/LICENSE) · [생성 API](https://docs.ollama.com/api/generate)

## 에셋과 배포 범위

현재 소스에는 합성 규칙 데이터와 직접 정의한 UI 구성요소, 인라인 SVG 경로가 있다. 외부 폰트 파일, 사진, 학습 모델 바이너리 또는 브라우저 바이너리를 소스로 추적하지 않는다. 실행 화면은 RuleBreak를 직접 실행해 캡처한다. 브라우저·폰트·설치 패키지를 포함하는 별도 바이너리 배포물은 그 실제 구성과 추가 고지를 확인해야 한다. 최종 소스 ZIP 검증과 프로젝트 라이선스 결정은 PROGRESS.md에서 추적한다.
