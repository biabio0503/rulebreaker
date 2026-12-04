# RuleBreak 최종 제출 평가

2026-12-05 KST. 오프라인 규칙 디버깅 IDE의 제출 제품을 `a4ac8d7f28d00566e03443802a9d51fb36c392ad`의 실행 코드로 고정했다. 기준은 `7933f678b9b75b0b49206fc96c5e39eee54fa166`이다. 핵심 기능 **20/20**, 오프라인 Chromium **144/144**를 통과했다. 공개 V2에서 **확정 반례 300/300**이 독립 재생됐고 **발생 조건 설명 300/300**이 화면과 Markdown에 정확히 표시됐다. **사전 성능 게이트는 미달**이다. 신규 게임 자료를 열지 않았으며 게임별·결함 유형별·난이도별 일반화 성능은 모두 **미측정**이다. [공개 지표·개선 폭·층별 결과](FINAL_PUBLIC_RESULTS.md) · [독립 검토](../evidence/final-evaluation/INDEPENDENT_REVIEW.md)

## 공개 주평가

V1은 10게임 150건이다. V2는 같은 게임을 세 모드로 검사하는 교차 패널과 공개 체스·체커 국면을 포함해 모드마다 162건이다. 이와 별도로 V1 교체 전 회귀 32건도 재실행했다. 제품 두 판본에서 각각 V1 182회와 V2 486회, 총 1,336개 예측을 수집했다. 양쪽 개발·검증 각 516개 예측과 채점행은 시간·RSS를 제외하고 각각 기존 동결 기록과 일치했다. [기준 대조](../evidence/final-evaluation/baseline-repeat.json) · [최종 대조](../evidence/final-evaluation/final-repeat.json)

| 모드 | 표적 적중 경고 정밀도 | 사례 정밀도 | 결함 재현율 | F1 기준 → 최종 | 원인 식별 / 전체 결함 | 정상 오탐 |
|---|---:|---:|---:|---:|---:|---:|
| V1 규칙 단독 | 39/52 | 34/38 | 34/100 | 47.83 → 49.28% | 2/100 | 0/50 |
| V2 A 규칙 단독 | 32/48 | 28/39 | 28/107 | 37.24 → 38.36% | 2/107 | 0/55 |
| V2 B 설계 의도 | 32/40 | 28/35 | 28/107 | 39.44 → 39.44% | 10/107 | 0/55 |
| V2 C 정상 판본 | 52/212 | 38/86 | 38/107 | 38.54 → 39.38% | 33/107 | 0/55 |

V2에서 각 경고가 주장한 의무 위반은 300/300건 성립했지만, 등록 표적에 귀속된 경고는 116/300건이었다. 확정 외 관측까지 포함하면 증인 **698/698**, 양쪽 전후 프레임 **3,308/3,308**, 그래프 판정 **10/10**이 독립 실행과 일치했다. 탐지 성공 사례×모드 중 정확한 등록 원인 집합을 지목한 경우는 **45/94**였다. 화면 설명의 기준값은 같은 검사기로 7933f67을 다시 렌더링한 **237/297(79.80%)**였다. 증가 폭은 **20.20%p**다. [개발·검증 재생](../evidence/final-evaluation/final-explanations.json) · [기존 최종 회귀 재생](../evidence/final-evaluation/final-legacy-explanations.json)

## 어떤 개선이 효과를 냈는가

