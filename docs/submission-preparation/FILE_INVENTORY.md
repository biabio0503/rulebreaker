# 추적 파일 감사

정리 전 `74fdb46`에서 추적한 4,669개 Git blob 경로의 논리적 크기는 62,293,976바이트다. 각 경로에 주 역할 하나를 부여했다. 예를 들어 행사 채점 출력은 원시 결과, 행사 모델은 행사 평가에 포함된다. Git 공용 객체 DB, 인덱스 및 로컬 개발 도구는 이 크기에서 제외한다. [전체 경로·크기·Git 해시](files-before.tsv.gz)

|주 역할|파일|바이트|
|---|---:|---:|
|개발 관리 문서|10|193,153|
|공식 보드게임 평가|267|1,562,237|
|과거 기능 구현·재현|28|224,221|
|기각 구현·대조|3|2,749|
|기술·검증 문서|11|58,668|
|독립 오라클·채점기|33|1,100,022|
|빌드·설치·검사 도구|39|542,600|
|사용자 문서|3|33,452|
|사용자 예제|9|17,485|
|생성 API 계약|2|290,390|
|엔진·저장·워커|60|424,417|
|역사적 실험|1,008|14,695,112|
|외부 출처·권리 고지|373|4,954,267|
|원시 예측·채점·로그|2,383|35,736,024|
|자동 추론·합성 평가|34|136,378|
|제품 API·CLI|17|93,794|
|제품 회귀 테스트|135|768,620|
|추가 계약 평가 E2|4|6,486|
|프런트엔드|66|418,694|
|행사 평가|184|1,035,207|
|추적 캐시·설치물 등 확인된 정리 대상|0|0|

## 중복과 대형 파일

동일 blob을 공유하는 176그룹에 699경로가 있다. 각 그룹의 첫 사본 이후 용량 합계는 2,320,521바이트다. 경로와 동결 시점이 재현 입력의 일부이므로 크기만으로 제거하지 않았다. 전체 목록은 위 TSV에서 blob으로 묶어 확인할 수 있다.

|사본 수|사본당 바이트|중복 경로 예시|
|---:|---:|---|
|33|7,455|`docs/evidence/c-deadline/base-official/v2-dev/summary.json` → `docs/evidence/c-deadline/fix-official/v2-dev/summary.json`|
|26|7,314|`docs/evidence/c-deadline/base-official/v2-validation/summary.json` → `docs/evidence/c-deadline/fix-official/v2-validation/summary.json`|
|20|8,475|`docs/evidence/c-deadline/base-official/crosswalk-dev/summary.json` → `docs/evidence/c-deadline/fix-official/crosswalk-dev/summary.json`|
|21|7,642|`docs/evidence/c-deadline/base-official/crosswalk-validation/summary.json` → `docs/evidence/c-deadline/fix-official/crosswalk-validation/summary.json`|
|17|7,623|`docs/evidence/c-deadline/base-official/crosswalk-final/summary.json` → `docs/evidence/c-deadline/fix-official/crosswalk-final/summary.json`|
|5|22,499|`docs/optimization/2026-12-05/experiments/SYM-02/quality/archived-receipts.json` → `docs/optimization/2026-12-05/integration/phase1-3/before-optimization/receipts.json`|

|가장 큰 파일|바이트|용도|
|---|---:|---|
|`LICENSES/tools/chrome-headless-shell-156.0.8078.4.txt`|2,151,339|Chromium 원문 고지|
|`benchmarks/v2/results/structured-integrated-7e1d7d3/capture.tar.gz`|777,164|판본별 원시 수집 또는 채점·집계|
|`docs/optimization/2026-12-05/phase9-event-benchmark/metrics.json`|624,169|판본별 원시 수집 또는 채점·집계|
|`docs/optimization/2026-12-05/phase8/public-first/metrics.json`|457,317|판본별 원시 수집 또는 채점·집계|
|`docs/optimization/2026-12-05/phase7/e0-repeat-metrics.json`|457,251|판본별 원시 수집 또는 채점·집계|

## 제출 브랜치 재계산

새로 추가한 자료는 문서·감사 목록·측정 증거다. 최종 트리 전체는 아래 명령으로 재계산한다. TSV는 자기 자신을 포함하기 전 고정 입력을 열거한다. 각 파일의 보존 이유와 비추적 자료 경계는 [정리 기록](CLEANUP_REPORT.md)에 있다.

```sh
git ls-tree -rl HEAD | awk '$2 == "blob" {n++; bytes += $4} END {print n, bytes}'
```

## 정리 후 역할별 집계

최종 추적 파일 **4,712개, 63,765,579바이트**. 신규 파일은 사용자·기술 문서, 재현 도구 및 실행 증거다. 같은 기준으로 측정한 논리 크기다.

|역할|파일|바이트|
|---|---:|---:|
|개발 관리 문서|10|195,430|
|공개 재현 입력·도구|6|35,615|
|공식 보드게임 평가|267|1,562,237|
|과거 기능 구현·재현|28|224,221|
|기각 구현·대조|3|2,749|
|기술·검증 문서|20|101,730|
|독립 오라클·채점기|33|1,100,022|
|빌드·설치·검사 도구|39|542,724|
|사용자 문서|7|43,291|
|사용자 예제|9|17,485|
|생성 API 계약|2|290,390|
|엔진·저장·워커|60|424,417|
|역사적 실험|1,008|14,697,193|
|외부 출처·권리 고지|373|4,954,802|
|원시 예측·채점·로그|2,383|35,736,120|
|자동 추론·합성 평가|34|136,378|
|제출 감사 원장·실행 증거|24|1,377,974|
|제품 API·CLI|17|93,794|
|제품 회귀 테스트|135|768,620|
|추가 계약 평가 E2|4|6,486|
|프런트엔드|66|418,694|
|행사 평가|184|1,035,207|
