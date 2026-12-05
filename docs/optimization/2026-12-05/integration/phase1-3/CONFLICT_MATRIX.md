# 파일별 충돌 조사

공통점 66bf2c8에서 각 채택 보고 HEAD까지의 전체 변경 목록이다. 직접 충돌은 실제 순차 병합 결과다.

|파일|Phase|목적|인터페이스|Git 충돌|의미 충돌 또는 처리|
|---|---|---|---|---|---|
|`EVALUATION.md`|1,3|명세·사용법·개발 및 채택 이력|문서|발생|각 단계의 역사 보존, 현재 상태 링크 추가|
|`PLAN.md`|1|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`PROGRESS.md`|1,3|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`README.md`|3|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`REFERENCES.md`|1|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`SPEC.md`|1|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`backend/rulebreak/api/detection_result.py`|3|API 또는 파일 입력·결과 전달|공개|없음|과거 패킷, 원인 조회·위험·커버리지 선택 출력 확인|
|`backend/rulebreak/api/semantic.py`|1|API 또는 파일 입력·결과 전달|공개|없음|과거 패킷, 원인 조회·위험·커버리지 선택 출력 확인|
|`backend/rulebreak/dsl/expressions.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/engine/transitions.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/graph/contract_coverage.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/graph/dependencies.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/verify/__main__.py`|3|API 또는 파일 입력·결과 전달|공개|없음|과거 패킷, 원인 조회·위험·커버리지 선택 출력 확인|
|`backend/rulebreak/verify/cause_analysis.py`|1|증인별 원인 후보 및 보호 개입|엔진|없음|기존 명시 의무, 재생한 추정 후보와 최소 집합 구분|
|`backend/rulebreak/verify/cause_catalogue.py`|1|증인별 원인 후보 및 보호 개입|엔진|없음|기존 명시 의무, 재생한 추정 후보와 최소 집합 구분|
|`backend/rulebreak/verify/cause_preservation.py`|1|증인별 원인 후보 및 보호 개입|엔진|없음|기존 명시 의무, 재생한 추정 후보와 최소 집합 구분|
|`backend/rulebreak/verify/cause_slice.py`|1|증인별 원인 후보 및 보호 개입|엔진|없음|기존 명시 의무, 재생한 추정 후보와 최소 집합 구분|
|`backend/rulebreak/verify/cause_types.py`|1|증인별 원인 후보 및 보호 개입|엔진|없음|기존 명시 의무, 재생한 추정 후보와 최소 집합 구분|
|`backend/rulebreak/verify/contract_coverage.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/verify/coverage_monitor.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/verify/coverage_types.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/verify/semantic_causes.py`|1|증인별 원인 후보 및 보호 개입|엔진|없음|기존 명시 의무, 재생한 추정 후보와 최소 집합 구분|
|`backend/rulebreak/verify/semantic_checks.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`backend/rulebreak/verify/semantic_types.py`|2,3|요청/결과 자료형|공개|없음|기본 off와 선택 필드 양립|
|`backend/rulebreak/verify/semantic_v2.py`|1,2,3|결합 상태 탐색·최초 반례·재생·적용 집계|엔진|발생|추정 증거/과거 영수증 분리, B의 실측 관측기만 집계|
|`backend/rulebreak/verify/symmetry.py`|2|행동 가족 가설과 도달 보드에서 형제 실행|엔진|없음|형제 관측과 계약의 의미론/모니터 슬롯 분리|
|`backend/rulebreak/verify/symmetry_observation.py`|2|행동 가족 가설과 도달 보드에서 형제 실행|엔진|없음|형제 관측과 계약의 의미론/모니터 슬롯 분리|
|`backend/rulebreak/verify/witness_timing.py`|3|표현식, 의존성 또는 실측 계약 적용 정보|엔진|없음|원자적 쓰기와 실행 전후·단락 의미 보존, replay 제외|
|`docs/analysis-api.md`|1|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`docs/optimization/2026-12-05/DECISION_LOG.md`|1|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`docs/optimization/2026-12-05/EXPERIMENT_INDEX.md`|1,3|명세·사용법·개발 및 채택 이력|문서|발생|각 단계의 역사 보존, 현재 상태 링크 추가|
|`docs/optimization/2026-12-05/PERFORMANCE_HISTORY.md`|1|명세·사용법·개발 및 채택 이력|문서|없음|각 단계의 역사 보존, 현재 상태 링크 추가|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/DEVELOPMENT.md`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/INTEGRATION.md`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/PROTOCOL.md`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/RESULTS.md`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/crosswalk-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/crosswalk-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/crosswalk-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/crosswalk-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/v2-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/boundary-dev/v2-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/candidate_worker.py`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/compare_causes.py`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/candidate-1/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/candidate-1/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/candidate-2/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/candidate-2/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/previous-1/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/previous-1/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/previous-2/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/cost-dev/previous-2/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-final/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-final/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-final/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-final/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-validation/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-validation/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-validation/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/crosswalk-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/studio-parity.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-archive-validation/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-archive-validation/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-archive-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-dev/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-dev/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-final/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-final/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-final/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-first-final/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-first-final/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-first-final/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-validation/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-validation/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v1-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-validation/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-validation/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-validation/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/final-public/v2-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/crosswalk-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/crosswalk-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/crosswalk-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/crosswalk-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/v2-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/identity-dev/v2-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/independent.py`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/measure.py`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/oracle-results.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-final/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-final/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-final/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-final/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-validation/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-validation/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-validation/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/crosswalk-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-archive-validation/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-archive-validation/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-archive-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-dev/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-dev/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-final/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-final/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-final/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-first-final/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-first-final/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-first-final/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-validation/cases.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-validation/evidence.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v1-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-validation/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-validation/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-validation/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/previous-public/v2-validation/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/crosswalk-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/crosswalk-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/crosswalk-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/crosswalk-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/v2-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/ranked-dev/v2-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/run-dev.sh`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/crosswalk-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/crosswalk-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/crosswalk-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/crosswalk-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/v2-dev/freeze.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/v2-dev/raw.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/v2-dev/rows.json.gz`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/CAUSE-01/slice-dev/v2-dev/summary.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/PHASE_3_INTEGRATION.md`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/PROTOCOL.md`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/RESULTS.md`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/browser.config.ts`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/cases.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/check_frozen_panel.py`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/compare_official.py`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/crosswalk-dev/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/crosswalk-dev/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/crosswalk-dev/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/crosswalk-dev/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/v2-dev/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/v2-dev/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/v2-dev/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/development/v2-dev/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/evaluate.py`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/evidence.sha256`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/frozen-panel.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/log-digests.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/boundaries-final.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/boundaries-first.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/boundaries-second.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/browser-offline.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/browser.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/core-coverage.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/development.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/explanation-audit.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/focused.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/frontend-suite.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/licenses.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/mypy.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/official-metrics.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/official.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/offline-api-final.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/offline-api.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/package-build-final.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/package-build.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/package-notices-final.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/package-notices.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/packet-parity.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/paired-cost.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/product-tree-audit.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/python-suite.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/ruff-check.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/ruff-final.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/schema-check.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/scorer.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/logs/studio-render.log`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/explanations.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/explanations.jsonl.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/form-roundtrip.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/frozen-panel.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/official.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/paired-cost.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/panel-final.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/panel-first.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/panel-product.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/preservation.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/metrics/studio-render.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/model.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-dev/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-dev/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-dev/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-dev/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-final/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-final/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-final/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-final/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-validation/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-validation/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-validation/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/crosswalk-validation/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/studio-parity.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-archive-validation/cases.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-archive-validation/evidence.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-archive-validation/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-dev/cases.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-dev/evidence.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-dev/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-final/cases.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-final/evidence.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-final/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-first-final/cases.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-first-final/evidence.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-first-final/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-validation/cases.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-validation/evidence.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v1-validation/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-dev/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-dev/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-dev/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-dev/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-validation/freeze.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-validation/raw.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-validation/rows.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/official/v2-validation/summary.json`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/paired_cost.py`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/panel-final.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/panel-first.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/panel-product.json.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/protocol.sha256`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/COVERAGE-03/studio.jsonl.gz`|3|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/E1_RESULTS.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/FREEZE.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/PHASE2_INTEGRATION.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/PROTOCOL.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/QUALITY.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/RESULTS.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/PROTOCOL.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/RUN.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/archive.sha256`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/evaluator.tar.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/manifest.sha256`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-ast.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-ast.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-dependency.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-dependency.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-off.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-off.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-prefix.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-3b9230a-prefix.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-40f419b-ast.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-40f419b-ast.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-40f419b-dependency.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-40f419b-dependency.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-40f419b-prefix.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-40f419b-prefix.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-89bdb65-dependency.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-89bdb65-dependency.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-89bdb65-off.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-89bdb65-off.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-baseline-off-path-redacted.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-baseline-off-path-redacted.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-baseline-utf8.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-baseline-utf8.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-prefix.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/dev-prefix.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/failed-baseline-provenance.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/test-89bdb65-dependency.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/test-89bdb65-off.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/test-958d1fe-off.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/raw/test-aggregate.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/controls/scorer.sha256`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture-checks.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-dev/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-dev/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-dev/rows.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-dev/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-final/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-final/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-final/rows.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-final/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-validation/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-validation/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-validation/rows.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/crosswalk-validation/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-archive-validation/cases.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-archive-validation/evidence.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-archive-validation/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-dev/cases.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-dev/evidence.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-dev/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-final/cases.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-final/evidence.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-final/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-first-final/cases.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-first-final/evidence.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-first-final/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-validation/cases.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-validation/evidence.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v1-validation/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-dev/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-dev/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-dev/rows.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-dev/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-validation/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-validation/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-validation/rows.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/capture/v2-validation/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/e0-summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/explanations.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/explanations.jsonl.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/logs/official.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/logs/row-preservation.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/logs/strict-byte-comparison.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/metrics.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/preservation.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/preservation.jsonl.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/preservation.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/receipts.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/run.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e0/summarize-checks.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/E1-PROTOCOL.md`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-dev/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-dev/grades.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-dev/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-dev/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-validation/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-validation/grades.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-validation/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/candidate-validation/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/collect_e1.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/evaluator.sha256`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/grade_e1.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/graph_e1.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/prefix-dev/freeze.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/prefix-dev/grades.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/prefix-dev/raw.json.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/prefix-dev/summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/e1/test_e1_score.py`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/archived-receipts.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/archived-receipts.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/core-coverage.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/final-checks.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/form-roundtrip.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/independent-checks.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/legacy-cli.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/lint.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/live-api-loopback.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/package-notices.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/packages-checks.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/playwright-loopback.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/pytest.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/quality-checks.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/quality-summary.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/receipts-checks.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/smoke-checks.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/studio-parity.json`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/studio-render.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/symmetry-browser.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/vitest.log.gz`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/whole-tree-format.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/experiments/SYM-02/quality/whole-tree-lint.log`|2|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/boundary-dev.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/browser-full.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/consumer-source-e578ff3.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/cost-dev.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/coverage.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/final-browser-cause.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/final-offline-install.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/final-package.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/final-public.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/final-source.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/fixed-coverage.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/fixed-tests.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/frontend.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/identity-dev.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/offline-api-sandbox.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/offline-api.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/offline-install.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/package-offline-rerun.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/package.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/pre-regression.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/preflight-cause-api.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/preflight-cause-browser-local.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/preflight-cause-browser.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/preflight-receipts.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/previous-public.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/ranked-dev.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/regression.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/slice-dev.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/studio-parity.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/synthetic-final.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/synthetic-first.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/synthetic-previous.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/logs/CAUSE-01/synthetic-revised.log`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/artifacts.sha256`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/baseline-dev.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/boundary-dev.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/cost-dev.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/final-official.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/final-paired.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/final-vs-previous.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/identity-dev.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/previous-public.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/ranked-dev.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/slice-dev.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/studio-render.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/synthetic-before.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/synthetic-final.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/synthetic-first.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/synthetic-interventions-first.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/synthetic-previous.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`docs/optimization/2026-12-05/metrics/CAUSE-01/synthetic-revised.json`|1|단계별 원시 자료·평가기 또는 실행 기록|평가 파일|없음|원래 경로·바이트 유지|
|`frontend/src/api/contracts.d.ts`|1,2,3|OpenAPI 타입 및 스키마|공개|발생|백엔드 병합 후 생성기로 재생성|
|`frontend/src/api/schemas.json`|1,2,3|OpenAPI 타입 및 스키마|공개|발생|백엔드 병합 후 생성기로 재생성|
|`frontend/src/components/explanation/AnalysisResults.tsx`|1,2,3|화면·근거·내보내기|UI|발생|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/components/explanation/CauseDetails.tsx`|1|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/components/explanation/ContractCoverage.tsx`|3|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/components/explanation/coverage.ts`|3|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/components/explanation/labels.ts`|2|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/components/explanation/report.ts`|1,3|화면·근거·내보내기|UI|발생|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/screens/BoardPanel.tsx`|3|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/screens/SemanticPanel.tsx`|1,2|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/src/screens/Studio.tsx`|1|화면·근거·내보내기|UI|없음|원인 상세, 대칭성 요약과 명시 커버리지 동시 표시|
|`frontend/tests/e2e/action-symmetry.spec.ts`|2|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`frontend/tests/e2e/explanation/cause-analysis.spec.ts`|1|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`frontend/tests/e2e/intent-document.spec.ts`|3|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`frontend/tests/unit/explanation/coverage.test.tsx`|3|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_action_symmetry.py`|2|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_cause_api.py`|1|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_cause_intervention_cases.py`|1|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_cause_intervention_controls.py`|1|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_contract_coverage_boundaries.py`|3|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_contract_coverage_cli.py`|3|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_contract_monitor.py`|3|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_contract_static.py`|3|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
|`tests/test_witness_attribution.py`|1|합성/사용자 경로 검산|시험|없음|원래 단정 보존, 결합 회귀 추가|
