# RuleBreak 공개 탐색 최적화 결과

공개 V2 분석 396회의 평균 시간은 **116.30 → 111.64ms**, P95는 **179.51 → 157.96ms**, 최대 RSS는 **43.77 → 42.91MiB**였다. 두 실행 모두 51,491개 상태에서 636,434회 전이를 시도했다. 확정 경고 238개, 원인 위치, 반례, 그래프 인증서와 중단 판정이 모두 일치했다. [전후 집계](../evidence/search-result/metrics.json) · [예측·채점행 전체 대조](../evidence/search-result/checks/predictions.json)

## 동일 예산의 실행 비용

2026-12-05 KST, macOS arm64, Python 3.11.18. 기준은 설명 단계의 커밋 `66ea8a6`을 다시 실행한 결과다. 전후 제품 Python 지문은 각각 `9ee4db5b8b2fe1e662383a9f0167cb3c7ed5ca0a96369c7d5857ccb3e779e3f5`와 `2e9830d2b4c1d6c9138ac8a98ccbcfd46a96a1e02457b4076bf3a7cd48e238e0`이다. 기존 공개 게임 8개와 공개 체스·체커 국면을 개발·검증 분할로 한정했다. V2는 각 입력을 새 worker에서 직렬 실행했다. 입력, 채점 계약, worker와 사전 인증 목록의 지문이 전후 일치했다. [기준 수집 기록](../evidence/search-result/before/crosswalk-dev/freeze.json) · [최종 수집 기록](../evidence/search-result/after/crosswalk-dev/freeze.json)

| 분석 | 횟수 | 평균 ms | 중앙값 ms | P95 ms | 최대 RSS MiB |
|---|---:|---:|---:|---:|---:|
| V2 전체 | 396 | 116.30 → 111.64 | 103.94 → 102.23 | 179.51 → 157.96 | 43.77 → 42.91 |
| A 규칙 단독 | 132 | 114.38 → 109.92 | 101.73 → 100.28 | 169.79 → 160.16 | 43.34 → 42.91 |
| B 설계 의도 | 132 | 109.73 → 106.07 | 101.03 → 100.26 | 158.13 → 132.31 | 42.41 → 41.89 |
| C 기준판 비교 | 132 | 124.79 → 118.92 | 111.92 → 108.62 | 183.08 → 161.14 | 43.77 → 42.88 |
| V1 역사 회귀 | 120 | 13.70 → 10.27 | 11.75 → 8.99 | 27.91 → 18.23 | 40.63 → 39.13 |

공통 예산은 12,000상태·3초, 깊이는 V2 24수와 V1 8수다. V2에는 전이 1,000,000회, worker 18초·512MiB 한도도 적용했다. V2 시간에는 제품 import, 파싱, 컴파일, 검색, 증거 작성과 결과 객체 변환이 들어간다. V1 시간은 컴파일부터 탐색까지이고, V1 RSS에는 역사 worker의 후속 수정 루틴이 포함된다. P95는 정렬한 표본의 ⌈0.95n⌉번째 값이다. 각 행의 최대 메모리는 독립 프로세스별 RSS 최고치 중 최댓값이다. [측정 worker](../../benchmarks/v2/worker.py) · [V1 worker](../../benchmarks/worker.py)

### 중복과 결함 발견 비용

아래 카운터는 별도 계측 실행에서 얻었다. V2에서는 계측된 실행의 **전체 결과 해시**를 원시 예측과 대조했다. V1에서는 방문 수와 모든 경고의 규칙·행동열을 대조했다. 중복률 분모는 공통 접두부에서 실제로 진행한 합법 후속 전이다. 거부 시도는 전이 비용에 포함한다. 표 안의 모든 카운터가 전후 동일했다. [계측기](../evidence/search-result/measure.py) · [행별 기록 예시](../evidence/search-result/after/crosswalk-dev/diagnostics.jsonl)

