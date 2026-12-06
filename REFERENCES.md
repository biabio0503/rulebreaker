# RuleBreak 출처와 재사용 내역

RuleBreak의 가상 규칙 언어, 상태 전이, 같은 기여의 보상 비교, 증인 재생, 예시와 사용자 인터페이스는 이 프로젝트에서 구현했다. 프로젝트에 적용되는 MIT 허락과 저작권 표시는 [LICENSE](LICENSE)에 있다. 외부 소프트웨어에는 각각의 원 권리자와 사용 조건이 있다. [전체 의존성 고지](THIRD_PARTY_NOTICES.md) · [실행·개발 도구 및 자산 목록](docs/third-party/tools.json) · [도구 원문 고지](LICENSES/tools/)

## 소스, 데이터, 자산

| 대상 | 출처와 프로젝트에서의 사용 |
| --- | --- |
| 브라우저 탭 아이콘 | 기존 RuleBreak의 R/ 표식을 SVG 경로로 직접 그렸다. 외부 글꼴 파일을 사용하지 않는다. [원본](frontend/src/brand.svg) · [검증 지문](docs/third-party/policy.json) |
| 규칙 언어와 분석 | `backend/rulebreak/{dsl,engine,search,blame,graph,patch,verify,report}`에서 표현식 허용 목록, 유한 타입, 이전 상태 기준의 원자적 전이, 기여별 탐색, 삭제 기반 재현 축소, 보상 귀속을 구현했다. patch 계열은 이전 제품의 수정 후보와 회귀를 재현할 때 쓴다. |
| 저장과 연동 | `backend/rulebreak/{api,storage,worker,drafts}`의 라우트·SQLite 쿼리·예산 제어·한국어와 영어 문형 및 과거 실험용 로컬 모델 어댑터를 작성했다. YAML 읽기와 구조 검증, HTTP, 직렬화, 웹 서버는 각각의 외부 라이브러리가 제공한다. |
| 화면과 그림 | `frontend/src`의 React 화면과 CSS, `components/UI.tsx`의 인라인 아이콘 경로, `components/explanation/Neighborhood.tsx`의 SVG 그래프, 이전 판본의 `ReviewPlot.tsx` 분포 시각화를 프로젝트에서 작성했다. CSS의 글꼴 목록은 설치된 시스템 글꼴을 참조한다. MIT 배지는 저장소의 텍스트와 도형을 사용한다. [직접 작성한 배지](docs/third-party/mit-badge.svg) |
| API 타입·스키마 | `frontend/scripts/contracts/generate.mjs`가 FastAPI의 실제 OpenAPI에서 `contracts.d.ts`와 `schemas.json`을 생성한다. openapi-typescript 7.13.0과 TypeScript 5.9.3이 선언을 출력한다. 도메인 모델은 프로젝트 정의이고, 표준 오류와 응답 구조의 일부는 FastAPI/Pydantic에서 유래한다. 이 선언과 직렬화 결과는 저장소에 포함한다. [생성 코드](frontend/scripts/contracts/generate.mjs) · [openapi-typescript](https://github.com/openapi-ts/openapi-typescript) · [FastAPI](https://github.com/fastapi/fastapi) |
| 합성 예제·테스트 | `examples/`의 동아리·퀘스트·봉사 규칙과 보호 시나리오, Python 및 Playwright 테스트, 독립 전수 열거기, Z3 비교식은 프로젝트용으로 작성했다. 운영기관의 실제 데이터, 계정이나 별도 학습 데이터는 사용하지 않는다. [예제 계약](examples/README.md) · [독립 계산](docs/evidence/round-1/comparison/README.md) |
| 설계·문서·증거 | 최초 관리 문서의 출처는 제품 기획 논의와 사용자 제공 요구사항이다. 설계 요약, 구현·검증 문서, 실행 기록을 저장했다. `docs/evidence/`에 있는 PNG 44개(2026-12-06 KST 저장소 기준)는 실제 로컬 브라우저 실행 화면이다. [기존 자산 분류](docs/third-party/tools.json) 32개와 [추가 자산 기록](docs/third-party/policy.json) 12개에 각각 등록되어 있다. JSON, Markdown 보고서와 로그는 프로젝트 테스트 또는 도구의 실행 결과를 포함한다. 외부 논문의 본문·표·이미지를 복제하지 않았다. |
| 패키지·CI | 두 npm 잠금 파일과 uv.lock은 패키지 관리자의 생성물이다. 프로젝트의 워크플로가 GitHub에서 실행 시 액션을 받는다. 각 액션의 태그·커밋·원문 고지와 wheel·tarball별 저작권은 별도 목록에서 확인할 수 있다. [워크플로](.github/workflows/ci.yml) · [도구 목록](docs/third-party/tools.json) · [패키지 목록](docs/third-party/dependencies.csv) |
| 저작권 자료 | `LICENSES/`에 보존한 외부 라이선스와 저작권 문구에는 각 문서의 원저작자와 원문 조건이 적용된다. 생성된 목록은 패키지 배포자 메타데이터, 원본 고지 및 잠금 파일을 바탕으로 한다. |

### 브라우저 빌드의 구성

CSS 및 HTML을 빌드하고 애플리케이션 JavaScript를 묶을 때 외부 코드와 데이터가 포함된다. 다음 내역은 소스 ZIP과 구분하여 빌드 결과를 독립적으로 배포할 때도 확인해야 한다.

- Vite가 실제로 생성한 고지의 패키지 항목은 **ajv 8.20.0, fast-deep-equal 3.1.3, fast-uri 3.1.9, json-schema-traverse 1.0.0, react 19.3.1, react-dom 19.3.1, react-simple-code-editor 0.14.1, scheduler 0.28.0, yaml 2.9.0**이다. fast-uri의 BSD-3-Clause에는 Gary Court와 Fastify 팀이 함께 명시돼 있다. yaml의 고지는 ISC이며 그 밖의 일곱 패키지에는 MIT 고지가 적용된다. 도구가 삽입하는 Vite의 `modulePreload` 폴리필과 Rolldown 런타임 헬퍼에도 배포자 고지가 적용된다. 독립 웹 배포에서는 생성된 `dist/THIRD_PARTY_LICENSES.md`를 함께 제공한다. [Vite 빌드 고지 설정](frontend/vite.config.ts) · [Vite 라이선스](https://github.com/vitejs/vite/blob/v8.3.3/LICENSE.md) · [Rolldown](https://github.com/rolldown/rolldown)
- AJV 2020은 JSON Schema 2020-12 참조 메타스키마를 JavaScript에 포함한다. 고정된 공식 태그와 설치된 AJV 파일을 JSON으로 읽어 비교했다. 루트 `schema.json`은 같고 applicator, content, core, format-annotation, meta-data, unevaluated, validation 일곱 하위 파일은 `$vocabulary`에서만 달랐다. 이는 AJV 배포본에 이미 존재하는 차이다. 원 태그의 README에는 AFL 또는 BSD 선택이 표시돼 있다. 배포자 고지의 BSD-3-Clause 선택지에 따라 저작권·조건·면책 문구를 함께 보존한다. [2020-12 원본과 허락](https://github.com/json-schema-org/json-schema-spec/tree/601a66c8b0f25246bf0e1fb488c5b5f030a79b72#license) · [배포자 원문](https://github.com/json-schema-org/json-schema-spec/blob/6c537d36f4781f48c27015e7f2bddaf7bcac0308/LICENSE) · [로컬 사본](LICENSES/tools/json-schema-upstream.txt)
- `node_modules`, Python 가상환경, 도구 캐시, 브라우저 바이너리, 모델 가중치, OS 글꼴, 빌드한 `dist`는 소스 트리에서 제외한다. Python wheel에는 프로젝트 코드와 그 배포에 적용되는 고지를 담고 FastAPI·PyYAML 등은 설치 시 의존성으로 받는다. [제외 설정](.gitignore) · [패키지 설정](pyproject.toml)

## 알고리즘과 비교 도구

| 출처 | RuleBreak와의 관계 |
| --- | --- |
| [Sedgewick와 Wayne, 그래프 탐색](https://algs4.cs.princeton.edu/41graph/) | 유한 그래프의 너비 우선 탐색은 표준 알고리즘이다. RuleBreak는 상태·기여 원장 및 정상 경로 여부를 보존하는 키와 자원 한도를 갖는 Python 탐색을 작성했다. 해당 교재의 코드를 가져오지 않았다. |
| [Sharir, A strong-connectivity algorithm and its applications in data flow analysis](https://doi.org/10.1016/0898-1221(81)90008-0) | 규칙 그래프에 사용하는 반복형 Kosaraju 계열의 두 번 순회는 강한 연결 요소를 구하는 기존 기법이다. 읽기·쓰기·트리거 간선 구성과 소스 연결은 RuleBreak 구현이다. |
| [Zeller 연구팀, Delta Debugging](https://www.st.cs.uni-saarland.de/dd/) | 입력 축소와 1-minimal 개념의 배경이다. RuleBreak는 고정된 비교군에서 양쪽 행동열의 단일 삭제를 다시 실행해 보상 격차 보존을 검사한다. 도구나 예제 코드를 포함하지 않았다. |
| [Microsoft Z3 최적화](https://microsoft.github.io/z3guide/docs/optimization/combiningobjectives/) | 목표 최적화와 Pareto의 비교 기준이다. 독립 Z3 실험만 외부 솔버를 사용했다. 동아리 예제에서 36회 최적화 결과를 전수 열거와 대조했다. RuleBreak의 후보 비교·보호 행동 재탐색은 자체 코드다. [식·버전·결과](docs/evidence/round-1/comparison/README.md) |
| [Alloy 언어 명세](https://alloytools.org/spec.html#commands), [TLA+ 도구](https://lamport.azurewebsites.net/tla/tools.html), [OPA 정책 테스트](https://www.openpolicyagent.org/docs/policy-testing) | 유한 반례 탐색, 명시 상태 모델 검사, 정책 테스트를 비교했다. 세 도구의 실행 파일이나 소스를 포함하지 않았으며 해당 비교는 문서 기준이다. |
| [Chatzieleftheriou 외, Abstract Model Repair](https://cs.uwaterloo.ca/~bbonakda/Publications/NFM12/NFM12.pdf), [Rupp와 Eckert, GEEvo](https://github.com/FlorianRupp/GEEvo-game-economies) | 모델 수리 및 게임 경제 균형 설계에 대한 선행 연구다. RuleBreak는 고정 기여 조건에서 관찰한 보상 차이와 보호 행동의 회귀를 평가한다. 두 연구의 구현·그림·모델을 포함하지 않았다. |

## 설치 도구, 선택적 서비스, 검토 근거

실제 버전, 승인된 액션의 전체 SHA, 저작권, 라이선스 식, 원문 해시와 의무를 기계 판독 가능한 [도구 목록](docs/third-party/tools.json)에 기록했다. `LicenseRef`는 배포본 안에 여러 소프트웨어의 조건이 공존하거나 SPDX 표준 식 하나로 정확히 나타낼 수 없는 조건을 가리킨다.

- Python 백엔드는 CPython 3.11.18, SQLite 3.54.1을 사용해 검증했다. CPython의 역사적 고지, SQLite 저작자의 public domain 헌정, Python 빌드 프로젝트 자체의 MPL-2.0을 각각 추적한다. 별도 초기 설치 환경은 Python 3.12.12와 pip 25.3, 독립 Z3 실행 환경은 Python 3.14.7이었다. [Python 라이선스 설명](https://docs.python.org/3.11/license.html) · [SQLite 저작권](https://www.sqlite.org/copyright.html) · [검증에 사용한 Python 빌드](https://github.com/astral-sh/python-build-standalone/releases/tag/20261201)
- 브라우저 테스트는 Playwright revision 1248의 Chrome Headless Shell 156.0.8078.4를 사용했다. 캐시에 함께 설치된 **전체 Chrome for Testing**에는 Google의 조건과 Widevine 별도 고지가 있다. FFmpeg는 `n7.0.1-playwright-build-1013`으로 식별됐고, 이 빌드는 libvpx와 zlib를 사용한다. Git·FFmpeg·브라우저 실행 파일은 소스 ZIP에서 제외한다. 전체 브라우저의 ABOUT과 Widevine 약관은 원문 재배포 허락을 확인하지 못해 공식 배포본 내부 경로와 파일 SHA-256만 목록에 보존했다. [헤드리스 셸 고지](LICENSES/tools/chrome-headless-shell-156.0.8078.4.txt) · [전체 브라우저의 원본 ABOUT·Widevine 약관을 담은 배포본](https://storage.googleapis.com/chrome-for-testing-public/156.0.8078.4/mac-arm64/chrome-mac-arm64.zip) · [Google Chrome 약관](https://www.google.com/chrome/terms/) · [FFmpeg 라이선스](https://ffmpeg.org/legal.html)
- 과거 자연어 초안 실험에서는 별도로 설치한 Ollama에 HTTP로 연결했다. 현행 제품의 실행 경로는 A/B 분석기다. 본 검증·배포에서 선택한 서버 바이너리 버전과 모델 이름·버전·다이제스트는 없다. Ollama 소스의 MIT와 모델 저작자의 개별 조건은 독립적으로 적용된다. 별도 모델을 선정할 경우 해당 모델 카드와 사용·재배포 조건을 확인할 수 있다. [Ollama 소스 고지](https://github.com/ollama/ollama/blob/e0e730131950d51c7a75b4381237212d9d1652e1/LICENSE) · [모델 라이선스 필드](https://docs.ollama.com/modelfile#license) · [프로젝트의 연동 범위](docs/drafting.md)
- 2026-12-04 검토 기준 커밋 `6dcb727eac922dea55f557c16e3d1d83c584f7b3`의 추적 파일 265개를 성격별로 분류했다. 생성 선언을 제외하고 100바이트 이상인 코드·CSS 112개를 검토 환경에 설치된 해당 확장자의 의존성 파일 7,119개와 바이트 단위로 비교했다. 길이가 같은 후보 66개를 Git blob 해시로 검사해 일치 파일 0개를 확인했다. Git 이력, 외부 import, 고지 표기, 패키지 잠금, 자산 확장자와 실제 빌드 결과도 대조했다. 이 검토가 입증하는 범위는 해당 스냅샷과 조사한 배포본이며, 외부 전체 소스와의 부분 일치 여부까지 판정한 것은 아니다. [분류 및 도구 근거](docs/third-party/tools.json)

## 실제 보드게임 규칙과 검증 화면

공식 규칙의 판본·출처를 [게임별 자료](benchmarks/SOURCES.md)에 정리했다. 상태 전이, 정상·변이 YAML, 독립 실행기와 서술은 이 프로젝트에서 새로 작성했다. 링크한 제작사·협회의 규칙서 및 도안은 재배포하지 않는다. `benchmarks/reports/hunter-1280.png`와 `hunter-1440.png`는 로컬 RuleBreak UI에서 자체 작성한 오델로 규칙을 실행한 Chromium 캡처다. 두 파일의 SHA-256과 출처는 [에셋 기록](docs/third-party/policy.json)에 있다.

## 범용 보드게임 검증 확장

22차의 경로 비병합 전수 검사, 원문 명사 대응 검증, 다중 교착 경고 실험은 프로젝트에서 직접 구현했다. 실험에 사용한 합성 규칙과 검증 코드의 출처는 각 폴더에 기록했다. 솔매·유리종 버림 예시 화면 두 장은 로컬 RuleBreak와 Chromium에서 직접 생성했다. 해당 이미지와 표본에는 외부 게임의 카드 도안이나 모델 가중치가 없다. [비병합 감사](benchmarks/historical_paths_audit.py) · [다중 경고 실험](benchmarks/experiments/board-progress-alternatives/README.md) · [화면·해시](docs/third-party/policy.json)

상태쌍 전수 비교, 상태와 시간 의무의 곱 탐색, 종료 가능성의 역방향 도달 검사, 등식·선행조건에서의 수정 후보 구성 및 정상 전이 비교는 RuleBreak에서 직접 구현했다. 유한 모델의 불변조건과 진행 조건을 구별하고 탐색 한계가 무엇을 뜻하는지 검토하는 데 Leslie Lamport의 모델 검사 설명을 참고했다. 외부 구현을 복사하거나 새 실행 의존성을 추가한 부분은 없다. [Specifying Systems](https://lamport.azurewebsites.net/tla/book.html)

`docs/evidence/round-18/board-repair-*.png` 및 `benchmarks/reports/independent-repair-*.png`는 직접 작성한 규칙으로 로컬 RuleBreak를 실행한 Chromium 캡처다. 세 분할의 익명 산출물 및 보조 검증 오라클도 자체 생성했다. 공식 게임의 모델링 근거는 기존 출처 표를 사용한다. [이미지별 경로와 해시](docs/third-party/policy.json) · [게임 판본](benchmarks/SOURCES.md) · [독립 검토](benchmarks/reports/independent-repair-review.md)

Rule Studio는 yaml 2.9.0의 Lexer·CST로 구문을 강조하고 Document API로 폼 편집을 원문에 반영한다. react-simple-code-editor 0.14.1은 키 입력·들여쓰기·텍스트 실행 취소를 처리한다. 두 패키지를 수정 없이 로컬 브라우저 번들에 포함한다. YAML 로딩에는 PyYAML, 모델 구조 검증에는 Pydantic을 사용한다. 식의 타입·참조 검사, 실행 의미와 폼·원문 동기화는 RuleBreak에서 구현했다. [yaml API](https://eemeli.org/yaml/) · [yaml 배포 원본](https://registry.npmjs.org/yaml/-/yaml-2.9.0.tgz) · [편집기 소스](https://github.com/react-simple-code-editor/react-simple-code-editor) · [편집기 배포 원본](https://registry.npmjs.org/react-simple-code-editor/-/react-simple-code-editor-0.14.1.tgz)

커넥트 포 교육 예제는 Hasbro Classic Connect 4의 교대 착수와 네 방향 연결 승리 조건을 반영한다. 38수 준비 경로, 남은 국면의 실행 모델, 결함과 보호 시나리오, 독립 격자 검사는 프로젝트에서 작성했다. 제조사의 자료는 참고 링크로 제공한다. [원판 Game 1 규칙](https://www.hasbro.com/common/documents/dad2614d1c4311ddbd0b0800200c9a66/DE3C8F8050569047F5AA9FBB9F16909B.pdf)

## Phase 1 원인 규칙 추론

관측된 수순과 값에 따라 선행 쓰기·조건으로 거슬러 가는 설계에는 Agrawal과 Horgan의 동적 슬라이싱을 참고했다. 개입에 따른 결과 변화와 원인 집합의 최소성을 구분할 때에는 Halpern과 Pearl의 인과 모델을 참고했다. RuleBreak는 유한한 DSL 소스 변경과 보호 수순에 한정해 자체 검사한다. 논문은 개념 출처이고, 구현·테스트는 이 프로젝트에서 작성한 MIT 코드다. 논문 원문·그림·외부 구현을 배포하지 않으며 추가 런타임 의존성은 없다. [Agrawal & Horgan, PLDI 1990](https://doi.org/10.1145/93542.93576) · [Halpern & Pearl, BJPS 2005](https://doi.org/10.1093/bjps/axi147)

## 행사 모델의 출처

25개 계열 중 2개는 MLH 학생 체크인·팀 구성 및 parkrun 완주 토큰·바코드 절차 일부를 참고했다. 7개 모델에 반영한 부분과 생략한 운영 조건, 68개 합성 모델, 직접 주입한 결함을 출처별로 구분했다. [규정 판본·원문 링크·사용 범위](docs/optimization/2026-12-05/phase9-event-benchmark/EVENT_DATASET.md)

## Phase 12 규칙 디버깅 워크스페이스

패널·탐색기·반례 타임라인·상태표와 판본 비교 UI는 이 저장소의 Phase 11 설계를 바탕으로 작성했다. 시작 화면은 자체 공개 평가의 환불·VIP 모델과 별도 계약을 읽는다. 브라우저가 분석과 검산을 실행할 때는 기존 제품 API를 호출한다. 자체 브랜드, 기존 React·YAML 편집기와 그래프 표현을 재사용했다. [입력 출처와 배포 고지](docs/design/phase12/DEPENDENCY_AUDIT.md)

## 문서 작성 참고자료

2026-12-05에 SIOT의 README 전체를 검토했다. 독자가 시연에서 본 결과를 기술 절에서 입력·중간 처리·출력 순으로 다시 따라가고, 각 단계에서 실제 모듈을 찾을 수 있는 구성을 참고했다. RuleBreak에서는 환불 반례를 중심으로 실행 규칙·독립 계약·증거 패킷·검사기·수정 판본을 연결했다. 화면은 RuleBreak의 Phase 13 실행을 사용했고, 다이어그램은 RuleBreak 소스에 맞춰 작성했다. SIOT의 코드·문장·이미지를 가져온 내역은 없다. [SIOT README 원문](https://github.com/jinbaaaaaang/siot/blob/main/README.md)

## Phase 16 GUI 작성 실습 이미지

`docs/guides/screens/`의 project, state, action, effect, contract, toolbar PNG 6개는 제품 `b069e6b`에서 자체 합성 환불 규칙과 독립 계약을 빈 프로젝트에 입력한 macOS Chromium 실습 화면이다. 외부 사진이나 도안을 사용하지 않았고, 자체 제작 화면에는 프로젝트 MIT 조건이 적용된다. 실제 화면과 실습 기록을 대조하고 각 PNG 원본 바이트의 SHA-256을 등록했다. [작성 가이드](docs/guides/gui-editor-guide.md) · [실습 검증](EVALUATION.md#phase-16--작성-실습-재현) · [자산별 해시](docs/third-party/policy.json)
