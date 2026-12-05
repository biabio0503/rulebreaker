# Phase 2 통합 보고서

브랜치는 `feature/phase2-action-symmetry`, 작업 트리는 `rulebreaker-action-symmetry`다. 고정한 제품은 `89bdb6583eabb1c7b650488c9ab28e8d16632b48`이고 기준점은 `66bf2c8c2a54f101378dbff5e91e674c2dc3b609`다. 기준점은 합성 가족 동결 `48b28c4`에 평가 계약·8단계 계획과 개발 헌장을 더한 Phase 0 완료 커밋이다. 기준 제품 `ceb8405`와 A/B 기준선 보고서 `958d1fe`는 그 선조다. 최종 개발과 E0·E1 비교에서 Phase 1 원인 모듈은 Phase 0 구현 그대로다.

초기에 당시 작업 트리의 HEAD `d4e9275`에서 분리한 실험 브랜치에서 접두사 후보 `5d788ef`와 AST 대조 `3b9230a`를 실행했다. 그 실험 트리에서 Phase 1 중간 커밋을 병합하려던 시도는 충돌 후 취소했다. 사용자의 병렬 개발 지시에 맞춰 Phase 0에서 전용 트리를 새로 만들고 2단계 변경만 옮겼다. 초기 실험 결과는 개발 근거로 보관했다. 전용 브랜치 이력은 `2a112ac`(분리) → `40f419b`(역할 대응) → `89bdb65`(검색·재생·Studio) → `630fed5`(동결 기록) 순이다. Phase 1·3 브랜치를 이 브랜치의 부모로 사용하지 않았다. 공통 계획·실험 대장과 공식 평가 파일의 변경은 없다.

## 제품 경계

| 경로 | 변경 이유와 통합 인터페이스 |
|---|---|
| `backend/rulebreak/verify/symmetry.py` | 모델에서 행동 가족과 형제 다수 가정을 유도한다. `symmetry_families(compiled)`는 행동 ID 묶음을 반환한다. `hypotheses`는 출력 ID의 충돌을 피하고 기존 `SemanticProperty`로 표현할 수 있는 가정만 생성한다. 평가용 대조 전략은 파이썬 실험 인자다. |
| `backend/rulebreak/verify/symmetry_observation.py` | 동일한 도달 보드와 행위자에서 피검 행동과 대응 형제를 실제 실행한다. `observe(step, peer_step)`는 커밋된 상태·허용·거부 및 대응 역할의 전 값을 대조한다. 상태 이력에 의존하는 모니터 슬롯을 추가하지 않는다. |
| `backend/rulebreak/verify/semantic_types.py` | 선택 입력 `symmetry_inference`의 기본값은 false다. 출력의 선택 필드 `symmetry`에 추정 속성·검사 횟수·완료 여부·사유를 담는다. 기존 요청과 비활성 결과는 이전 형태를 유지한다. |
| `backend/rulebreak/verify/semantic_v2.py` | 원래 BFS에서 실제 Step과 도달 경로를 전달하는 접점, 공유 마감·전이·증거 예산, 조사·재생의 전략 일치 및 v1 패킷 호환을 구현한다. 독립 원인·이력 탐색이 있는 기존 기계는 그대로 사용한다. |
| `frontend/src/screens/SemanticPanel.tsx`, `frontend/src/components/explanation/{AnalysisResults.tsx,labels.ts}` | 규칙 검증 V2에서 ‘유사 행동의 가드·효과 차이 검사’를 켠다. 구조적 후보 수와 전건 검사 횟수는 도달해 재생된 위험과 따로 표시한다. `frontend/src/api/{contracts.d.ts,schemas.json}`은 OpenAPI 생성물이다. |
| `tests/test_action_symmetry.py`, `frontend/tests/e2e/action-symmetry.spec.ts` | 거부/허용 양방향, 이력 모니터, 자원 제한, 원자적 거부, 관측 시점, 일반 API 두 판본·영수증과 Studio 재생을 확인한다. 독립 평가 자료와 실험 로그는 이 보고서의 디렉터리에 둔다. |

## 다른 단계와 결합할 때

1. Phase 1과 `semantic_v2.py`의 증인 부착·과거 영수증 처리 부근이 겹칠 수 있다. Phase 2가 이미 재생한 추정 증인에만 전용 경로를 적용하고, 기존 명시 의무의 `direct_causes`, 위치, 최초 시점·대안 증인은 채택한 Phase 1 구현을 사용한다. 추정에서 출력한 위치는 가정하의 의심 규칙이며 개입을 검산한 최소 원인이라는 보장은 없다. Phase 1에서 허용된 별도 국소 개입 모듈을 그대로 연결할 수 있다.
2. Phase 3은 구조적 후보 목록을 `result.symmetry.candidates`에서 읽을 수 있다. `observations[id]`는 표현식을 검사한 횟수다. 역할 대응까지 검산한 짝의 수 또는 계약 적용 범위의 분모로 사용하려면 고유 기회를 별도로 기록해야 한다.
3. `SemanticRequest`와 결과 스키마·Studio 소비자가 양쪽에서 변경되면 선택 필드를 함께 유지한 뒤 API 생성물을 한 번 재생성한다. 증인의 `condition.kind/action`, `observed.peer_action`, `peer_param.<이름>`, 허용·거부 사유 및 전이의 `field/peer_field/before`는 영수증 재생의 일부다. 같은 행위자·같은 초기 상태에서 원래 경로의 마지막 수 대신 형제 수를 시도하면 기대값을 검산할 수 있다.
4. 명시 의무가 있는 탐색은 원래의 상태와 모니터 결합 키를 보존한다. 명시 증거·그래프 처리가 끝나면 잔여 시간/전이/증거 한도 안에서 도달한 보드별로 한 번만 추론한다. 명시 의무가 일찍 충족되거나 예산이 소진된 경우 추론 범위는 부분일 수 있다. 다른 의무가 없는 실행은 이미 계산한 전이를 BFS 중 검사한다. 두 경우 모두 모든 추정 속성이 탐색을 공유한다.
5. 최종 통합 판본에서는 세션을 단독 실행할 수 있을 때 같은 호스트·예산·순서로 E0과 E1의 on/off 비용을 재측정한다. 3회 이상 짝비교하기 전에 지연·메모리 개선을 단정하지 않는다. 각 단계에서 보존한 확정 경고·정확 원인·원래 영수증과 새 위험의 독립 재생을 같은 후보에서 다시 대조한다. 새 봉인 세트와 E2 계약은 각 단계의 별도 절차를 적용한다.

외부 패키지나 알고리즘 코드를 가져오지 않았다. 가족 비교, 자원 한도 처리와 평가는 기존 저장소의 DSL, 탐색기, 독립 Reference와 설치된 의존성을 사용한다. 검증은 같은 호스트의 분리된 프로세스와 역할을 사용했다. 별도 기관의 블라인드 검증과 실제 게임 전반에 대한 성능은 미측정이다.
