# RuleBreak 4단계 인계

**최종 기능 커밋 `33266577d207e717371fa2764c0eb07589ab80cb` · 브랜치 `codex/explanation` · 공통 기준 `906ac3b97b320e499f336e8fa016298b10bc91dc` (`parallel-base-v1`).** 인계 기록은 이 기능 커밋 다음의 문서 커밋에 있다. 인계 시점의 최종 SHA는 `git log -1 --format=%H -- docs/parallel/EXPLANATION_HANDOFF.md`로 확인할 수 있다.

## 사용 경로

Rule Studio에서 **규칙 검증 V2 → 현재 규칙 검사**를 실행한다. 결과에는 분석 모드, 입력 조건, 탐색 예산·실적·종료 사유와 발견별 확실성·영향도 근거가 나온다. 발견이 여러 개면 주체와 직접 근거를 대조한 뒤 항목을 선택한다.

- **발생 조건과 원인**. 각 증인의 기대·실제 값, 행동 주체·인자, 전후 스냅샷과 근거 위치로 관측 문장을 생성한다. 이전 상태를 읽는 조건, 누적 보상·기여, 주체별 마지막 상태 변화와 후속 규칙의 정적 읽기를 역추적한다. 행동 횟수·기한 판정에는 관련 선행 행동 기록을 표시한다. 개별 조건 적용 여부와 과거 어느 판본에서 수정됐는지는 근거가 있을 때만 판단할 수 있다.
- **재생**. 초기 상태, 전체 행동열, 이전·다음·직접 이동, 처음부터 연속 재생과 일시 정지를 제공한다. 후보·기준 규칙의 주체별 상태, 보상·기여·종료·승패를 각 쪽 프레임에서 비교한다. 대상 바인딩과 효과별 조건·실행 기록이 있으면 표시한다. 유한 증인의 최초 위반 관측, 교착 상태의 후속 선택 검사 수, 순환의 진입점·한 바퀴·닫힌 요소 인증서, 도달 불가의 완결 그래프 인증서를 구분한다.
- **재검증**. `행동열 다시 재생`은 원래 분석 입력·양쪽 실행 해시·영수증으로 `/semantic/replay`를 호출한다. `matched`가 참일 때만 목표 반례의 재현 확인을 표시한다. `수별 실행 근거 불러오기`는 후보의 저장 원문과 실행 해시가 일치하는 최대 128수 증인에 제공한다. 각 시뮬레이터 수의 주체·인자·허용·사유·전후 값이 대응할 때만 guard·효과 이벤트를 결합한다.
- **의존성 그래프와 소스**. 전체 규칙 또는 현재 발견 관련 규칙에서 노드를 선택해 인접한 읽기·쓰기·실행 간선과 정의를 확인한다. 편집 중인 원문에서도 사용할 수 있다. 출처 버튼은 후보 편집기의 행·열·폼 경로나 기준 원문의 위치로 연결된다. 좌표가 없는 독립 의도는 경로로 표시한다.
- **보고서**. 기존 JSON 다운로드(`rulebreak.semantic-report.v1`)를 유지한다. Markdown에는 발견별 발생 조건·직접 근거·관련 규칙·단계별 변화·인증서·분석 한계가 들어간다. 공통 결과 JSON(`rulebreak.analysis-result.v1`)은 양쪽 원문의 UTF-8 SHA-256, 원래 검증 입력·응답·영수증, 수별 선택 근거를 보존한다.

## 변경 파일

| 영역 | 파일 |
|---|---|
| 실제 제품 진입점 | `frontend/src/screens/SemanticPanel.tsx`, `frontend/src/screens/ReviewGraph.tsx`, `frontend/src/components/FindingReplay.tsx` |
| 공통 결과 해석·분석·출력 | `frontend/src/components/explanation/{evidence,dependencies,report,packet,labels,graphLabels}.ts` |
| 결과·재생·그래프 UI | `frontend/src/components/explanation/{AnalysisResults,TracePlayer,RuleGraph,Neighborhood}.tsx`, `frontend/src/components/explanation/explanation.css` |
| 검증 | `frontend/tests/unit/explanation/{evidence.test.ts,boundaries.test.tsx}`, `frontend/tests/e2e/explanation/results.spec.ts` |
| 인계·요청·증거 | 이 문서, `docs/parallel/CHANGE_REQUESTS.md`, `docs/parallel/EXPLANATION_REQUESTS.md`, `docs/parallel/explanation/`의 실행 로그·화면 캡처 |

## 실제 실행 결과

로컬 macOS, Python 3.11.18, Node.js 24.22.0, Chromium에서 확인했다. 서로 다른 worktree가 같은 기기를 사용하므로 최종 브라우저 검사는 격리된 임시 DB와 18041(API)·5173(Vite) 포트를 사용했다. 임시 Playwright 설정은 기존 프로젝트·테스트 목록·제한시간·해상도를 유지하고 포트와 절대 경로를 맞췄다. 기본 포트가 비어 있으면 저장소의 기본 명령을 그대로 사용한다.

