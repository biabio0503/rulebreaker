# RuleBreak 외부 소프트웨어 목록

이 목록은 2026-12-04 KST에 시작한 의존성·출처 감사와 이후 갱신한 잠금 인벤토리를 기록한다. 아래 집계는 2026-12-06 KST의 저장소에 포함된 `dependencies.csv` 기준이다. 각 패키지의 저작권과 라이선스는 원저작자에게 있다. RuleBreak가 직접 작성한 부분에는 [MIT License](LICENSE)가 적용된다. 각 릴리스의 원문 및 저작권 표시는 [LICENSES](LICENSES/)와 [출처 지침](REFERENCES.md)에서 추적한다.

[전체 의존성 목록](docs/third-party/dependencies.csv)에는 정확한 버전, 라이선스, 공식 배포 페이지, 원본 아카이브 URL, 잠금 파일의 항목, 판정 근거와 RuleBreak의 수정 여부가 들어 있다. Node 패키지는 운영체제별 선택 패키지를 포함한다. 같은 버전이 두 잠금 파일에 들어가면 사용 범위마다 한 행을 남겼다.

| 범위 | 항목 수 | 프로젝트에서의 사용 |
| --- | ---: | --- |
| Python 실행 | 15 | FastAPI, Pydantic, PyYAML, Uvicorn과 전이 의존성. 모델 구조 검증, YAML 읽기, API와 서버 실행에 사용 |
| Python 빌드 | 1 | setuptools 83.0.0. 별도 빌드 환경에서 wheel과 sdist 생성 |
| Python 개발·검증 | 43 | pytest, Hypothesis, coverage, Ruff, mypy, pip-audit와 전이 의존성 |
| 프런트엔드 실행 | 10 | React, React DOM, AJV, yaml, react-simple-code-editor와 전이 의존성. UI 렌더링·YAML 편집·API 응답 스키마 검증에 사용 |
| 프런트엔드 개발·테스트 | 170 | Vite, TypeScript, ESLint, Prettier, Vitest, Playwright와 빌드 대상별 패키지 |
| OpenAPI 도구 | 33 | 별도 잠금 파일의 openapi-typescript와 전이 의존성. 로컬 API 명세에서 타입 파일 생성 |
| **합계** | **272** | 잠금 위치·사용 범위별 항목 수이며, 고유 패키지 수 또는 실제 브라우저 번들의 패키지 수와는 다르다. |

명세에 직접 선언한 실행 의존성은 Python 4개(FastAPI, Pydantic, PyYAML, Uvicorn)와 프런트엔드 5개(React, React DOM, AJV, yaml, react-simple-code-editor)다. 위 표의 Python 실행 15개와 프런트엔드 실행 10개는 간접 의존성을 포함한다. Python에 내장된 SQLite와 언어·설치 도구는 아래 도구 목록에서 별도로 다룬다. [Python 명세](pyproject.toml) · [프런트엔드 명세](frontend/package.json)

