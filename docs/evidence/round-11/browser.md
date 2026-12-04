# 시뮬레이터·탐색·재현 검증

2026-12-04 KST. `npx playwright test tests/e2e/analysis.spec.ts`로 실제 Chromium 및 SQLite/FastAPI 작업 프로세스를 실행했다. 1280×800과 1440×900에서 4 passed, 0 skipped, 5.8s. API 모킹은 사용하지 않았다.

- 동아리 정상 3회 출석 시나리오를 실행해 50점을 확인한 뒤 초기화했다. 가입 전 출석은 거부됐다.
- 깊이 8 탐색의 +40 행을 열고, 원본과 단일 삭제 최소 경로를 전환했다. Rule Blame 소스 링크로 원본 YAML 편집기에 키보드 포커스를 이동했다.
- 상태 한도를 1로 설정해 PARTIAL 문구를 확인했다. 별도 유한 입력의 진행 중 검색을 작업 관리자로 취소해 CANCELLED를 확인했다. 콘솔 오류와 페이지 예외에 대한 단언도 통과했다.
- [시뮬레이터](simulator-1280.png) · [탐색](hunter-1440.png) · [재현](replay-1440.png)
