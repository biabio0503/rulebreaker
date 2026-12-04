# 오프라인 실행 검증

2026-12-05 KST, macOS arm64. 제품 커밋 `a4ac8d7f28d00566e03443802a9d51fb36c392ad`의 분리된 로컬 복제본에서 Python 3.11.18, uv 0.13.12, Node 24.22.0, npm 11.19.1, 설치된 Chromium 156.0.8078.4로 확인했다. 새 가상환경과 새 node_modules에는 잠금 파일을 적용했다. 호스트에 미리 받은 Python·Node·Chromium과 uv/npm 캐시를 사용했다. [환경](environment.json) · [uv 설치](uv-offline-install.log) · [npm 설치](npm-offline-install.log)

| 검사 | 실행 방법 | 결과 |
|---|---|---|
| README 시작 | 문서의 Uvicorn 및 Vite 명령을 8000/5173에 실행. 외부 IP 차단. 임시 SQLite 사용 | 백엔드와 프런트 프록시 모두 health=ok, HTML 제목 RuleBreak, DB 생성. [실행](readme-launch.log) |
| 실제 API 재시작 | DNS 조회와 외부 IP 연결을 거부·기록하는 Python 감사 훅. 실서비스를 중지하고 같은 파일에서 재실행 | 판본·시뮬레이션 보존, 반례 영수증 일치. 로컬 소켓 이벤트 14개, 외부 시도 0. [결과](offline-api.log) |
| 전체 Chromium | macOS sandbox-exec로 브라우저와 자식 프로세스의 외부 연결 차단. 문서 전용 외부 IP의 연결 시도가 EPERM인지 선검사 | 72개 시나리오 × 1280×800·1440×900, **144/144 통과**. [전체 실행](offline-chromium.log) |
| 실제 편집·재생·저장·보고서 | 두 해상도에서 빈 프로젝트에 님 규칙을 작성. 시뮬레이션·반례·그래프·수정·저장·다운로드를 이어서 실행. HTTP와 WebSocket 출처를 감시 | 두 실행 모두 127.0.0.1의 HTTP/WS만 관측. 외부 요청 0, 화면 예외 0. [1280](desktop-1280/browser-network.json) · [1440](desktop-1440/browser-network.json) |
| 빌드된 배포 화면 | Vite 배포 빌드를 기본 4173에서 preview하고 실제 Chromium·백엔드로 커넥트 포 분석 및 JSON 다운로드 | CONFIRMED 경고 1개와 실제 행동열 확인, 보고서 원문과 화면 원문 일치. 출처 127.0.0.1:4173 하나, 외부 및 페이지 오류 0. [결과](production-offline.json) · [검증 코드](production-smoke.mjs) |
| 원격 리소스 | 앱 엔트리·소스 60개에서 네트워크 호출과 절대 URL 등을 검색. 빌드한 HTML·CSS의 자산 경로와 번들의 URL 문맥 대조 | HTML의 JS·CSS·SVG 3개가 모두 로컬 파일. CSS 원격 참조 0. 번들 URL에는 React 오류 문서, DOM 네임스페이스와 AJV/JSON Schema 메타스키마 식별자가 들어 있었다. 배포 화면 실행에서 원격 요청 0. [소스](runtime-resource-source.json) · [빌드 자산](production-assets.json) |

실제 API·브라우저·README·배포 실행에는 `env -i`로 HOME, PATH, TMPDIR, LANG만 전달했다. 앱의 연산과 저장에는 로컬 FastAPI와 SQLite를 사용했다. 로컬 개발·배포 UI는 모델 서버, API 키, CDN 및 추가 다운로드 없이 동작했다. 외부망 차단은 해당 검증 프로세스와 자식 프로세스에 적용했다.

최초의 실행 환경은 loopback 바인딩과 중첩 OS 프로필을 각각 EPERM으로 거절했다. 해당 로컬 작업을 허용받은 후 위의 외부 연결 차단을 유지하고 검증했다. 또 다른 보조 실행에서는 동시에 진행 중인 테스트와 분리하려고 preview에 임의의 4174 포트를 사용했다. 제품의 로컬 Origin 정책이 프로젝트 쓰기를 403으로 거절했다. 기본 4173에서 다시 검증한 결과가 위 배포 화면 행이다. [바인딩](offline-api-first.log) · [중첩 프로필](offline-browser-first.log) · [4174 진단](production-attempt-2.stderr)

Python은 Starlette 테스트 클라이언트 사용 중단 안내 1건을 출력했다. Vite는 압축 전 714.42 kB의 JS 파일이 500 kB 권장 크기를 넘는다고 안내했다. 두 실행의 종료 코드는 각각 0이다. [Python 로그](python-tests.log) · [빌드 로그](frontend-build.log)