| 단계 | 변경과 검증된 효과 |
|---|---|
| 기준·실패 분석 | 공개 개발·검증 V2 기준선에서 등록 표적에 맞지 않은 경고 131건 모두 입력 의무는 실제로 위반했다. 81건은 증인의 종점에서 표적이 재현되지 않았고, 50건은 종점에서 표적이 성립해도 고정 귀속 조건을 충족하지 못했다. [기준선](BASELINE.md) · [실패 분석](FAILURE_ANALYSIS.md) |
| 정밀도 | 주체·행동 인자 바인딩 및 판본 간 관측의 근거를 바로잡았다. 바인딩 경계 합성 실험에서 A/B 각각 양성 8건·정상 8건을 모두 맞혔다. 그 단계에서는 기존 공개 표적 경고·사례 정밀도가 그대로였다. [정밀도 결과](PRECISION_RESULT.md) |
| 재현율 | 카탄 복수 필드 불변식의 5수 증인으로 V1·V2 A가 한 사례씩, 모노폴리의 18수 권한 왕복으로 V2 C가 한 사례를 추가했다. B의 공개 성능은 그대로였다. [재현율 결과](RECALL_RESULT.md) |
| 설명·원인 | 실제 최초 위반과 종점, 주체와 피연산값을 함께 표시하고 후보 규칙을 정상 판본과 치환해 차이를 해소하는지 검사했다. 전체 공개 C의 등록 원인 식별은 22/107 → 33/107이었다. [설명 결과](EXPLANATION_RESULT.md) |
| 탐색 | 불변 상태를 공유하고 같은 출발 상태의 전이 입력을 재사용했다. 직전 제품과의 개발·검증 비교에서 51,491개 상태와 636,434회 전이 및 예측 내용이 같았고 V2 P95는 179.51 → 157.96ms였다. 이번 기준 대비 개발·검증 P95도 A/B/C 모두 감소했다. 과거 공개 회귀가 포함된 전체 주평가에서는 세 모드 P95가 모두 증가했고 C 최대 RSS는 43.83 → 57.17MiB였다. 과거 회귀 추가 수집에는 동시 테스트 부하가 있었다. [탐색 최적화 측정](SEARCH_RESULT.md) · [이번 측정 조건과 비용](FINAL_PUBLIC_RESULTS.md) |

## 신규 게임 평가 결정과 후속 과제

고정 계약은 개발·검증 각각에서 A 사전 인증 재현율 ≥90%, 사례 정밀도 ≥95%, 정상 오탐률 ≤2%를 요구한다. B는 재현율 ≥90%, 정밀도 ≥95%, F1 ≥92%, 원인 ≥80%, 정상 오탐률 ≤2%, 새 공개 게임 재현율 ≥80%다. C는 재현율·정밀도 각각 ≥95%다. 역사 계약의 언어·수정·보존 게이트는 현행 제품 범위에서 제외됐으며 성공 점수를 부여하지 않았다. [사전 계약](../../BENCHMARK_V2.md) · [소유자 범위 결정](../../GOAL_V2.md) · [항목별 분수와 판정](../evidence/final-evaluation/gates.json)

- 교차 개발·검증의 A 사례 정밀도는 각각 22/27, 3/5였다. 인증된 사례에서는 22/22, 3/3을 찾았지만 사전 미판정 양성 2건·1건 때문에 인증 게이트가 완결되지 않았다.
- B의 교차 개발·검증 재현율은 16/60, 4/20이고 C는 18/60, 7/20이다. 공개 체스·체커에서 B/C 각각 7/7을 맞힌 결과는 승격·승관 국면에 한정된다. 기존 최종 게임은 이미 공개된 회귀로만 집계했다.
- **판정은 봉인 유지**다. 사전 기록에 따르면 신규 3게임 45건(결함 30·정상 15)이 준비됐다. 이번 작업은 공개 프로토콜에 기록된 지문만 인용했다. 개별 게임, 페이로드, 정답 및 난이도 자료는 열람하지 않았고 제품 예측·채점을 실행하지 않았다. [봉인 프로토콜](../../benchmarks/v2/sealed-final.md)
- 후속 개발에서는 판본에 공통인 허용·금지·예외 의무와 필수 관측을 독립 작성한 뒤 기존 채점과 분리해 동결한다. 기존 개발·검증 B 미탐 60건에는 제공 의무와 등록 결함이 함께 드러나지 않았고 C 미탐 55건 중 51건은 필수 관측과 표적의 공통 필드가 없었다. A/B의 복수 원인과 과잉 지목, C의 한쪽에서만 허용되는 행동 이후의 관측 정책을 별도 시험한다. 확률, 숨은 정보, 동적 개체, 무제한 깊이 게임은 현재 검증 범위를 벗어난다. [미탐별 근거](RECALL_RESULT.md) · [기술적 한계](../audit/KNOWN_LIMITATIONS.md)