| 검사 | 실행 결과 |
|---|---|
| Python 계약·원인·그래프·보고서 | `.venv/bin/pytest -q tests/test_parallel_contract.py tests/test_blame.py tests/test_board_blame.py tests/test_graph.py tests/test_report.py` **21 통과**. 의존성 사용 중단 안내 1건. |
| 소비자 단위·계약 회귀 | `npm --prefix frontend test -- --run` **34 통과**, 그중 이번 단계 신규 17개. |
| Chromium E2E | `npm --prefix frontend run e2e`와 같은 전체 목록. **88 통과, 실패·건너뜀 0**, 1280×800·1440×900. 신규 5개 시나리오를 해상도별로 수행했다. |
| 정적 검사·빌드 | `api:check`, `format:check`, `lint`, `build`(TypeScript와 Vite), `scripts/oss_inventory.py --check` 통과. Vite의 번들 크기 안내가 남는다. |

검증 중 다중 발견 목록에서 님 게임의 두 번째 증인에 해당하는 직접 근거가 즉시 보이지 않아 기존 E2E가 실패했다. 목록에 각 발견의 주체와 직접 근거 버튼을 복원한 뒤 기존 테스트 원문으로 재검증했다. [검사 로그](explanation/checks.log.gz) · [브라우저 로그](explanation/chromium.log.gz) · [반례 재생](explanation/replay-1280.png) · [규칙 의존성](explanation/graph-1440.png)

## 근거별 검증 범위

**실제 엔진**. 공통 fixture의 입력 규칙을 현재 worktree의 실제 분석기에 다시 넣었다. API 계약 검사에서는 증인과 영수증, 양쪽 Simulator 이벤트, 변조한 인증서의 거부를 확인했다. 브라우저에서는 저장한 규칙에서 실제 판본 차이·교착·순환·도달 불가를 새로 분석하고 재검증했다. 정상·깊이 제한, 변경된 원문과 저장 판본의 분리, 양쪽 프레임의 상태 변화, 공통 JSON의 스키마와 원문 지문, Markdown, 소스 이동, 변조 영수증의 불일치 표시를 확인했다. 기존 커넥트 포·님·출석·보고서 흐름도 전체 회귀에 포함된다.

**fixture와 단위 검증**. 보관된 다섯 v1 봉투를 결과 구성요소에 직접 넣었다. `defect`에 작성자가 제공한 대상 역할과 양쪽의 실행 확장, 빈 대상·미제공·null의 차이, 불일치한 증거 해시/대상 바인딩, 주체별 선행 변경, 누적 보상, 전이 직전 값, 횟수 조건과 미선언 행동을 확인했다. 합성 단위 입력으로 새 kind 문자열, 자료 누락, 0수 위반을 검증했다. 미래 kind의 판정 단계와 탐지 성능은 이 테스트로 인증하지 않는다.

## 지원 한계와 인터페이스 요청

- 공통 v1은 수별 대상과 실행 근거를 선택적으로 담는다. 편집본, 긴 증인, 정확한 저장 판본을 확인할 수 없는 기준 원문은 제공된 프레임까지 설명한다. 일반 인자를 대상 역할로 해석하지 않는다.
- 정적 읽기에는 단락 평가로 실행되지 않은 피연산자가 포함될 수 있다. 그래프는 직접 출처·관측된 변화·추가 조사할 규칙을 보여 준다. 시간 조건의 숨은 모니터 값, 개별 하위식의 평가, 일반적 필요충분조건, 뿌리 원인이나 수정 이력을 임의로 복원하지 않는다.
- 소비자 구현에는 공통 스키마 변경이 필요하지 않았다. 수별 근거의 실제 공급과 향후 확장 세 건은 [요청서](EXPLANATION_REQUESTS.md)에 기록했다. 기존 사용자의 독립 원인 탐색 옵션 테스트는 3단계 소유이며 이번 Python 검사 집합 밖이다. 전체 Python 게이트의 기준선은 [통합 지침](INTEGRATION.md)에 있다.

## 5단계 통합 인수 조건

1. 통합 담당자가 새로운 엔진에서 실제 신규 유형별로 입력·응답·원문 지문·증거 해시를 확보한다. 같은 소스와 계약을 Studio에서 분석해 모드·범위·개별 확실성·최초 관측 또는 그래프 근거를 실제 출력과 대조한다.
2. 다중 발견, 서로 다른 후보/기준 주체·행동 이름, 0수 상태, 거부·롤백, 진행 조건과 자원 제한을 포함한다. 각 수의 행동·전후 상태를 비교하고 근거가 누락된 수의 대상 및 실행 여부가 확인 불가인지 검사한다.
3. 기존 v1 영수증과 새 영수증을 각각 재생한다. 원문/해시가 달라진 판본, 변조된 witness·인증서·영수증이 성공으로 보이지 않아야 한다. 순환에는 진입과 한 바퀴, 도달 불가에는 완결 인증서가 필요하다.
4. 공통 스키마·OpenAPI 생성물 검사, 위 소비자 단위 및 Chromium E2E, 통합 지침의 전체 생산자 게이트를 실행한다. 신규 실제 결과로 검증한 범위와 CR-E01~03의 처리 결과를 통합 기록에 남긴다.

이 인계의 검증 대상은 공통 기준에서 분기한 4단계 소비자다. 3단계의 신규 엔진을 합친 실행과 `codex/dev` 통합은 5단계에서 확인한다.