프런트엔드 실행 의존성 10개는 잠금 인벤토리의 분류 기준이다. 실제 정적 빌드에 포함된 외부 패키지는 9개이며, Vite·Rolldown 생성 코드의 고지는 별도로 관리한다. `require-from-string`은 실행 의존성 원장에 포함되지만, 실제 브라우저 빌드 고지의 9개 패키지에는 포함되지 않는다. [브라우저 빌드의 구성](REFERENCES.md#브라우저-빌드의-구성)

RuleBreak가 작성한 부분은 규칙 표현식과 전이 의미, 기여도 비교, 행동열 분석, 연동 코드, 합성 예시 및 검증 시나리오다. 패키지 소스에 적용하는 외부 패치는 현재 트리에 없다. Python의 공식 wheel·sdist와 npm의 SRI 고정 tarball에서 원본 고지, 잠금 항목 및 파일별 해시를 대조했다. 각 배포본 안의 LICENSE, NOTICE, COPYING에는 하위 구성요소의 추가 고지가 들어갈 수 있다. 예를 들어 pip wheel은 여러 공급업체 고지를 포함한다. packageurl-python 0.17.6의 wheel은 MIT를 선언한다. wheel에서 빠진 원문을 같은 버전의 공식 소스 배포본에 있는 mit.LICENSE에서 확인해 보존했다. [공식 배포 메타데이터](https://pypi.org/pypi/packageurl-python/0.17.6/json)

## 검토 자료 및 정책

| 범위 | 실제 근거 |
| --- | --- |
| Python | [버전별 원본 자료](docs/third-party/python.json). uv.lock의 운영·개발 패키지와 pyproject.toml의 빌드 백엔드를 포함한다. 공식 배포 아카이브와 고지 파일의 해시를 기록한다. |
| npm | [버전별 원본 자료](docs/third-party/npm.json). 두 lockfile의 설치 위치마다 버전·SRI·직접성·사용 위치를 확인한다. 다른 플랫폼의 선택 바이너리도 조사한다. |
| 실행·빌드·CI·연구 도구 | [도구 및 원본 고지](docs/third-party/tools.json). 저장소에 들어간 것은 검토용 고지와 직접 작성한 연동 코드다. 프로그램과 모델 가중치의 재배포 여부를 개별로 표시한다. |
| 출처와 재배포 | [출처 분류](REFERENCES.md)와 [파일별 원문](LICENSES/). 아카이브 자체에 여러 구성 요소의 고지가 있으면 함께 보존한다. |

허용적 라이선스도 저작권 및 고지 보존 조건이 있다. 패키지의 대표 SPDX 식과 번들 안의 구성 요소에 붙은 개별 조건을 함께 확인한다. 원문에 실명이 없는 경우와 공식 Git 저장소가 확인되지 않은 경우는 각 증거 기록에 표시한다. 기록에 공식 배포 아카이브만 있는 경우 그 URL이 확인된 출처다. [정책 및 기존 버전별 검토](docs/third-party/policy.json)

기존 certifi, Hypothesis, pathspec 및 Lightning CSS는 MPL-2.0 검토 대상이다. 현재 소스 ZIP, Python 패키지와 브라우저 산출물에는 이 패키지들의 프로그램 또는 CA 데이터가 들어가지 않는다. Python 설치 도구와 npm이 별도로 설치한다. 이 조건에서 RuleBreak 원본에 MIT를 적용할 수 있다. 대상 파일을 수정해 배포하거나 컴파일러·라이브러리·가중치를 묶은 설치 파일을 만들 때는 원본 제공 및 수령인 고지 등 해당 의무를 다시 검토한다. [MPL 공식 FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)

## 재생성 및 배포 검사

```sh
.venv/bin/python scripts/oss_inventory.py
.venv/bin/python scripts/oss_inventory.py --check
npm run build --prefix frontend
uv build --out-dir /tmp/rulebreak-python-dist
.venv/bin/python scripts/check_license_artifacts.py --frontend frontend/dist --python-dist /tmp/rulebreak-python-dist
git archive --format=zip -o /tmp/rulebreak-source.zip HEAD
.venv/bin/python scripts/audit_tree.py --ref HEAD --zip /tmp/rulebreak-source.zip --release
```

Python 배포 확인에는 비어 있는 출력 폴더를 사용한다. 위의 두 inventory 명령은 확인된 원본 자료를 읽는다. 새 의존성을 넣을 때는 공식 자료를 먼저 검토하고 출처와 원문·무결성 해시를 추가해야 갱신이 성공한다. CI는 생성된 `dependencies.csv`와 잠금 파일·출처 기록의 일치 여부 및 실제 빌드 산출물의 고지를 검사한다.

캐시가 없는 환경에서 원본까지 다시 대조하는 명령은 다음과 같다. 두 도구는 공식 아카이브 및 확인된 상류 고지를 다운로드하며, 버전·해시·원문이 달라지면 실패한다. Python은 패키지별 sdist와 선정한 기준 wheel의 원문을 검사하고, uv.lock에 있는 모든 플랫폼 wheel의 URL·해시 집합도 기록과 대조한다. npm은 설치되지 않는 플랫폼 패키지까지 모든 고유 아카이브를 확인한다. 캐시가 채워지면 첫 명령에 `--offline`을 추가하고 두 번째 명령에서 `--fetch`를 생략할 수 있다.

```sh
.venv/bin/python scripts/license_python_sources.py --check
.venv/bin/python scripts/license_npm_sources.py --fetch
```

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

CI는 GitHub Actions checkout v7.0.1, setup-python v7.1.0, setup-node v7.2.0을 각각 전체 커밋 SHA로 고정한다. 세 액션은 Node.js 24 런타임을 사용하며 GitHub와 기여자의 MIT 라이선스를 명시한다. 공식 태그와 고정 커밋의 원문을 대조했으며 기존 원문과 SHA-256이 일치한다. 워크플로 파일은 이 저장소에서 작성했다. [checkout](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/LICENSE) · [setup-python](https://github.com/actions/setup-python/blob/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0/LICENSE) · [setup-node](https://github.com/actions/setup-node/blob/8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce/LICENSE)

과거 재현용 로컬 모델 어댑터는 별도로 운영하는 Ollama의 로컬 API를 사용했다. 저장소에 Ollama 실행 파일·모델 가중치를 포함하지 않는다. 로컬 모델을 추가할 때에는 그 모델의 배포자가 정한 사용 조건을 확인한다. [Ollama 라이선스](https://github.com/ollama/ollama/blob/main/LICENSE) · [생성 API](https://docs.ollama.com/api/generate)

## 에셋과 배포 범위

현재 소스에는 합성 규칙 데이터와 직접 정의한 UI 구성요소, 인라인 SVG 경로가 있다. 외부 폰트 파일, 사진, 학습 모델 바이너리 또는 브라우저 바이너리를 소스로 추적하지 않는다. 실행 화면은 RuleBreak를 직접 실행해 캡처한다. 브라우저·폰트·설치 패키지를 포함하는 별도 바이너리 배포물은 그 실제 구성과 추가 고지를 확인해야 한다. 제출 커밋과 ZIP 감사 상태는 PROGRESS.md와 EVALUATION.md에서 추적한다.

## 산출물별 동봉 범위

| 산출물 | 저작물 및 고지 |
| --- | --- |
| Git 소스 ZIP | 프로젝트 MIT, 출처 문서, 잠금 파일, 원본 라이선스·고지와 해시. OpenAPI로 생성한 타입·오류 스키마와 그 출처도 포함한다. 의존성 프로그램·플랫폼 바이너리·사용자 DB·모델 가중치는 동봉하지 않는다. |
| Python wheel·sdist | 패키지 메타데이터의 MIT와 LICENSE, THIRD_PARTY_NOTICES.md, REFERENCES.md를 확인한다. Python 라이브러리는 환경 구성 시 설치한다. wheel 내부 모듈이 프로젝트 원본과 일치하는지도 검사한다. |
| 브라우저 정적 빌드 | RuleBreak MIT, Vite의 THIRD_PARTY_LICENSES.md, 실제 포함된 9개 모듈의 원본 고지, Vite·Rolldown 생성 코드의 고지, Ajv를 통해 포함된 JSON Schema 2020-12의 상류 원문을 동봉한다. 파일별 출처와 변경점은 REFERENCES.md에 있다. |

예를 들어 React DOM의 원본 파일에 남아 있는 MurmurHash 저작권 고지와 TypeScript 도구의 WHATWG/Unicode 등 별도 조건은 각 배포판의 주 라이선스와 함께 확인했다. setuptools에 포함된 LGPL 구성 요소, pip의 CA 번들, charset-normalizer의 상류 테스트 데이터처럼 별도 조건이 있는 파일은 해당 검토 기록을 참조한다. 배포 범위를 넓히거나 새로운 모델을 동봉할 때에는 이 범위의 검토를 그대로 적용할 수 없다.

Python 설치본이나 정적 배포물만 가지고 있다면, 2026-12-06에 확인한 의존성 목록과 라이선스 원문을 아래 고정 스냅샷에서 확인할 수 있다. 이 스냅샷에는 현재 잠금 패키지와 CI 액션의 버전별 고지가 포함되어 있다. [공개 출처 목록](https://github.com/biabio0503/rulebreaker/tree/9564b95010c1c0fa1944a0612e5ce7d69234fb86/docs/third-party) · [공개 원문 고지](https://github.com/biabio0503/rulebreaker/tree/9564b95010c1c0fa1944a0612e5ce7d69234fb86/LICENSES)

Rule Studio는 yaml 2.9.0으로 문법 강조와 원문 트리 편집을 수행한다. Eemeli Aro의 ISC 고지를 브라우저 배포물에 포함한다. [공식 소스](https://github.com/eemeli/yaml)

브라우저에서 동작하는 react-simple-code-editor 0.14.1의 원본 MIT 고지에는 2018–2019년이 기재되어 있으며 명의자 표기는 비어 있다. 배포본과 같은 원문을 소스와 브라우저 번들에 포함한다. [라이선스 원문](LICENSES/npm/0a465979cb731c76-LICENSE.md) · [공식 소스](https://github.com/react-simple-code-editor/react-simple-code-editor)
