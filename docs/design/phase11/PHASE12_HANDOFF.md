# RuleBreak Phase 12 인수인계

Phase 11 브랜치 `feature/phase11-ux-design`의 설계가 기준이다. 부모는 `feature/submission-polish@60e7386`, 제품 엔진은 `4dd5ba2`, 공개 행사 평가는 `74fdb46`이다. 제품은 유한 규칙 DSL, A/B 검증, 반례·원인 후보, 계약 커버리지와 승인 제안, 선택 추론, 판본·시뮬레이션·저장 보상 작업을 지원한다. UI 개편의 서버 호환 기준은 [API 연결 명세](API_UI_MAPPING.md)다.

## 열어서 확인하기

1. 저장소에서 [prototype/index.html](prototype/index.html)을 브라우저로 연다. 설치와 서버 실행 없이 동작한다. 디렉터리를 옮길 때는 함께 있는 CSS/JS와 저장소의 기존 브랜드 파일 경로를 유지한다.
2. **환불 예제 열기 → 분석 실행**. 3수 cancel을 눌러 cash가 1에서 4가 되고 계약 기대값은 2임을 확인한다. 초기·이전·다음·끝 이동 또는 자동 재생으로 수별 변화를 본다.
3. **규칙 편집 → cash 효과 수식**에서 `cash + 3`을 `cash + 1`로 직접 바꾸고 **효과 반영 → 동일 조건 재검증**을 누른다. 이전 환불 위반은 재현되지 않고, 전제가 성립하지 않은 별도 계약 때문에 전체 판정은 보류다.
4. **화면 목록**에서 잠재 위험, VIP 정상 예외, 커넥트 포, 잘못된 YAML, 부분 탐색을 연다. 프로토타입의 실행은 해당 입력 조합에 대해 사전에 확보한 실제 응답으로 화면 전이를 재현한다. 임의 입력은 초안으로 보존되며 라이브 엔진 결과를 생성하지 않는다.
5. [기존/새 화면 비교](evidence/comparison.html), [17개 화면 및 두 해상도](WORKSPACE_LAYOUT.md), [원인 후보](evidence/workspace/cause-candidates.png), [분석 설정](evidence/workspace/analysis-settings.png), [과거 실행](evidence/workspace/previous-execution.png)을 함께 확인한다.

## 설계 문서 찾아보기

| 결정할 일 | 명세 |
|---|---|
| 어떤 사용자가 어떤 문제를 푸는가 | [제품 UX](PRODUCT_UX_SPEC.md) · [기존 UI 감사](UX_AUDIT.md) · [사용자 흐름](USER_FLOWS.md) |
| 어디에 어떤 작업을 둘 것인가 | [정보 구조](INFORMATION_ARCHITECTURE.md) · [패널 배치·화면 색인](WORKSPACE_LAYOUT.md) |
| 어떤 컴포넌트와 입력 문맥을 공유하는가 | [디자인 시스템](DESIGN_SYSTEM.md) · [컴포넌트](COMPONENT_SPEC.md) · [상호작용·예외](INTERACTION_SPEC.md) |
| 어떤 응답이 의미와 좌표를 보증하는가 | [엔진/API 연결](API_UI_MAPPING.md) · [입력·결과 수명](STATE_MANAGEMENT_SPEC.md) · [실제 캡처 출처](evidence/CAPTURES.md) |
| 어떤 근거로 수용할 것인가 | [접근성](ACCESSIBILITY_SPEC.md) · [평가·개선 이력](UX_EVALUATION.md) · [결정 로그](DECISION_LOG.md) |
| 어느 파일을 누가 먼저 바꾸는가 | [구현 순서와 회귀 게이트](UI_IMPLEMENTATION_PLAN.md) · [공통/A/B/C 소유권](PARALLEL_WORK_PLAN.md) |

## 병렬 구현의 첫 인계

통합 담당자는 AppShell, 토큰, API 타입과 실행 스냅샷·선택 이벤트 계약을 먼저 제공한다. A는 Explorer·폼/YAML·계약·설정을, B는 Inspector·반례·그래프·커버리지·비교를, C는 예제 진입과 안내 본문을 맡는다. 기존 API의 raw source·candidate hash·contract와 UI의 로컬 선택을 분리한다. 현재 제품의 생성 스키마와 평가 입력은 공통 기준으로 유지한다.

제품 수용 시험은 실제 로컬 엔진·기존 저장 판본에서 실행한다. 새 UI는 잘못된 YAML, 409 충돌, 실행 중 편집과 늦은 응답, 구형 영수증, 미완료 및 공허한 의무를 포함해야 한다. Wizard나 설계 전용 화면 전환기를 제품 탐색으로 옮길 필요는 없다. 행사 카탈로그 추가·작성 예제 완성은 Phase 13에 넘긴다.

## 설계 검증 재현

기존 개발 의존성을 설치한 저장소 루트에서 실행한다. 캡처 도구는 별도 임시 DB를 사용한다. 브라우저 검사 결과는 지정한 출력 디렉터리에 쓴다.

```sh
PYTHONPATH=backend .venv/bin/python docs/design/phase11/evidence/capture.py /tmp/rulebreak-phase11.json
node docs/design/phase11/evidence/verify.cjs /tmp/rulebreak-phase11-screens
PYTHONPATH=backend .venv/bin/python -m pytest -q tests/test_product_api_scope.py tests/test_semantic_api.py tests/test_parallel_contract.py tests/test_examples.py
```

브라우저 검사는 frontend 잠금 버전의 Playwright·Chromium이 필요하다. 17개 상태를 두 해상도로 순회하고 6개 과제·10개 추가 검사를 실행한다. 디자인 평가·참여자 연구·탐지 성능 평가의 모집단은 따로 기록한다. [검사 원장](evidence/workspace/checks.json)
