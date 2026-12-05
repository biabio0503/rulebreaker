# RuleBreak Studio UI 인계 관찰

제품 코드 4dd5ba2, 행사 평가 74fdb46, 제출 준비 브랜치 feature/submission-polish. `git diff 4dd5ba2 74fdb46 -- backend frontend examples`는 빈 diff다. 실제 브라우저/백엔드 시험은 1280×800, 1440×900에서 같은 76개 시나리오를 실행한다.

| 화면/작업 | 현재 연결과 조건 |
| --- | --- |
| Dashboard | /projects 및 /examples. 빈 프로젝트 생성, 선택한 프로젝트 복제, 저장 목록, 최근 hunt 기록. 커넥트 포·동아리 출석·퀘스트 보상·봉사 포인트 4개. 평가용 75개 행사 모델은 카탈로그에 자동 포함되지 않는다. |
| Rule Studio | 폼↔YAML, 파일 가져오기/내보내기, DSL 컴파일/오류 위치, 규칙서, undo/redo 및 저장 판본 비교. 예제는 새 프로젝트로 열린다. 마지막 유효 모델, 원문/댓글 보존, 저장 충돌 복구를 유지한다. |
| Rule Studio → 규칙 검증 V2 | 접힌 패널에서 A(규칙) 또는 B(설계 의도), 계약 폼·YAML, 대칭·독립 원인 및 깊이/상태/전이/초 예산 선택. 명시적 실행을 눌러 분석을 시작한다. 검사 중 표시와 프런트 응답 대기 취소가 있다. |
| 분석 결과 | 등급, 탐색 범위·종료 이유·상태/전이 수, 경고와 근거. 최초 위반/전후 상태/수순·원인 후보/보호 개입/그래프·작성 위치 점프. 소스와 계약 설정이 바뀌면 오래된 결과를 숨긴다. 모델·저장 SHA가 같아야 저장 판본의 수별 근거를 불러온다. JSON/Markdown 내보내기. |
| 보조 패널 | B 계약별 정적 범위와 실행 커버리지. 계약 확장 검토→이유를 적어 채택→새 B 실행. 선택 자원 보존량 추론은 별도 실행·재생·내보내기. 도달/종료 패널은 미관측·도달 불가·불완전 탐색을 구별. API의 사용자 정의 그래프 targets[]는 화면 입력이 없다. 별도의 ‘보드게임 의미 검증’ 패널은 보존한다. |
| Simulator | 저장 판본에서 행동·인자·주체를 골라 합법/거절, 조건·효과·전후 상태 확인. |
| Exploit Hunter / Exploit Replay | 동일 기여 보상 탐색. 비동기 작업 상태를 poll하고 서버 취소·부분 상태·정상/대안 행동열 및 귀속을 다룬다. Studio A/B는 Studio 결과 자체에서 재생한다. |
| Rule Graph | 저장 판본 읽기/쓰기/실행 관계와 선택된 행동열·소스 연결. Studio 결과 안에도 해당 발견에 한정한 별도 그래프가 있다. |
| Report / Version History | Hunt 실행 및 이전 저장 기록의 JSON/MD와 판본별 차이·복원. Studio A/B 결과는 화면 로컬 상태/직접 내보내기다. |

## API 계약

- 같은 출처의 /api/v1 프록시, OpenAPI에서 생성한 contracts.d.ts/schemas.json의 AJV 응답 검증. A/B result 쿼리는 include_violation_step=true&explanation_version=2. AnalysisPacket의 format=rulebreak.analysis-result.v1, input.source·contract, candidate, analysis, finding_details를 유지한다. 계약 확정/도달 탐색과 잠재/제안을 개별 분류한다.
- /semantic/intent-file, /semantic/result, /semantic/replay, /semantic/causes, /semantic/contracts/review, /semantic/contracts/adopt, /semantic/resources, /semantic/liveness. 원인에는 같은 모델·계약·증인 + 보호 수순. 재생은 candidate_hash + witness 또는 compact receipt 하나(sha256/kind/property_id/actor/moves). 리소스는 별도 보고서를 재생한다.
- /validate, /render-model, /projects, /revisions, /simulate, /runs/hunt, /runs/{id}, /runs/{id}/cancel, /runs/{id}/pairs/{index}, /revisions/{id}/graph, /runs/{id}/report. 판본 parent ID 충돌과 이전 영수증 재생을 보존한다.
- 전역 API 오류는 재시도·오류 code/필드/줄을 표시하고, 판본 로딩·오류와 빈 목록은 분리한다. 현재 상단 연결 상태는 연결 실패 때도 ‘연결 확인 중’이고 전역 오류가 따로 나온다. 의미 분석의 ‘응답 대기 취소’와 Hunter의 서버 작업 취소는 별도 동작이다.
- 노출 범위 검토에서 main.tsx부터 66개 파일에 닿고 나머지 1개는 index.html 아이콘이었다. 탐색 버튼의 비활성 제약은 프로젝트·저장 판본, 입력 유효성, 진행 중 작업과 일치한다. 예제 없는 화면, 실행 없는 보고서, 조건이 없는 원인 검산을 안내한다. 전체 버튼에 대한 전수 수동 탐색은 수행하지 않았다.

## UI 우선순위

1. 행사·게임 예제 하나씩에서 모델→명시 계약→확정 발견→반례→수동 수정→재검증 경로를 눈에 보이게 한다. 카탈로그 출석 예제와 행사 평가 모델의 출처·검증을 혼동하지 않는다.
2. 주 화면에 Studio 분석 실행점과 재생/원문 위치를 노출한다. Dashboard의 현재 안내와 독립 메뉴 Hunter/Replay는 보상 격차 탐색을 중심으로 구성되어 있다. A/B 보고서 내보내기와 저장 작업 Report 위치를 사용자가 찾을 수 있도록 구분한다.
3. B 계약 일치/채택 이유, 추정 위험과 확정, 불완전 탐색, 최소성 범위, 오래된 결과/판본 보호를 화면 전환과 내보내기에서도 유지한다. 데스크톱 키보드·재시도·저장 충돌 회귀를 계속 실행한다.


## 다음 개발의 기준

대표 분야는 행사 운영 규칙이고 커넥트 포를 두 번째 예제로 유지한다. 현재 사용자는 규칙을 작성하고 분석을 직접 실행한다. UI 개선의 수용 시나리오는 신청·납부·취소에서 잘못 지급된 금액 확인 → 반례 재생 → 효과 직접 수정 → 새 판본에서 같은 계약 재검사다. 탐색 한도 도달을 완료로 표시하거나 위험·계약 제안을 확정 경고로 세지 않는다. 근거 없는 최소 원인 주장과 현장 성능 일반화도 피한다. [실행 가능한 환불 예제](PRODUCT_DIRECTION.md) · [표현 기준](DOCUMENTATION_POLICY.md)

저장소 루트에서 두 터미널로 `.venv/bin/uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8000` 및 `npm --prefix frontend run dev`를 실행한다. UI 변경 때 `npm --prefix frontend run api:check`, `npm --prefix frontend run typecheck`, `npm --prefix frontend test -- --run`, `npm --prefix frontend run e2e`를 사용한다. [설치 순서](../../README.md) · [두 해상도와 검사 로그](evidence/frontend/commands.json)