| 분석 | 방문 상태 합계 | 시도 전이 | 중복 / 합법 전이 | 최대 도달 깊이 | 시간 초과 | 상태 한도 도달 |
|---|---:|---:|---:|---:|---:|---:|
| V2 | 51,491 | 636,434 | 40,388 / 91,483 (44.15%) | 24 | 0/396 → 0/396 | 0/396 → 0/396 |
| V1 | 6,936 | 75,500 | 3,115 / 9,931 (31.37%) | 8 | 0/120 → 0/120 | 0/120 → 0/120 |

- V2에서 등록 표적 하나 이상의 증거를 보관한 87개 사례×모드는 첫 적중까지 전이 시도 **중앙값 36, P95 506, 최대 31,824회**였다. 모든 등록 표적에 적중한 86건에서는 마지막 필요 증거까지 중앙값 39회였다. 최초 확정 경고가 있는 122건의 중앙값은 46회였다. V1 표적 적중 33건은 중앙값 112회, P95 832회였다. 미탐은 이 비용 분모에서 제외하고 아래 재현율 분모에 포함했다. 보조 증인과 그래프 증명은 실제 보관 시점까지의 비용으로 셌다. [산식과 채점 연결](../evidence/search-result/summary.py)
- V2의 중단 사유는 전후 모두 도달 그래프 소진 281건, 깊이 한도 44건, 미행사 의무 9건, 판본 비대칭 분기 61건, 모든 의무의 반례 발견 1건이다. 한 실행의 최대 방문 상태는 V2 3,863개, V1 403개였다. V1의 완료는 깊이 8까지의 판정이다. [중단 사유별 집계](../evidence/search-result/metrics.json)

## 병목과 채택한 알고리즘

[탐색 백로그](SEARCH_BACKLOG.md)의 카탄·모노폴리 대체 증인 두 건은 [재현율 단계](RECALL_RESULT.md)에서 이미 회수됐다. [정밀도 단계](PRECISION_RESULT.md)의 주체·조건 바인딩, [설명 단계](EXPLANATION_RESULT.md)의 치환 원인과 최초 위반 시점을 보존 조건으로 삼았다. 상태 한도로 인한 공개 미탐이 없어서 정확 상태 BFS의 예산과 방문 순서를 유지했다.

1. **불변 상태의 구조 공유.** 처음 프로파일링한 규칙 단독 입력은 전이 46,241회에서 스냅숏을 126,796번 만들었다. 후속 상태는 공유 필드, 개별 플레이어 행, 보상, 기여 원장 중 실제 쓰기가 있는 부분을 새로 만든다. 같은 상태에서 여러 의무가 같은 주체의 값을 읽으면 명명된 뷰 하나를 재사용한다. 첫 시안에서 이 입력의 탐색 중앙값은 세 쌍 측정에서 512 → 439ms였다. [초기 프로파일](../evidence/search-result/checks/profile-before.log) · [시안 측정](../evidence/search-result/checks/first-trial.log)
2. **같은 출발 상태에서 행동 입력 재사용.** 각 판본 엔진이 직전에 검사한 불변 상태 객체와 주체의 스냅숏·식 입력·종료 판정 한 건을 보관한다. 행동별 인자, 가드, 효과, 의무와 모니터 갱신은 각 전이에서 평가한다. 거부도 동일한 사유와 사건 목록을 반환한다. BFS는 발견 순서의 기존 상태 배열을 커서로 순회하고, 목적지 조회 결과를 모니터와 그래프 간선에 함께 사용한다. 깊이·부모 증인·간선 라벨을 보존한다. [전이 엔진](../../backend/rulebreak/engine/transitions.py) · [의무 검사](../../backend/rulebreak/verify/semantic_checks.py) · [탐색기](../../backend/rulebreak/verify/semantic_v2.py)
3. **단발 실행과 빈 인자의 비용 제거.** 두 번째 시안의 V2 P95는 158.52ms였지만, V1 첫 측정의 평균은 13.70 → 14.49ms였다. 캐시를 사용하지 않는 실행은 이미 소유한 스냅숏을 커밋에 쓸 수 있고, 선언 인자와 실제 인자가 모두 비면 도메인 검사가 끝난다. 이 두 경로를 보완한 최종본으로 전 패널을 다시 수집했다. 형제 행동의 서로 다른 인자, 실패 후 재시도, 주체별 종료, 잘못된 입력의 거부 순서를 회귀에 추가했다. [중간 시안 비용](../evidence/search-result/checks/trial2-metrics.json) · [회귀 테스트](../../tests/test_engine.py)

