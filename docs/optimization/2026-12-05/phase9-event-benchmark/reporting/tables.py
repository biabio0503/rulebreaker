"""Render the numeric tables from the saved grades, including every denominator."""

import argparse
import gzip
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DOM = {
    "festival": "대학 축제·스탬프",
    "club": "동아리·포인트",
    "hackathon": "해커톤·공모전",
    "sport": "스포츠 대회",
    "rewards": "쿠폰·리워드",
}
SPLIT = {"development": "개발·진단", "independent": "독립 평가"}
TYPES = {
    "prerequisite": "필수 절차 생략",
    "wrong_debit": "차감·지급액 오류",
    "eligibility": "참가 자격",
    "permission": "권한 제한",
    "missing_effect": "효과 누락",
    "quota": "횟수 제한",
    "duplicate_resource": "중복 보상·복제",
    "wrong_reset": "잘못된 초기화",
    "effect_mismatch": "효과 불일치",
    "missing_guard": "조건 누락",
    "interaction": "복합 결함",
    "deadlock": "교착",
    "capacity": "정원 초과",
    "closed_cycle": "폐쇄 순환",
    "unfair_reward": "불공정 보상",
    "unreachable_goal": "목표 달성 불능",
}


def load(path):
    p = BASE / path
    b = p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix == ".gz" else b)


def frac(v):
    n, d = (v["n"], v["d"]) if isinstance(v, dict) else v
    return f"{n}/{d} ({100 * n / d:.2f}%)" if d else "0/0 (미측정)"


def tab(headers, rows):
    return "\n".join(
        "|" + "|".join(str(c) for c in row) + "|"
        for row in [headers, ["---"] * len(headers), *rows]
    )


