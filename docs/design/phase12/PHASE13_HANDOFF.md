# 실행과 후속 인수인계

작업 브랜치는 `feature/phase12-workspace`다. 엔진 `4dd5ba2`, Phase 10 `60e7386`, Phase 11 `005787b`에 기반한다. 실제 제품 UI의 마지막 코드 변경은 `3774007`이며, 이 위에 브라우저 경계 시험·증거·인수인계 커밋이 있다. 이 문서는 다음 작업의 시작 기준이다.

## 로컬 실행

Python 3.11, Node 24, 저장소 루트가 기준이다. 준비된 이 worktree에서는 두 터미널에서 아래 두 명령을 각각 실행한다.

```sh
.venv/bin/python -m uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000
```

```sh
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

브라우저에서 `http://127.0.0.1:5173/`을 연다. 새 체크아웃에서는 먼저 `uv sync --locked --extra dev --python python3.11`, `npm ci --prefix frontend`를 실행한다. OpenAPI 검사는 `npm ci --prefix frontend/scripts/contracts`, E2E는 잠금 버전의 Playwright Chromium 설치가 필요하다. E2E 서버는 임시 SQLite로 실행한다. [기존 설치 지침](../../../README.md)

## 시연 순서

1. **환불 예제 열기 → 설계 계약**에서 `refund_amount`의 가드와 전후식을 본다. **분석 실행** 후 방문 상태 7개·행동 검사 35회·확정 결함 1건을 확인한다.
2. 하단에서 납부와 취소 사이를 오가며 원문 및 잔액을 확인한다. **관련 규칙 열기 · cancel**에서 `cash + 3`을 `cash + 1`로 직접 고친다. **동일 조건 재검증** 후 환불 위반의 미관측, 공허한 별도 계약, 전체 보류를 함께 확인한다.
3. **축제 VIP 초대 입장**은 정상 예외, **커넥트 포 · 마지막 네 칸**은 기본 규칙만으로 발견한 차례 위반을 보여 준다. 동아리 출석·퀘스트 보상·봉사 포인트는 기존 서버 카탈로그와 저장 보상 분석 도구에서 사용할 수 있다.
4. 저장은 모델 원문·보호 수순의 판본을 만든다. 독립 계약은 YAML, 선택한 분석은 JSON/Markdown으로 따로 내보낼 수 있다.

## 남은 개선 후보

독립 검토는 상세 계약의 입력 밀도, 영어 서버 진단·공개 예제 설명, 별도 저장 도구의 시각적 일관성을 후속 후보로 남겼다. 수업 사용자 관찰, Safari·Firefox와 장시간 메모리 측정은 별도 검증 대상이다. 평가 기준·봉인 자료와 제품 엔진은 기존 이력을 따른다. [독립 UX 평가](UX_EVALUATION.md) · [실제 시나리오](E2E_TEST_REPORT.md) · [전체 검사](REGRESSION_REPORT.md)