## 탐지·원인·설명 보존

| 공개 계약 | 사례 정밀도 | 등록 표적 재현율 | 정상 오탐 |
|---|---:|---:|---:|
| V2 A | 27/34 | 27/87 | 0/45 |
| V2 B | 27/32 | 27/87 | 0/45 |
| V2 C | 32/70 | 32/87 | 0/45 |
| V1 | 33/34 | 33/80 | 0/40 |

시간·RSS 필드를 제외한 전후 예측 **516/516개**와 고정 채점행 **516/516개**가 타입을 구분한 JSON으로 일치했다. V2는 확정 238/238개가 입력 의무 위반이었다. 등록 원인 집합까지 정확히 맞힌 수는 A 2건, B 10건, C 32건으로 **44/86**을 유지했다. V2 증인 479개, 초기 상태 870개, 재생 프레임 2,341개, 그래프 판정 9개를 독립 실행으로 검산했다. 348개 최소 치환 집합이 모두 종점을 복원했고, 화면과 Markdown의 확정 발생 조건은 238/238개가 일치했다. [전체 예측 비교](../evidence/search-result/checks/predictions.json) · [원인·프레임 검산](../evidence/search-result/checks/explanations.json) · [화면과 보고서](../evidence/search-result/checks/frontend-render.json)

## 공개 일반화와 상태 병합 검산

| 개발 검사 | 범위와 결과 |
|---|---|
| 창고 지급 규칙 | 변수·행동·의무 이름, 선언 역순, 서명과 날인의 실제 순서, 시작 서명, 2~4명, 지급량, 추가 승인 단계를 포함한 11개 변형. 일반 정상·미승인 두 배 지급·긴급 승인 지급 × A/B/C에서 **99/99**. 결함은 3~5수에 33/33 검출했고 정상 및 허용 예외 66/66은 폐쇄까지 검증했다. 기준판 모드의 최소 치환 위치도 11/11 일치했다. [개발 모델](../evidence/search-result/generalization.py) · [검산 결과](../evidence/search-result/checks/generalization-after.json) |
| 이력·판본 상태가 필요한 규칙 | 별도 스칼라 계산으로 깊이 1~5의 행동열을 무병합 열거했다. 36회에서 접두부 47,280개와 실행별 고유 상태 합계 1,230개, 최초 증인의 행동·주체·값이 일치했다. 후보 물리 상태만으로 합치면 사라지는 결함 관측 40건을 정확 키가 모두 보존했다. [독립 열거기](../evidence/search-result/audit_search_merge.py) · [실행별 대조](../evidence/search-result/checks/unmerged-after.json) |
| 기존 게임의 이름·순서 변경 | 공개 카탄·모노폴리·스플렌더와 각 이름/선언 순서 변형을 깊이 5까지 독립 실행했다. 6회에서 경로 3,356개·시도 12,424회·고유 상태 합계 278개가 일치했다. 원래 불변식과 별도로 추가한 검사 의무의 위반 6/6을 검출했다. [무병합 검사](../evidence/search-result/audit_public_merge.py) · [게임별 결과](../evidence/search-result/checks/public-unmerged-after.json) |
| 캐시·원자성 | 다중 주체 종료와 공유·개별 자원, 인자 바인딩, 거부 후 형제 행동을 독립 스칼라 전이와 비교했다. 1,358회 중 허용 199회와 일곱 종류의 거부가 모두 일치했다. 이전·이후의 효과 사건까지 포함한 해시가 같다. [독립 전이](../evidence/search-result/audit_cache.py) · [결과](../evidence/search-result/checks/cache-after.json) |

