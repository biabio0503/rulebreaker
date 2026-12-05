# Phase 8 품질 검사

Python 및 브라우저를 포함한 기능 검사는 동결판 `8a8e5d3626a7b24acadc58700a70723f59b58a45`에서 실행했다. 외부 참조 설명을 정정한 배포 후보 `4dd5ba2b830bafd845a8d8c4d591f9ea8a77836a`에서는 새 체크아웃으로 설치·빌드·원문·ZIP 검사를 반복했다. 두 판본 사이에 바뀐 파일은 REFERENCES.md 하나다. [변경 파일](packaging/logs/changed-files.log) · [재현](REPRODUCE.md)

| 검사 | 실측 |
|---|---|
| Python 전체, E0·E1 독립 채점기 자체 시험 | Python 967/967, E0 3/3, E1 8/8. 두 차례 모두 통과했다. [전체](logs/repeat-python-suite.log) · [E0](logs/repeat-scorer-e0.log) · [E1](logs/repeat-scorer-e1.log) |
| 핵심 분기 | 3,251/3,708, 87.68%. [분기별 결과](logs/repeat-core-coverage.log) |
| 프런트엔드 단위 검사 | 독립 가상환경에서 8개 파일, 46/46 통과. 처음에는 설치용 순수 Python 경로가 전달돼 실시간 패킷 생산 시험 한 건의 yaml import가 실패했다. 제품 코드 변경 없이 가상환경의 Python으로 전체를 다시 실행했다. [첫 실행](logs/frontend-unit.log) · [재실행](logs/frontend-unit-recheck.log) |
| Chromium | macOS 격리 정책에서 외부 IP 연결 거부를 확인하고 1280×800·1440×900 두 화면의 실제 FastAPI/Vite 흐름 152/152가 통과했다. [전체](logs/browser-full.log) |
| 작성·API·CLI | 폼 왕복 8/8, 보호 수순 13/13, 번들 모델 4종 CLI 종료 0, 실서버 4종 예제 저장·읽기·AST 왕복 통과. CLI의 부분 탐색은 동아리·퀘스트에서 그대로 기록했다. 역사적 A/B 영수증 98/98 일치, 위조 대조 1건 거부. [폼](logs/form-roundtrip.log) · [보호 수순](logs/protected-examples.log) · [API](logs/live-api.log) · [영수증](logs/legacy-receipts.json) |
| 정적 검사와 빌드 | Ruff 전체 lint·format, mypy, OpenAPI 동기화, Prettier, ESLint, TypeScript, Vite 빌드 통과. [종료 코드](logs/static-status.tsv) |
| 오프라인 설치 | 두 판본 모두 빈 설치 경로에 Python·npm 잠금 의존성을 캐시에서 설치하고 빌드했다. 판본을 열고 A/B 영수증을 서버 재시작 뒤 재생했다. 최종판은 loopback 소켓 이벤트 20건, 외부 시도 0건. 최초 Python·Node·Chromium 설치는 검사 전 준비된 호스트에서 실행했다. [초기 동결판](logs/clean-install-and-api.log) · [배포 후보](packaging/logs/clean-install-and-api.log) |
| 라이선스와 참조 | 의존성 기록 272개. Python 59개 릴리스·원본 해시 118개·고지 131개와 npm 207개 아카이브·잠금 위치 213개·원문 210개·출처 참조 330개(외부 원문 7개)를 캐시의 원본으로 검산했다. 도구 21개와 고정 GitHub Actions 3개도 확인했다. [Python](packaging/logs/python-originals.log) · [npm](packaging/logs/npm-originals.log) · [고지](packaging/logs/shipped-notices.log) |
| 배포물 | 브라우저 9개 모듈·2개 빌드 helper 및 wheel/sdist 전체 내용과 고지를 검증했다. 두 판본의 ZIP 모두 Git 항목 4,137개와 일치, 감사 지적 0건. 브라우저 목록을 7개로 요약한 과거 참조 문장을 실제 9개 및 MIT/ISC/BSD-3-Clause에 맞춰 정정했다. [ZIP](packaging/logs/release-audit.log) · [배포물 지문](packaging/logs/distribution-digests.log) |

Python 첫 일괄 실행의 하위 검사는 모두 통과했다. 별도 프런트엔드 명령의 인터프리터 경로를 고치는 동안 실행 중인 셸 래퍼의 마지막 읽기가 실패해 고정된 스크립트에서 Python 네 항목을 모두 재실행했다. 같은 시점에 실행 중이던 브라우저 래퍼에서도 마지막 읽기 오류가 발생했다. Playwright 자체의 완료 출력 152/152와 별도 저장한 하위 프로세스 종료 코드 0을 대조했다. 설치·정적·UI에서 사용한 원본 및 공개 로그 지문을 각각 저장했다. Vite의 500 kB 청크 권고와 Starlette의 테스트 클라이언트 지원 중단 예고는 해당 실행에서 경고로 기록됐다. [초기 검사 종료 코드](logs/python-status.tsv) · [재실행 종료 코드](logs/repeat-python-status.tsv) · [로그 지문](log-digests.json) · [배포 감사 로그 지문](packaging/log-digests.json)