## 기능과 오프라인

| 검증 | 결과 |
|---|---|
| 기준 감사 20개 | 20/20 PASS. 프로젝트·예제, 폼/YAML 작성·왕복·검사·규칙서, 시뮬레이션, A/B/C 분석, 결함·발생 조건·원인·그래프, 실제 반례 재생, 판본 비교·복원, 보고서 내보내기를 테스트에 대응시켰다. [20개 기능별 실행 근거](../evidence/final-evaluation/FEATURE_REGRESSION.md) |
| Python·프런트엔드 | Python 847/847, 별도 고정 채점기 3/3, 핵심 분기 2,551/2,900(87.97%), 프런트 단위 44/44, UI↔YAML AST·컴파일 해시 8/8. Ruff·mypy·ESLint·포맷·타입·OpenAPI·빌드 통과. [Python](../evidence/final-evaluation/python-tests.log) · [프런트 단위](../evidence/final-evaluation/frontend-unit.log) · [폼 왕복](../evidence/final-evaluation/form-roundtrip.json) |
| Chromium | 72개 시나리오 × 1280×800·1440×900, 144/144 PASS. 두 해상도에서 빈 님 프로젝트의 작성부터 재생·판본·내보내기까지 수행했다. [전체 실행](../evidence/final-evaluation/offline-chromium.log) |
| 인터넷 차단 및 재설치 | macOS arm64, Python 3.11.18, Node 24.22.0. 준비된 uv/npm 캐시와 사전 설치 Chromium으로 새 환경을 구성했다. 외부 IP를 막고 README의 8000/5173 서버, 실제 배포 빌드 4173을 실행했다. SQLite 재시작 후 판본·반례 영수증 일치, API 외부 시도 0, 두 해상도와 배포 화면의 외부 요청 0. LLM·Ollama·API 키·CDN·추가 다운로드 없이 동작했다. [오프라인 절차와 중간 진단](../evidence/final-evaluation/OFFLINE_VERIFICATION.md) |
| 원격 자원과 경고 | 엔트리의 JS·CSS·SVG 3개 모두 로컬 파일이었다. 번들의 URL 문자열은 문서 링크·네임스페이스·스키마 ID로 확인했다. 압축 전 JS 청크 714.42 kB와 테스트 클라이언트의 사용 중단 안내는 남는다. OS 차단은 검사 프로세스와 자식에 적용했다. [자산 검사](../evidence/final-evaluation/production-assets.json) |

## 제출 문서와 출처

README의 두 터미널 설치·실행과 커넥트 포 차례 오류 예제를 실제 실행했다. 작성 가이드는 폼·YAML, 알고리즘 문서는 원자 전이·상태 키·반례·계산 한계를 설명한다. Alloy·TLC와 공유하는 유한 모델 검사 아이디어 위에서 RuleBreak가 직접 구현한 차별점은 보드게임의 참여자·차례·판본별 의무를 작성하고, 같은 화면에서 반례를 재생해 원문 위치·그래프·판본까지 추적하는 흐름이다. 비교 도구와의 사용 시간이나 일반 탐지율 우위는 측정하지 않았다. [설치·첫 분석](../../README.md) · [예제](../../examples/README.md) · [DSL](../rule-modeling.md) · [알고리즘](../algorithms.md) · [도구 비교와 출처](../../REFERENCES.md)

자체 저작물은 MIT, Copyright (c) 2026 Junsuk Lee다. Python·npm 의존성 기록 272개, Python 원본 59개 릴리스·118개 아카이브 해시·131개 파일, npm 잠금 항목 213개·아카이브 207개·원문 210개를 대조했다. 실제 브라우저에 포함된 9개 모듈과 빌드 도우미 고지 2세트, wheel·sdist의 라이선스를 검사했다. 배포 준비 중 이전 로그의 개인 경로를 치환하고 원본·배포 사본 해시를 남겼다. 기존 1280 화면 캡처의 출처와 지문을 등록하고 브라우저 고지의 모듈 수를 교정했다. [MIT](../../LICENSE) · [외부 고지](../../THIRD_PARTY_NOTICES.md) · [제품 스냅숏 감사와 환경](../evidence/final-evaluation/product-review.json) · [로그 배포본 변경 대장](../evidence/final-evaluation/path-redactions.json)