def report(m, rows):
    a, b = m["event"]["A"], m["event"]["B"]
    metrics = [
        ("전체 결함 탐지", "recall"),
        ("사전 적격 탐지", "eligible_recall"),
        ("공식 사례 정밀도", "precision"),
        ("경고 정밀도", "warning_precision"),
        ("F1", "f1"),
        ("정상 확정 오탐", "normal_fpr"),
        ("최소 원인 / 전체 양성", "cause_all"),
        ("최소 원인 / 탐지 양성", "cause_hit"),
        ("제출 증거 독립 검증", "replay"),
        ("발생 조건 설명 · 유한 경로", "explanation"),
        ("발생 조건 설명 · 그래프", "explanation_graph"),
        ("발생 조건 설명 · 전체", "explanation_all"),
        ("추가 개입 분석이 입증한 원인 / 전체 양성", "supplemental_minimal_cause"),
        ("잠재 위험 표적 탐지", "risk_recall"),
        ("잠재 경고 정밀도", "risk_precision"),
        ("정상 잠재 경고", "risk_normal"),
        ("잠재 증거 독립 검증", "risk_replay"),
        ("명시 의무 동적 검사 도달", "contract_applied"),
        ("공허 여부 정확도", "vacuity_accuracy"),
        ("실제 공허 의무 식별", "vacuity_recall"),
        ("시간 초과", "timeout"),
        ("불완전 탐색", "incomplete"),
    ]
    out = [
        "## 전체 성능",
        tab(
            ["지표", "A · 규칙 단독", "B · 계약 제공"],
            [
                [title, frac(a["overall"][k]), frac(b["overall"][k])]
                for title, k in metrics
            ],
        ),
        "공식 사례 정밀도에서는 적중 사건에 부수 경고가 있으면 같은 사건이 분모에 두 번 기여할 수 있다. 일반 이진 분류는 확정 경고가 하나라도 있었는지를 예측값으로 사용한다. 미측정 분모는 0/0이다. A에는 추가 B 계약을 입력하지 않는다.",
        "## 일반 이진 분류",
        tab(
            [
                "모드",
                "TP / FP / FN / TN",
                "경보 양성 정밀도",
                "민감도",
                "특이도",
                "정확도",
                "균형 정확도",
            ],
            [
                [
                    k,
                    " / ".join(
                        str(m["event"][k]["overall"]["binary"][x])
                        for x in ("TP", "FP", "FN", "TN")
                    ),
                    *[
                        frac(m["event"][k]["overall"]["binary"][x])
                        for x in (
                            "precision",
                            "sensitivity",
                            "specificity",
                            "accuracy",
                            "balanced_accuracy",
                        )
                    ],
                ]
                for k in ("A", "B")
            ],
        ),
        "균형 정확도의 분수는 (TP × 정상 수 + TN × 양성 수) / (2 × 정상 수 × 양성 수)이다.",
        "## 개발·진단과 독립 평가",
    ]
    out.append(
        tab(
            [
                "분할",
                "모드",
                "모델",
                "전체 탐지",
                "적격 탐지",
                "사례 정밀도",
                "경고 정밀도",
                "F1",
                "정상 오탐",
            ],
            [
                [
                    s,
                    k,
                    v["cases"],
                    *[
                        frac(v[x])
                        for x in (
                            "recall",
                            "eligible_recall",
                            "precision",
                            "warning_precision",
                            "f1",
                            "normal_fpr",
                        )
                    ],
                ]
                for sk, s in SPLIT.items()
                for k in ("A", "B")
                for v in [m["event"][k]["split"][sk]]
            ],
        )
    )
    out += [
        "## 분야별 성능",
        tab(
            [
                "행사",
                "모드",
                "탐지",
                "사례 정밀도",
                "경고 정밀도",
                "F1",
                "정상 오탐",
                "정상 잠재 경고",
            ],
            [
                [
                    s,
                    k,
                    *[
                        frac(v[x])
                        for x in (
                            "recall",
                            "precision",
                            "warning_precision",
                            "f1",
                            "normal_fpr",
                            "risk_normal",
                        )
                    ],
                ]
                for d, s in DOM.items()
                for k in ("A", "B")
                for v in [m["event"][k]["domain"][d]]
            ],
        ),
    ]
    out += [
        "## 결함 유형과 사전 난이도",
        tab(
            ["주 유형", "A 탐지", "B 탐지", "A / B 정확 원인 건수"],
            [
                [
                    TYPES.get(t, t),
                    frac(a["defect_type"][t]["recall"]),
                    frac(b["defect_type"][t]["recall"]),
                    f"{a['defect_type'][t]['cause_all']['n']} / {b['defect_type'][t]['cause_all']['n']}",
                ]
                for t in sorted(a["defect_type"])
                if t != "control"
            ],
        ),
        tab(
            ["난이도", "A 탐지", "B 탐지", "A 사례 정밀도", "B 사례 정밀도"],
            [
                [
                    k,
                    frac(a["difficulty"][k]["recall"]),
                    frac(b["difficulty"][k]["recall"]),
                    frac(a["difficulty"][k]["precision"]),
                    frac(b["difficulty"][k]["precision"]),
                ]
                for k in "12345"
            ],
        ),
        "다른 유형과 겹치는 모순·과도한 조건 등은 각 사례의 보조 태그로 집계했다. 태그별·모드별·분할별 원시 분자와 분모는 metrics.json의 feature_tags, family, domain_split에 있다.",
    ]
    out += [
        "## 예측 비용과 반복",
        tab(
            [
                "모드",
                "측정 행",
                "워커 P50",
                "P95",
                "P99",
                "최대 RSS",
                "시작 포함 P95",
                "완전성",
            ],
            [
                [
                    k,
                    x["runtime_ms"]["measured"],
                    *[f"{x['runtime_ms'][s]:.2f} ms" for s in ("p50", "p95", "p99")],
                    f"{x['max_rss_bytes'] / 2**20:.2f} MiB",
                    f"{x['wall_ms']['p95']:.2f} ms",
                    str(x["extent"]),
                ]
                for k in ("A", "B")
                for x in [m["event"][k]["overall"]]
            ],
        ),
    ]
    comp = load("raw/repeat-comparison.json")
    grade = load("grades/repeat.json")
    out.append(
        f"같은 입력에서 비용을 제외한 E0 예측 일치는 {comp['e0']['matching']}/{comp['e0']['total']}, E1은 {comp['e1']['matching']}/{comp['e1']['total']}, 추가 원인 개입은 {comp['cause']['matching']}/{comp['cause']['total']}이다. 독립 채점 반복 일치는 {grade['matching']}/{grade['cases']}이다. 반복 행으로 표본 수를 늘리지 않았다."
    )
    out += [
        "## 계열 단위 95% 구간",
        tab(
            [
                "분할",
                "모드",
                "계열 수",
                "관측 탐지율",
                "탐지율 구간",
                "관측 F1",
                "F1 구간",
            ],
            [
                [
                    name,
                    k,
                    ci["families"],
                    frac(v["recall"]),
                    interval(ci.get("recall")),
                    frac(v["f1"]),
                    interval(ci.get("f1")),
                ]
                for sk, name in {"overall": "전체", **SPLIT}.items()
                for k in ("A", "B")
                for result in [m["event"][k]]
                for v, ci in [
                    (
                        result["overall"] if sk == "overall" else result["split"][sk],
                        result["confidence_intervals"][sk],
                    )
                ]
            ],
        ),
        "분야 안에서 계열을 복원추출한 4,000회 백분위 범위다. 표본에 존재하지 않는 운영 규정·작성자 편향의 불확실성은 반영하지 않는다. 정상 오탐이 관측되지 않은 집단의 부트스트랩 구간은 축퇴할 수 있다.",
    ]
    return "\n\n".join(out)


def interval(v):
    return "미측정" if not v else f"{100 * v['low']:.1f}–{100 * v['high']:.1f}%"


