"""Build the comparison tables from the seven archived evaluation conditions."""

import json
from pathlib import Path

D = Path(__file__).resolve().parent
BASE = D.parents[1]
E = BASE / "experiments"


def read(path):
    return json.loads(path.read_bytes())


def ratio(item):
    return f"{item['n']}/{item['d']}"


def main():
    versions = [
        ("최초 기준선", "ceb8405", BASE / "metrics.json"),
        ("Phase 0", "66bf2c8", BASE / "metrics.json"),
        ("Phase 1", "8a7ac87", BASE / "metrics/CAUSE-01/final-official.json"),
        ("Phase 2", "89bdb65", E / "SYM-02/e0/metrics.json"),
        ("Phase 3", "b2bd696", E / "COVERAGE-03/metrics/official.json"),
        ("Phase 1+2", "8bcce9e", D / "phase12.json"),
        ("1+2+3 최초 후보", "15e86ad", D / "before-optimization/final.json"),
        ("동일 호스트 기준선", "ceb8405", D / "baseline.json"),
        ("1+2+3 최종", "b307b88", D / "final.json"),
    ]
    head = [
        "# 성능 비교",
        "",
        "각 E0 열은 V1 182행과 V2 A/B 각 162행의 고정된 입력·예산·채점기를 사용한다. 최초 기준선과 Phase 0은 backend·벤치마크 Git 트리가 동일해 Phase 0 열에서 기준선 실측을 재사용했다. 독립 Phase의 시간·메모리는 병렬 개발 중의 단일 관측이다.",
        "",
        "|판본|V1 적중|A 전체/적격|A 사례 정밀도|B 전체|B 사례 정밀도|B F1|최소 원인 (V1/A/B)|정상 확정 오탐|원시 재생|",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    costs = [
        "",
        "## 실행시간과 메모리",
        "",
        "|판본|평균 ms|중앙값 ms|P95 ms|P99 ms|최대 RSS MiB|시간초과|",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    data = {}
    for name, rev, path in versions:
        doc = read(path)
        modes = doc["by_mode"]
        a, b, v = (modes[k] for k in ("A", "B", "V1"))
        o = doc["overall"]
        data[name] = {
            "commit": rev,
            "overall": o,
            "by_mode": modes,
            "detail": str(path.relative_to(BASE)),
        }
        head.append(
            "|"
            + "|".join(
                [
                    name,
                    ratio(v["recall"]),
                    ratio(a["recall"]) + " · " + ratio(a["A_certified_recall"]),
                    ratio(a["case_precision"]),
                    ratio(b["recall"]),
                    ratio(b["case_precision"]),
                    f"{100 * b['official_f1']['rate']:.2f}%",
                    ratio(o["source_accuracy_among_detections"])
                    + " ("
                    + "/".join(str(x["source_accuracy"]["n"]) for x in (v, a, b))
                    + ")",
                    ratio(o["normal_fpr"]),
                    ratio(o["all_raw_strict_replay"]),
                ]
            )
            + "|"
        )
        t = o["runtime_ms"]
        costs.append(
            f"|{name}|{t['mean']:.2f}|{t['median']:.2f}|{t['p95']:.2f}|{t['p99']:.2f}|{o['max_rss_bytes'] / 2**20:.2f}|{ratio(o['timeout_fraction'])}|"
        )
    head += [
        "",
        "최종 전체는 98/336 탐지, 사례 정밀도 98/118, 경고 정밀도 111/154, 최소 원인 31/336(전체 양성) 및 31/98(탐지 성공)이다. 구조화 설명은 V2 88/88이다. 31개 부분 탐색은 A 15행과 B 16행이다. 조기 반례로 끝난 탐색도 부분 탐색에 포함된다. 전체 분할·게임·결함 종류·모드별 경고 정밀도와 F1, 판정 분포 및 고정 게이트는 [최종 상세 집계](final.json)에 있다.",
    ]
    e1_arms = {}
    e1 = [
        "",
        "## 사전등록 E1",
        "",
        "|판본·조건|개발 표적|검증 표적|검증 정밀도|검증 정상 경고|검증 경고/모델|검증 재생|검증 최소 원인/양성|",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, paths, arm in [
        ("최초·Phase 0 규칙 단독", D / "e1-{}", "baseline"),
        ("Phase 1 규칙 단독", D / "comparison-e1/phase1-{}", "baseline"),
        ("Phase 2 추론", E / "SYM-02/e1/candidate-{}", "on"),
        ("Phase 3 규칙 단독", D / "comparison-e1/phase3-{}", "baseline"),
        ("Phase 1+2 추론", D / "comparison-e1/phase12-{}", "on"),
        ("최종 추론", D / "e1-{}", "on"),
    ]:
        m = {
            s: read(Path(str(paths).format(s)) / "summary.json")["splits"][s][arm]
            for s in ("dev", "validation")
        }
        e1_arms[name] = m
        dev, val = m.values()
        e1.append(
            "|"
            + "|".join(
                [
                    name,
                    ratio(dev["target_recall"]),
                    ratio(val["target_recall"]),
                    ratio(val["warning_precision"]),
                    ratio(val["normal_warned_lower"]),
                    str(val["risk_warnings"]) + "/" + str(val["models"]),
                    ratio(val["risk_replay"]),
                    ratio(val["exact_cause_all"]),
                ]
            )
            + "|"
        )
    e1 += [
        "",
        "각 분할은 네 모델(양성 2, 정상 2)이다. 개발은 모든 판본에서 경고 0건으로 정밀도·재생 분모가 0이다. 최종 검증에서 기존 확정과 겹치지 않은 적중은 1개이며, 기존 잠재 위험과도 겹치지 않는 대칭성 신규 적중은 0개였다. [조건별 전체 집계](e1-validation/summary.json)",
        "",
        "### 행동 가족 보충 평가",
        "",
        "채택 Phase 2와 최종판에서 개발은 10/13 표적, 경고 정밀도 10/12, 정상 경고 1/6, 재생 12/12, 가족 쌍 109/109다. 보충 시험은 4/4 표적, 정밀도 4/5, 정상 경고 1/3, 평균 5/7경고, 재생 5/5, 적중 원인 4/4, 가족 쌍 70/70이다. 두 분할 모두 off에서 경고 0건이다. 개발의 추론 전용 위험 표적은 10개, 시험은 4개다. [모델별 일치](feature-rows.json) · [시험 원점수](symmetry-test-dependency.json)",
        "",
        "### 계약 커버리지",
        "",
        "Phase 3 및 최종판은 사전등록 8모델의 16개 의무에서 상태와 실제 적용·검사·위반 횟수를 16/16 맞혔다. 별도 개발 전수표에서 정적 읽기·대상·제약은 각 12/12, 동적 카운터 12/12, 미검증 영역 9/9, 공허 2/2, 거짓 증명 방지 4/4였다. 정적 정보만으로 실제 실행 여부를 분류한 대조와 동적 정보만으로 추가 계약 범위를 분류한 대조는 각각 6/9다. 나머지 판본은 Phase 3 커버리지 미지원이다. E2 채택 계약 전후의 독립 성과는 미측정이다. [고정 패널](coverage-frozen.json) · [전수표](coverage.json)",
    ]
    head += e1 + costs
    portable = lambda fname: read(D / fname)
    pair = portable("paired-cost.json")
    slow_rows = portable("repeat-slow-rows.json")
    deltas = sorted(
        item["b307b88"] - item["ceb8405"] for item in slow_rows["median_ms"].values()
    )
    slow_report = ", ".join(f"{value:.2f}ms" for value in deltas)
    head += [
        "",
        "같은 호스트 단일 워커에서 기준선 506행의 수집·채점은 83.47초, 최종은 94.29초였다. V1은 컴파일·탐색, V2는 워커 내부 import부터 검증까지 측정한다. V1 개별 전이 시도 수는 미계측이다. 최종 상태 63,007개(506행), 전이 614,703회(324행)는 기준선과 같았다.",
        "",
        f"B 개발 입력 9개 × 3회, 교차 순서 27쌍에서 기준선→최종 중앙값 {pair['summary']['baseline']['ms']['median']:.2f}→{pair['summary']['candidate']['ms']['median']:.2f}ms, P95 {pair['summary']['baseline']['ms']['p95']:.2f}→{pair['summary']['candidate']['ms']['p95']:.2f}ms였다. 모든 쌍의 상태·전이·종료 사유를 확인했다. 가족 분류의 반복 복사를 제거했지만 명시 계약 관측·직렬화와 콜드 워커 비용은 남는다. 단일 전체 실행에서 두 배 이상이면서 50ms 이상 증가한 세 행은 별도로 재측정했다. [27쌍](paired-cost.json) · [행별 재측정](repeat-slow-rows.json) · [합성 프로파일](profile.json)",
        "",
        f"세 이상치의 각 3회 반복 중앙값 차이는 {slow_report}였다. 재측정 중앙값에서 원래 기준(두 배 및 +50ms 동시 충족)을 다시 넘은 사례는 0/3이었다. 9쌍 모두 상태·전이·종료 사유가 일치했다.",
        "",
        "프로파일은 2개 합성 모델의 컴파일, 가족 분석, 검증, 재생·원인 분석과 정적/동적 커버리지 조립의 호출 시간이다. 포함 시간은 중첩되므로 더할 수 없다. 전체 E0의 단계별 CPU 시간과 외부 호스트 부하 전체 이력은 미계측이다.",
    ]
    (D / "PERFORMANCE_COMPARISON.md").write_text("\n".join(head) + "\n")
    result = {
        "product": "b307b887888289d9ab9362a57ac18e11200e1801",
        "E0": data,
        "E1": e1_arms,
        "coverage": portable("coverage-frozen.json"),
        "coverage_development": portable("coverage.json")["metrics"],
        "supplementary": {
            s: portable("symmetry-" + s + "-dependency.json")["counts"]
            for s in ("dev", "test")
        },
        "E2": None,
        "case_comparison": portable("row-comparison.json")["comparisons"],
        "feature_rows": portable("feature-rows.json"),
        "paired_cost": pair["summary"],
        "slow_row_medians_ms": slow_rows["median_ms"],
        "ablation": portable("ablation.json"),
        "gates": read(D / "final.json")["development_validation_gates"],
    }
    (D / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
