# 오프라인 및 설치 검증

2026-12-04 KST, macOS arm64. Python 3.11.18, Node 24.22.0, npm 11.19.1 및 설치된 Chromium을 사용했다. 검사 데이터베이스는 각 실행의 임시 디렉터리에 생성했다.

| 검증 | 방법 | 결과 |
|---|---|---|
| 새 설치 | README의 개발 의존성을 설치한 적 있는 호스트에서 빈 디렉터리에 소스와 잠금 파일을 복사했다. 새 venv와 새 node_modules를 생성했다. uv와 npm 모두 오프라인 모드로 강제했다. | `uv sync --locked --extra dev --offline`, `npm ci --offline`, `npm run build` 성공. [설치·실행 로그](../evidence/functional-audit/offline-install.log.gz) |
| 실제 API 재시작 | 새 환경에서 실제 Uvicorn을 임의의 loopback 포트로 실행. Python 소켓 감사 훅이 외부 이름조회·IP 연결을 기록하고 거부하도록 했다. | 예제에서 판본 저장·분석 후 서버를 종료했다. 같은 SQLite를 다시 열어 원래 HEAD로 시뮬레이션하고 같은 영수증을 검증했다. loopback 소켓 이벤트 14개, 외부 시도 0개. [재현 코드](../../scripts/audit_offline_api.py) |
| 브라우저와 자식 프로세스 | macOS 격리 정책을 Chromium·Vite·FastAPI 및 자식 프로세스에 적용해 외부 IP 연결을 거부했다. 검사 시작 시 문서 전용 외부 IP에 연결을 시도해 실제 거절을 확인했다. | 빈 프로젝트 작성부터 반례, 사용자 직접 수정, 저장 판본, 보고서까지 1280×800과 1440×900에서 완료. [차단 절차](../../scripts/check_offline_browser.sh) · [브라우저 로그](../evidence/functional-audit/browser-offline.log.gz) |
| 애플리케이션 요청 감시 | 브라우저 컨텍스트에서 HTTP(S)와 WebSocket 요청을 계측하고 서비스 워커를 차단했다. | 두 크기 모두 Vite의 loopback HTTP와 WebSocket 출처만 관측. 외부 요청·페이지 예외 각각 0건. [1280](../evidence/functional-audit/browser-network-1280.json) · [1440](../evidence/functional-audit/browser-network-1440.json) |

최종 프런트엔드 트리 `93f8205`에서 같은 OS 정책으로 전체 브라우저 142/142 통과를 확인했다. [전체 Chromium 실행](../evidence/functional-audit/chromium.log.gz)

검사에서 사용한 데이터 저장소는 로컬 SQLite였다. 외부 AI 키 제공, 모델 다운로드, 외부 DB 또는 CDN 접속 단계 없이 완료했다. 브라우저 설치 파일과 최초 호스트용 Python/Node 부트스트랩은 사전에 준비되어 있었다. 샌드박스 안에서 첫 설치·빌드는 통과했으나 포트 바인딩에서 EPERM이 발생했다. loopback 실행을 허용한 환경에서 같은 명령을 다시 실행했다. 브라우저의 외부 연결은 별도의 OS 정책으로 차단했다.

저장소 루트에서 다음 명령을 사용한다. uv·Python 3.11이 PATH에 있다면 첫 줄의 두 경로 지정을 생략할 수 있다. 캐시 위치는 `UV_CACHE_DIR`와 `npm_config_cache`로 지정할 수 있다.

```sh
RULEBREAK_UV="$PWD/.venv-bootstrap/bin/uv" RULEBREAK_PYTHON="$PWD/.python-interpreters/bin/python3.11" sh scripts/audit_offline_install.sh
sh scripts/check_offline_browser.sh audit-session  # 빈 프로젝트의 18단계, 두 화면 크기
sh scripts/check_offline_browser.sh                # 전체 142개
```

[설치 스크립트](../../scripts/audit_offline_install.sh) · [라이센스 및 로컬 개발 환경](../../README.md)
