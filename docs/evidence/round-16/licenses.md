# MIT 및 제3자 고지 검증

2026-12-04 KST. 소유자가 RuleBreak가 작성한 부분에 MIT, 2026 Junsuk Lee 적용을 승인했다. 이전 라운드의 라이선스 선택 보류는 이 결정으로 해소됐다. 실제 검증 범위는 소스 ZIP, RuleBreak wheel·sdist, 브라우저 정적 빌드다.

| 검사 | 관측한 결과 |
| --- | --- |
| 자체 코드 | 루트와 두 npm 패키지의 MIT 원문 바이트 일치. 두 package.json과 두 lockfile 프로젝트 항목, pyproject 및 빌드된 Python METADATA/PKG-INFO에 MIT 표기. README 배지·직접 작성 범위 확인. |
| Python | uv.lock 58개와 setuptools 빌드용 1개. 공식 sdist/기준 wheel 118개 해시와 고지 131파일을 대조했다. 각 패키지의 모든 잠금 wheel URL·해시 집합을 확인했다. 기준 wheel 외 타 플랫폼 wheel 내부 전체를 조사했다는 의미로 사용하지 않는다. |
| npm | 두 잠금 파일의 211개 위치, 205개 고유 name@version·SRI를 확인했다. 208개 원문 파일, 아카이브 경로와 상류 원본 7건을 포함한 출처 연결 328개 대조. |
| 도구·자산 | 도구·포함 데이터·선택 연동 21건, 로컬 원문 20개. Actions 3개는 공식 버전의 전체 커밋 SHA로 고정했다. Chrome 전용 약관은 배포본·원문 위치와 지문으로 연결했다. 미선택 Ollama 모델의 약관과 digest를 추정하지 않았다. |
| 원본과 조건 | Rust/JS 번들, React DOM 원본 파일 헤더, JSON Schema 데이터, LGPL을 포함한 setuptools, MPL CA 번들, CC-BY 자료의 상류 고지를 구분했다. 독립 원본 바이트 대조와 CSV 재생성 일치가 모두 통과했다. 조건이 불명확한 charset-normalizer 상류 테스트 말뭉치는 배포 대상에서 제외됐다. |
| 프런트엔드 | 최종 배포 폴더의 HTML과 연결된 JS·CSS, MIT, 7개 패키지와 두 빌드 헬퍼의 원본, JSON Schema 원문을 검사했다. 예상 밖의 추가 파일은 검사를 실패시킨다. |
| Python 배포 | 실제 wheel과 sdist에서 프로젝트 모듈·합성 예제·예상 멤버 목록과 원본 바이트·라이선스 선언을 검사했다. 의존성 코드나 빌드 도구 바이너리를 동봉하지 않는다. |
| 소스 ZIP | e1419493b50dec878441f328e7109fae9cd90fd0의 추적 파일 639개와 ZIP 바이트가 일치했고 release 검사 finding 0건이었다. 구체적인 로그는 아래에 있다. |
| 사용자 시나리오 | 새 디렉터리에 이 ZIP을 풀고 README 명령으로 Python/Node 환경과 DB를 만들었다. 8000/5173 서버에서 세 모델의 보상 차이 40/90/0을 재현했다. Python 251 passed, skip 0, 경고 1건. 코어 분기 565/614(92.02%). 2개 뷰포트의 실제 Chromium 22 passed, skip 0. |
| 미확인 사항 | 배포본 속 패키지 전체 권리자명이 명시되지 않은 Python 4개·npm 24개를 원문 그대로 기록했다. @redocly/config 0.22.0의 공식 소스 Git URL은 확인되지 않아 SRI가 일치하는 공식 npm 아카이브로 연결했다. 외부 코드 전체와의 표절/부분 일치, 사용자가 이후 설치할 임의 모델, 변경된 재배포 방식에 대한 권리 보장은 검증 범위 밖이다. |

## 발견과 수정

- 독립 검토에서 파일 수가 부족한 wheel·sdist·웹 폴더, 변경된 wheel hash, 추가 워크플로의 미고정 액션, 등록되지 않은 폰트·모델이 초기 검사에서 통과했다. 검사 대상을 실제 파일 집합·바이트, 전체 wheel 집합, 전체 workflow 및 자산 목록으로 확장했다. 회귀 사례는 [라이선스 정책 테스트](../../../tests/test_license_policy.py)에 있다.
- 첫 커밋 cbf1700에서 요약 CSV보다 늦게 반영된 두 패키지의 권리자 기록으로 정확한 일치 검사가 실패했다. 실제 ZIP과 원격 Linux에서 재현했다. 공식 원문 기록에 맞춰 CSV를 다시 생성해 e141949로 커밋하고 같은 검증을 반복했다. [실패한 GitHub Actions](https://github.com/biabio0503/rulebreaker/actions/runs/47266781048) · [수정 후 실행](https://github.com/biabio0503/rulebreaker/actions/runs/47267080813)

실행 환경은 Apple M4/macOS arm64, Python 3.11.18, Node 24.22.0이다. 호스트의 패키지 다운로드 캐시와 Chromium을 재사용했고 테스트용 가상환경·node_modules·SQLite는 새로 만들었다. 로그에는 로컬 절대 경로 접두사를 축약했다. [소스 및 ZIP 감사](source-audit.json) · [배포물 검사](artifacts.log) · [기본 실행](readme.log) · [Python](pytest.log) · [분기](branches.log) · [Playwright](playwright.log)

GitHub-hosted Linux CI 실행 47267080813은 성공으로 종료됐다. 원격 job 144820246478 로그에서 Python 251개, Vitest 4개, Chromium 22개, 분기 565/614, 원격에서 다시 받은 upstream 아카이브 및 wheel/sdist/browser/ZIP 검사의 통과를 확인했다. GitHub의 새 checkout과 macOS의 별도 ZIP 추출 환경 양쪽에서 같은 제품·테스트·출처 자료를 사용했다. [검증 job](https://github.com/biabio0503/rulebreaker/actions/runs/47267080813/job/144820246478)

수정 후 별도 검토자가 e141949의 21개 라이선스 회귀를 재실행해 모두 통과하는지 확인했다. 독립적으로 만든 ZIP도 639개 파일 및 동일 SHA-256을 기록했다. 해당 추출본에서 setuptools 83.0.0으로 wheel·sdist를 생성해 실제 모듈·예제·고지를 검사했다. 내부 평가에서 B5는 9.5/10, C4는 19/20을 인정했다. 미표기된 상류 권리자와 향후 산출물·자산 범위가 바뀔 때 필요한 수동 심사는 감점에 포함됐다.
