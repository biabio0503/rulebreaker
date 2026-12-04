# 사용자 정의 규칙의 실제 브라우저 검증

2026-12-04 KST. `npx playwright test tests/e2e/custom-project.spec.ts`는 Chromium 1280×800과 1440×900에서 실제 DB/API/워커를 실행했다. 결과 2 passed, 0 skipped, 9.3s.

새 빈 프로젝트에 활동당 3점을 지급하는 규칙을 입력했다. 폼으로 행동에 정수형 minutes 매개변수를 추가했다. 사용자가 보호 시나리오의 참여자, 매개변수 5, 단계별 허용 여부, 기대 보상 3점, visits 기여 1, has_work 상태 true를 기록했다. 저장 후 API에서 원본 revision을 읽어 항목별로 대조했다. 시뮬레이터로 시나리오를 골라 3점을 확인했고 깊이 2에서 +2 대안 경로를 찾았다.

시나리오 삭제 확인과 되돌리기를 거쳐 보호 의도 수정만으로 두 번째 버전을 만들었다. 첫 번째 버전을 선택해 별도 프로젝트로 복제하고 복제본의 기원 ID, SHA-256 및 보호 시나리오가 첫 번째와 일치하는지 검사했다. [브라우저 테스트](../../../frontend/tests/e2e/custom-project.spec.ts)

후속 통합 실행에서 두 해상도 모두 통과했다. [전체 브라우저·접근성 검토](browser-review.md) · [1280 보호 시나리오](custom-golden-1280.png) · [1440 보호 시나리오](custom-golden-1440.png)
