# 이전 제출의 평가와 복구

제출 브랜치 `submission/c-state-final`의 커밋 `f8d8d4ed4697beb0943f9d72ed0e8463327dcaca`가 변경 직전의 복구 지점이다. 모든 이전 경로와 실행 명령은 이 커밋에 고정돼 있다. 기존 프로젝트와 병행해 옛 제출을 검사할 때는 별도의 깨끗한 디렉터리를 사용한다.

```sh
git worktree add --detach ../rulebreak-historical f8d8d4ed4697beb0943f9d72ed0e8463327dcaca
```

당시 평가 계약의 원문과 지문은 [보존 계약](pre-ab/BENCHMARK_V2.md)에 있다. 이전 측정은 `docs/evidence/`, 날짜 폴더 밖의 `docs/optimization/`, 과거 `benchmarks/**/results/` 및 `benchmarks/reports/`에서 원래의 커밋과 함께 보관한다. 예전 화면·스크립트·명령은 당시 제출을 재현하는 자료다. 현행 평가의 진입점은 [A/B 기준선](../optimization/2026-12-05/BASELINE.md)이다.

2026-12-05의 A/B 개발 기준선 이후 결과는 [실험 인덱스](../optimization/2026-12-05/EXPERIMENT_INDEX.md)와 [제출 자료 안내](../submission-preparation/DOCUMENTATION_POLICY.md)에서 찾을 수 있다.