두 판본의 전체 상태, 모든 주체의 보상·기여와 시간 의무 슬롯이 정확 키에 들어간다. 구조 공유는 불변 튜플의 저장 공간을 공유한다. 서로 다른 키 사이에 추상화나 병합 규칙을 추가하지 않았다. 독립 열거는 위 유한 모델과 깊이에 대한 검증이다.

### 큰 그래프에서의 반복 측정

공개 교차 개발 분할에서 기준선 전이 수가 가장 큰 입력을 모드마다 하나 골랐다. 전이 수가 같으면 ID순 첫 번째를 사용했다. 컴파일한 입력을 새 프로세스에서 분석해 전후 순서를 교대로 바꾼 네 쌍의 **탐색 시간 중앙값**은 A 981.45 → 697.81ms, B 672.58 → 444.88ms, C 790.84 → 620.54ms였다. 각 모드에서 전후 네 번의 전체 결과가 기준선과 일치했다. V1도 공개 120건의 입력별 실행 순서를 번갈아 비교했을 때 평균 18.41 → 17.58ms, 중앙값 14.99 → 14.02ms였다. 이 반복은 다른 로컬 회귀와 시간을 공유했으므로 위 표의 전체 패널 시간과 직접 합산할 수 없다. [모드별 반복](../evidence/search-result/checks/paired.jsonl) · [V1 반복](../evidence/search-result/checks/historical-paired.jsonl)

A의 같은 입력에서 최종 스냅숏 생성 호출은 **126,796 → 13,155회**로 줄었다. 3초 한도에서 프로파일러 자체가 중단을 일으킨 한 번은 시간 비교에서 제외했다. 함수 호출 수 확인에 한해 양쪽 프로파일의 시간 한도를 30초로 잡고, 한도 값 외에 실제 결과 전체가 일치하는지 확인했다. 위 시간·RSS 수치에는 프로파일러 또는 중복 계측을 사용하지 않았다. [중단된 프로파일](../evidence/search-result/checks/profile-timeout.log) · [전후 함수별 호출 수](../evidence/search-result/checks/profiles.log)

**4인 공동 배송 개발 게임.** 각 플레이어가 자신의 노선에 최대 8회 배송할 수 있다. 팀 배송 23회 후 처음 가능한 정산에서 보상 상한 1을 넘어 2가 지급된다. 24수 증인의 주체·노선·개인 상한·합계·지급액을 별도로 확인했다. 시간 외에는 공개 V2 예산을 사용했고, 0.25·0.5·1·3초를 각각 네 쌍씩 교차 실행했다. 다른 로컬 검사가 실행되던 측정에서 0.25·0.5초에는 전후 모두 0/4였다. 0.5초의 시도 전이 중앙값은 47,597 → 60,622회였다. 1초는 0/4 → 2/4, 3초는 4/4 → 4/4였다. 3초의 모든 성공 실행은 6,072개 상태와 117,020회 전이를 사용했다. 예산이 작은 경우 더 멀리 도달하면서 최대 RSS가 소폭 오르는 셀도 있었다. [개발 규칙·독립 증인 검사](../evidence/search-result/team_budget.py) · [모든 반복](../evidence/search-result/checks/team-budget.jsonl)

브라우저·Python 회귀를 마친 후 같은 32회를 다시 직렬 실행했다. 0.5초의 전이 중앙값은 80,767 → 96,450회였고, 1초에는 전후 모두 4/4에서 24수 결함을 찾았다. 3초 예산에서는 탐색 중앙값 **842.28 → 699.05ms**, 최대 RSS **42.11 → 41.78MiB**였다. 이 게임에서 반복해서 관측한 이득은 같은 증인을 더 적은 시간에 보관한 것이며, 1초에서의 추가 발견 수는 부하에 따라 달라졌다. [독립 실행한 동일 예산 반복](../evidence/search-result/checks/team-budget-serial.jsonl)

## 회귀와 남은 한계

