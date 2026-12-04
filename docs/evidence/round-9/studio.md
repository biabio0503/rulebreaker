# T-09 브라우저 검증

2026-12-04 KST. 저장과 검증은 Vite 프록시를 통해 실제 FastAPI 서버와 전용 임시 SQLite 데이터베이스를 사용했다. 생성한 OpenAPI 타입과 AJV 응답 검증기를 연결했다. Rule Studio는 편집기에 입력한 YAML을 검증하고 폼 변경은 서버의 render-model을 거쳐 새 YAML을 받는다.

최초 브라우저 검사에서 1280과 1440 모두 예제의 규칙 ID 대신 새 모델 ID를 표시했다. 서버의 Golden 응답에 actor 필드가 추가되면서 기존 클라이언트 스키마가 revision을 거부한 것이 원인이었다. 로컬 OpenAPI에서 클라이언트를 재생성했다. 저장된 head가 있는데 revision을 읽을 수 없는 경우 편집기를 열기 전에 재시도 화면을 표시하도록 수정했다.

- Chromium, 1280×800 및 1440×900. `npx playwright test tests/e2e/studio.spec.ts`에서 2 passed, 0 skipped, 4.3s. 예제 열기, 폼 편집, YAML 왕복, 잘못된 YAML 거부, 저장 버튼 비활성, 오류 위치 포커스, 수정 후 버전 저장과 새로고침을 확인했다. 가로 스크롤 없음, 페이지 예외 및 예상하지 않은 콘솔 오류 0건. 잘못된 YAML을 의도적으로 전송한 요청의 HTTP 400은 예상 응답이다.
- `npm run typecheck`, `npm run lint`, `npm run api:check` 통과. `npm test -- --run` 4 passed. `npm run build`에서 번들 및 THIRD_PARTY_LICENSES.md를 생성했다.
- 실제 화면은 [대시보드 1280](dashboard-1280.png), [편집기 1440](studio-1440.png), [입력 오류 1280](invalid-1280.png)에 있다. 두 화면 크기의 PNG를 이 폴더에 보존했다.
