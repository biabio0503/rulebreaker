# Phase 2 · 품질 회귀와 채택 기록

공개 회귀와 독립 E1은 동일 제품 커밋 `89bdb65`에서 측정했다. 이후 커밋의 `backend/`와 `frontend/src/`는 이 제품과 같다. 독립 제품 체크아웃에서 기존 Python·브라우저·API·CLI를 실행했고, 새 Studio 입력부터 영수증까지는 같은 제품의 실제 프런트엔드와 서버로 추가 검증했다.

| 검사 | 실제 결과 |
|---|---|
| 전체 Python과 고정 V2 채점기 | 833개 통과, 건너뜀 0개. 기존 TestClient에 관한 사용 중단 예고 1건. 순수 코어 분기 2,383/2,762 (86.28%), 기준 85%. [pytest](quality/pytest.log) · [분기 커버리지](quality/core-coverage.log) |
| 공식 E0 | 예측과 채점 506/506 일치. 원래 정확 원인 15건 전수 보존. 독립 재생 164/164. [분할별 대조](e0/logs/strict-byte-comparison.log) · [보존 집계](e0/preservation.json) |
| 영수증·패킷 | 기존 API 영수증 98/98 일치, 변조 1/1 거부. Studio A/B 패킷 324개와 공식 예측 대조, 경고 98개의 화면·Markdown 관측 일치. [영수증](quality/archived-receipts.json) · [패킷](quality/studio-parity.json) · [관측 표시](quality/studio-render.log) |
| 프런트엔드 | Vitest 42/42, 기존 Chromium 1280·1440 합계 140/140 통과. 추가 전용 Studio E2E는 옵션 기본 비활성 확인 → 규칙 단독 추론 → 위험과 추정 속성 확인 → 영수증 재생 2/2 통과. [Vitest](quality/vitest.log.gz) · [기존 브라우저](quality/playwright-loopback.log) · [대칭성 브라우저](quality/symmetry-browser.log) |
| 실제 API·CLI 및 산출물 | 로컬 서버 재시작 후 rules·intent 영수증 재생, 외부 연결 시도 0개. CLI와 폼 왕복 통과, Vite와 wheel/sdist 빌드 및 고지 검산 통과. [API](quality/live-api-loopback.log) · [CLI](quality/legacy-cli.json) · [폼](quality/form-roundtrip.log) · [패키지](quality/package-notices.log) |
| 평가자 대조 | 원래 E1 채점기 왜곡 대조 8개, 보충 평가의 등록 표적 도달·변조 및 일반화 검산 통과. E0 비교 스크립트의 정리 전후 행별 요약과 압축된 506행이 바이트 단위로 일치했다. [독립 대조](quality/independent-checks.log) |
| 정적 품질 | 최종 트리 전체 Ruff lint/format, mypy 81파일, OpenAPI·Prettier·ESLint·TypeScript 및 272개 의존성 카탈로그 검사 통과. [최종 검사](quality/final-checks.log) |

**실패와 정정.** 동결 제품에서 새 테스트 파일의 import 순서와 평가 원본 파일의 서식이 Ruff에 걸렸다. 테스트 import를 정리했다. 평가에 사용한 보충 코드는 원래 바이트와 파일별 해시를 유지한 소스 아카이브로 보관했다. 빈 디렉터리에 풀어 manifest와 scorer SHA를 모두 확인한 뒤 독립 대조를 다시 통과했다. 현재 유지하는 스크립트에 기존 저장소의 lint/format 게이트를 그대로 실행했다. 형식 변경 전의 코드는 동결 및 증거 커밋에서 볼 수 있다. [동결본 품질 원시 기록](quality/quality-checks.json) · [검사별 로그 지문](quality/quality-summary.json) · [보충 평가 원본](controls/evaluator.tar.gz)

관리 샌드박스는 첫 시도에서 로컬 서버의 포트 바인딩을 막았다. 루프백 권한을 받아 같은 회귀를 실행했다. 별도 Studio 테스트에서 임의 프런트엔드 포트를 사용한 최초 실행은 기존 Origin 제한에 걸렸다. 제품의 허용 포트 8000과 격리된 DB를 사용해 두 화면 크기의 시나리오를 재실행했다. 제품의 접근 정책이나 테스트의 검증 조건은 수정하지 않았다.

**채택 범위.** 규칙 단독으로 관측 가능한 대칭성 위험을 찾는 명시적 옵션으로 사용한다. E1의 작은 보충 시험과 기존 E0 보존 결과가 근거다. 원래 E1에 대한 신규 표적과 실제 게임 일반화 증거는 없으며, 가족별 예외 경고와 다수 오판이 남는다. 프로세스 수·탐색 예산은 원래 계약을 적용했고, 시간과 RSS는 공유 호스트의 잠정 관측이다. Phase 1 결합·단독 비용 재측정은 [통합 보고서](PHASE2_INTEGRATION.md)에 범위와 접점을 남겼다.