- Python 전체 847/847, 고정 채점기 3/3, 핵심 분기 2,551/2,900 (87.97%), Ruff 검사·포맷과 mypy 통과. 고지 272개 일치. 기존 바인딩 양성·정상은 A/B 각각 8/8·8/8, 불변식 686개·배정 12,348개와 권한 왕복 회귀, 반례 타이밍과 보상쌍 최소화 검사도 다시 실행했다. [Python](../evidence/search-result/checks/python.log) · [분기](../evidence/search-result/checks/coverage.log) · [정적 검사](../evidence/search-result/checks/static.log) · [바인딩](../evidence/search-result/checks/binding.json) · [도메인](../evidence/search-result/checks/domain.json) · [권한](../evidence/search-result/checks/permission.json) · [반례](../evidence/search-result/checks/trace.json) · [보상쌍](../evidence/search-result/checks/reward.json)
- Studio 396개 패킷·479개 렌더, 프런트 단위 44/44, 폼 왕복 8/8, 외부 IP 통신을 차단한 Chromium 1280×800·1440×900에서 144/144 통과. ESLint·포맷·OpenAPI·TypeScript·Vite 검사도 통과했다. [Studio](../evidence/search-result/checks/studio-parity.json) · [단위·빌드](../evidence/search-result/checks/frontend-static.log) · [폼](../evidence/search-result/checks/frontend-forms.json) · [브라우저](../evidence/search-result/checks/chromium.log.gz)
- 공개 등록 표적의 재현율은 여전히 A/B 각각 27/87, C 32/87이다. 정확한 등록 원인을 모두 찾지 못한 적중 사례×모드는 42건이다. V2 깊이 경계 44건과 판본 비대칭 분기 61건에서 결과 해석은 기존의 부분 탐색 범위를 따른다. 다음 과제는 이들 중 실행 가능한 추가 증인과 의무 자체가 없는 경우를 구분하는 것이다.
- 새 규칙은 모두 개발용이다. 동일 시간 예산의 발견 여부는 CPU 부하에 영향을 받으며, 메모리는 운영체제·할당자의 프로세스 최고 RSS다. 공개 게임에서의 동등성과 유한 깊이 무병합 검산을 미사용 게임 전체의 성능으로 외삽할 수 없다. 봉인된 최종 세트의 열람·평가와 제출물 생성은 이번 작업 범위에서 제외했다.

## 재현

저장소 루트에서 설치된 Python 3.11 환경을 사용한다. 아래 명령은 결과를 새 임시 디렉터리에 쓴다. `summary.py`는 기본적으로 스크립트 옆의 `before/`와 `after/`를 읽는다. 아래 예는 새 측정 디렉터리를 인자로 넘겨 같은 집계를 만든다.

```sh
out=$(mktemp -d)
git archive 66ea8a6 backend/rulebreak | tar -x -C "$out"
suite=docs/evidence/search-result
for side in before after; do
  rev=()
  src=backend
  if [ "$side" = before ]; then rev=(--revision 66ea8a6); src="$out/backend"; fi
  for split in dev validation; do
    for panel in v1 crosswalk v2; do
      .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" collect --jobs 1 "${rev[@]}" --out "$out/$side"
      if [ "$panel" != v1 ]; then
        .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" grade --out "$out/$side"
      fi
      folder="$out/$side/$panel-$split"
      .venv/bin/python "$suite/measure.py" diagnose "$folder" "$src" > "$folder/diagnostics.jsonl"
    done
  done
done
.venv/bin/python "$suite/summary.py" "$out"
.venv/bin/python "$suite/compare_semantics.py" "$out/before" "$out/after"
.venv/bin/python "$suite/measure.py" paired "$out/before/crosswalk-dev" "$out/backend" backend
.venv/bin/python "$suite/historical_pair.py" "$out/backend" backend
.venv/bin/python "$suite/team_budget.py" "$out/backend" backend
.venv/bin/python "$suite/generalization.py"
for audit in audit_search_merge audit_public_merge audit_cache; do
  PYTHONHASHSEED=0 PYTHONPATH=backend .venv/bin/python "$suite/$audit.py"
done
```