## 정성 평가와 작업량

| 항목 | 점수 | 독립 검토 근거 |
|---|---:|---|
| 아이디어·창의성 | 82/100 | 같은 규칙을 세 가지 입력 근거로 조사하고 증인과 원인 규칙을 판본에 연결한다. 유한 탐색과 반례는 알려진 기법이다. |
| 완성도 | 79/100 | 전체 기능 회귀와 오프라인 작업 흐름을 통과했다. 실제 게임의 미탐이 많고 신규 게임 성능은 미측정이다. |
| 기술적 난이도 | 87/100 | 다중 주체 원자 전이, 두 판본과 모니터 이력의 동기 탐색, 원인 치환, 그래프 폐쇄를 구현했다. 독립 무병합 열거 47,280개 접두부와 제한된 범위에서 일치했다. |

독립 검토자가 현행 제품 범위와 실행 증거로 제안한 점수다. 최초 커밋(12월 4일 11:25:29 KST)부터 제품 고정(12월 5일 00:24:18 KST)까지 **12시간 58분 49초**, 기준 커밋 이후는 **2시간 37분 17초**다. 병렬 작업을 합산한 실제 인시는 미상이다. 제품 고정 전 프로젝트명이 확인된 원 채팅 12개와 하위 34개에서 6,567회 호출의 토큰 카운터를 확인했다. 총 **934,436,261토큰** 중 캐시 입력은 921,340,288이고, 캐시 입력을 제외한 입력·출력은 **13,095,973토큰**이다. 최종 평가 세션은 이 개발 집계에 포함하지 않았다. 확인되지 않은 세션 및 계정까지 포괄한 총량·비용은 미상이다. [독립 정성 평가](../evidence/final-evaluation/INDEPENDENT_REVIEW.md) · [토큰 집계 범위](../evidence/final-evaluation/usage.json)

## 재현

제출 Git 스냅숏과 ZIP에는 동일한 실행 코드, 채점기, 동결 원시 예측과 분할별 채점 행이 들어 있다. 배포 스냅숏은 기존 원격 이력에서 분기해 로컬 경로가 남은 중간 커밋을 공개하지 않는다. 원래의 개발 이력은 로컬에 보존했다. 별도 복제본에서 아래 패치를 적용하면 기준판의 backend와 frontend/src 140개 Git blob이 복원된다. SHA·ZIP 파일명·ZIP SHA-256·원격 검증 결과는 제출 ZIP 옆의 최종 확인서에 기록한다. ZIP 자체에는 전체 제출 커밋 SHA가 ZIP 주석으로 들어간다.

```sh
# 설치된 제출 사본에서 보존한 원시 자료의 최종 지표 재계산
.venv/bin/python docs/evidence/final-evaluation/summarize.py docs/evidence/final-evaluation/a4ac8d7 > /tmp/rulebreak-final-metrics.json
# 새 결과 폴더에서 개발·검증 전 패널 재실행 (Git 사본에서는 --revision HEAD 추가 가능)
out=$(mktemp -d)
for split in dev validation; do
  for panel in v1 crosswalk v2; do
    .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" collect --jobs 1 --out "$out"
    if [ "$panel" != v1 ]; then
      .venv/bin/python scripts/run_public_baseline.py "$panel" "$split" grade --out "$out"
    fi
  done
done
# 이미 공개된 과거 분할 추가 수집
for split in final first-final archive-validation; do
  .venv/bin/python benchmarks/run.py --split "$split" --out "$out/v1-$split"
done
for stage in collect grade; do
  .venv/bin/python benchmarks/v2/run.py "$stage" --panel legacy --split final --jobs 1 --out "$out/crosswalk-final"
done
# 기준판 재실행은 별도의 새 제출 사본에서 다음 적용 후 위 명령을 반복
# gzip -dc docs/evidence/final-evaluation/baseline-product.patch.gz | git apply --no-index -
```