def comparison(m):
    lines = []
    labels = [
        ("전체 결함 탐지", "recall", "recall"),
        ("적격 탐지", "A_certified_recall", "eligible_recall"),
        ("사례 정밀도", "case_precision", "precision"),
        ("경고 정밀도", "warning_precision", "warning_precision"),
        ("F1", "f1", "f1"),
        ("정확 원인 / 탐지 양성", "source_accuracy_among_detections", "cause_hit"),
        ("정확 원인 / 전체 양성", "source_accuracy", "cause_all"),
        ("정상 확정 오탐률", "normal_fpr", "normal_fpr"),
        ("반례·증거 독립 검증", "confirmed_replay", "replay"),
    ]
    for label, bk, ek in labels:
        for k in ("A", "B"):
            if ek == "eligible_recall" and k == "B":
                continue
            x = m["board"]["mode"][k][bk]
            y = m["event"][k]["overall"][ek]
            delta = (
                (y["rate"] - x["rate"]) * 100
                if x["rate"] is not None and y["rate"] is not None
                else None
            )
            lines.append(
                [
                    k + " " + label,
                    frac(x),
                    frac(y),
                    f"{delta:+.2f}%p" if delta is not None else "미측정",
                ]
            )
    for k in ("A", "B"):
        x = m["board"]["mode"][k]["runtime_ms"]
        y = m["event"][k]["overall"]["runtime_ms"]
        lines.append(
            [
                k + " P95",
                f"{x['p95']:.2f} ms (n={x['measured']})",
                f"{y['p95']:.2f} ms (n={y['measured']})",
                f"{y['p95'] - x['p95']:+.2f} ms",
            ]
        )
        for label, key in (
            ("잠재 위험 탐지율", "risk_recall"),
            ("잠재 위험 정밀도", "risk_precision"),
        ):
            lines.append(
                [
                    k + " " + label,
                    "공개 V2의 동일 E1 표적 미등록",
                    frac(m["event"][k]["overall"][key]),
                    "직접 비교 불가",
                ]
            )
    out = [
        "## 같은 판본의 V2 공개 평가와 행사 E0",
        tab(["지표", "보드게임", "행사·이벤트", "변화량"], lines),
    ]
    out += [
        "## 모델 크기와 계약의 관측 범위",
        tab(
            ["B 모델 단위 · 중앙값 [최소, 최대]", "보드게임", "행사·이벤트"],
            [
                [
                    label,
                    describe(m["board"]["complexity_B"][key]),
                    describe(m["complexity_B"][key]),
                ]
                for key, label in (
                    ("actors", "주체"),
                    ("variables", "선언 상태 변수"),
                    ("actions", "행동"),
                    ("states", "제품이 방문한 상태"),
                    ("model_assertions", "실행 모델 내 불변식·명시 의무"),
                    ("obligations", "추가 B 계약 의무"),
                    ("fields_named", "B 계약이 직접 이름을 참조한 상태 변수"),
                    ("witness", "결함 증인 결정 수¹"),
                )
            ],
        ),
        f"¹ 보드게임은 공개 교차 양성의 작성자 경로이고 행사는 유한 증인의 최소 접두 길이이다. 완전 그래프 인증과 최소 접두의 의미는 다르다. 행사 독립 오라클의 도달 상태는 {describe(m['complexity_B']['reachable_states'])}이다. 계약에서 직접 참조한 상태 필드의 합 / 전체 선언 필드의 합은 보드게임 {frac(m['board']['B_static_field_exposure'])}, 행사 {frac(m['B_static_field_exposure'])}이다. 이 정적 지표에는 reward·contribution 원장, 행동 자체나 술어의 강도는 포함하지 않는다.",
    ]
    bx = m["board"]["strata_B_positive"]
    ex = m["event_strata_B_positive"]
    names = {
        "states_1_64": "방문 상태 1–64",
        "states_65_plus": "방문 상태 65+",
        "duties_0_2": "B 추가 의무 0–2",
        "duties_3_plus": "B 추가 의무 3+",
        "single_guard": "단일 행동 조건",
        "single_effect": "단일 효과 위치",
        "multisite": "복수 위치 편집",
        "other_site": "그 외 단일 위치",
        "word_1_2": "작성자 증인 1–2회",
        "word_3_plus": "작성자 증인 3회 이상",
    }
    out += [
        "## 유사 조건별 B 탐지",
        tab(
            [
                "사전 지정 층",
                "보드게임 전체 양성 중 해당 층",
                "행사 전체 양성 중 해당 층",
            ],
            [
                [v, frac(bx.get(k, [0, 0])), frac(ex.get(k, [0, 0]))]
                for k, v in names.items()
            ]
            + [
                [
                    names[s] + " · " + names[d],
                    frac(bx.get(s + "/" + d, [0, 0])),
                    frac(ex.get(s + "/" + d, [0, 0])),
                ]
                for s in ("states_1_64", "states_65_plus")
                for d in ("duties_0_2", "duties_3_plus")
            ],
        ),
        "상태·의무를 교차한 층과 각 단일 차원의 층은 같은 행을 여러 표에 재사용한다. 난이도는 두 데이터셋에서 서로 다른 규칙으로 부여했다. 각 데이터셋의 원래 등급별 결과는 metrics.json에 보존했다.",
    ]
    return "\n\n".join(out)


def describe(v):
    return (
        f"{v['median']:g} [{v['min']}, {v['max']}] (n={v['n']})" if v["n"] else "미측정"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", choices=("report", "comparison"))
    args = parser.parse_args()
    metrics = load("metrics.json")
    print(
        report(metrics, load("grades/first.json.gz"))
        if args.table == "report"
        else comparison(metrics)
    )
