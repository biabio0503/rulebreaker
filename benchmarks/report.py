"""Assemble scores from frozen, case-level results; never start an analyzer here."""

import json
from collections import Counter

import yaml
from build import ROOT, save
from oracle import Reference, expression
from score import fraction, summarize

RESULTS = ROOT / "results"
GROUPS = ("dev", "validation", "final", "first-final", "archive-validation")


def read(path):
    return json.loads(path.read_text())


def pct(n):
    return "N/A" if n is None else f"{100 * n:.1f}%"


def number(r):
    return f"{r['n']}/{r['d']} ({pct(r['rate'])})"


def evidence_failures(rows, answers):
    failures = []
    for row in rows:
        if row["role"] != "mutant" or row["detected"]:
            continue
        case = answers[row["id"]]
        policy = Reference(
            yaml.safe_load((ROOT / "mutations" / (row["id"] + ".yaml")).read_text())
        )
        states, accepted = policy.replay(case["witness"])
        broken = [
            (i, n)
            for i, state in enumerate(states)
            for local in state.values()
            for n, pred in enumerate(policy.model.get("invariants", []))
            if not expression(pred, local)
        ]
        if row["status"] != "COMPLETE":
            reason = "입력 또는 탐색 한도"
        elif not all(accepted):
            reason = "필수 행동의 거부를 증인으로 표현하지 못함"
        elif len(accepted) > 8:
            reason = "정답 경로가 깊이 범위를 초과"
        elif broken or row["claims"]:
            reason = "경고 경로와 정답 현상이 일치하지 않음"
        else:
            reason = "도달한 오동작을 구별하는 검사 조건 부재"
        failures.append(
            {
                "id": row["id"],
                "game": row["game"],
                "reason": reason,
                "reference_witness_length": len(accepted),
                "invariant_failures_on_reference_witness": broken,
                "claims": row["claims"],
            }
        )
    return failures


def summaries():
    results = {}
    answers = {
        c["id"]: c for f in (ROOT / "ground_truth").glob("*/*.json") for c in read(f)
    }
    for rev in ("baseline", "current"):
        parts = {}
        for s in GROUPS:
            # Preserve archived raw files while publishing their current split role.
            parts[s] = [
                {**r, "split": s}
                for r in read(RESULTS / (rev + "-" + s) / "cases.json")
            ]
            if {r["id"] for r in parts[s]} != {
                k for k, v in answers.items() if v["split"] == s
            }:
                raise ValueError("Stored records do not match split " + s)
        primary = parts["dev"] + parts["validation"] + parts["final"]
        all_rows = primary + parts["first-final"] + parts["archive-validation"]
        if len({r["id"] for r in all_rows}) != len(all_rows):
            raise ValueError("Overlapping identifiers")
        results[rev] = {
            k: summarize(v)
            for k, v in {
                "primary": primary,
                "retained": all_rows,
                "primary_native": [r for r in primary if r["status"] != "UNSUPPORTED"],
                **parts,
            }.items()
        }
        if rev == "current":
            failures = evidence_failures(primary, answers)
            save(RESULTS / "misses.json", failures)
    save(RESULTS / "comparison.json", results)
    return results


def metrics(results):
    b = results["baseline"]["primary"]
    c = results["current"]["primary"]
    lines = [
        "# 보드게임 측정표",
        "",
        "주평가 10종의 입력 150건을 기준으로 집계했다. 괄호는 해당 분모에서의 비율이다.",
        "",
        "| 지표 | 최초 | 개선 후 | 목표 |",
        "|---|---:|---:|---:|",
    ]
    for name, key, goal in (
        ("사례 정밀도", "precision", "≥95%"),
        ("개별 경고 정밀도", "claim_precision", "≥95%"),
        ("결함 재현율·반례 생성률", "recall", "≥90%"),
        ("정상 사례 오탐률", "false_positive_rate", "≤5%"),
        ("출력 유형·수정 위치까지 일치", "type_and_source_recall", "—"),
        ("출력 유형·위치 정밀도", "fully_identified_precision", "—"),
        ("출력 경로 독립 재생", "counterexample_replay", "≥95%"),
        ("자동 수정 성공률", "repair_success", "≥90%"),
        ("생성한 후보 중 새 결함", "new_defects_after_repair", "—"),
    ):
        lines.append(f"| {name} | {number(b[key])} | {number(c[key])} | {goal} |")
    lines.append(f"| 사례 F1 | {pct(b['f1'])} | {pct(c['f1'])} | ≥92% |")
    for title, key in (
        ("유형", "by_category"),
        ("난이도", "by_level"),
        ("게임", "by_game"),
    ):
        lines += [
            "",
            f"## {title}별 원인 재현",
            "",
            f"| {title} | 전체 결함 | 최초 탐지 | 개선 후 탐지 | 개선 후 재현율 |",
            "|---|---:|---:|---:|---:|",
        ]
        for label, d in c[key].items():
            lines.append(
                f"| {label} | {d['d']} | {b[key][label]['n']} | {d['n']} | {pct(d['rate'])} |"
            )
    lines += [
        "",
        "## 난이도 목표",
        "",
        "| 난이도 | 개선 후 | 목표 |",
        "|---|---:|---:|",
    ]
    for levels, goal in ((("1", "2"), "95%"), (("3",), "90%"), (("4", "5"), "80%")):
        items = [c["by_level"][i] for i in levels]
        lines.append(
            f"| {'–'.join(levels)} | {number(fraction(sum(x['n'] for x in items), sum(x['d'] for x in items)))} | {goal} |"
        )
    lines += [
        "",
        "## 분할과 적용 범위",
        "",
        "| 집계 | 입력 | 최초 재현율 | 개선 후 재현율 | 개선 후 사례 정밀도 | 개선 후 F1 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key, label in (
        ("dev", "개발"),
        ("validation", "검증"),
        ("final", "새 최종"),
        ("primary", "주평가 전체"),
        ("primary_native", "주평가 중 DSL로 표현 가능한 사례"),
        ("first-final", "첫 최종 별도 보존"),
        ("archive-validation", "구조가 유사했던 검증 사례"),
        ("retained", "보존한 고유 사례 전체"),
    ):
        x, y = results["baseline"][key], results["current"][key]
        lines.append(
            f"| {label} | {y['cases']} | {number(x['recall'])} | {number(y['recall'])} | {number(y['precision'])} | {pct(y['f1'])} |"
        )
    lines += ["", "## 성능", "", "| 지표 | 최초 | 개선 후 |", "|---|---:|---:|"]
    for label, form in (
        ("평균 분석 시간 (ms)", lambda x: x["analysis_ms"]["mean"]),
        ("중앙값 (ms)", lambda x: round(x["analysis_ms"]["median"], 3)),
        ("P95 (ms)", lambda x: x["analysis_ms"]["p95"]),
        ("최고 프로세스 RSS (MiB)", lambda x: round(x["max_rss_bytes"] / 2**20, 2)),
        ("방문 키 합계", lambda x: x["visited_states"]),
    ):
        lines.append(f"| {label} | {form(b)} | {form(c)} |")
    counts = Counter(x["reason"] for x in read(RESULTS / "misses.json"))
    lines += [
        "",
        "## 미탐 분류",
        "",
        "| 독립 실행으로 확인한 첫 분류 사유 | 사례 |",
        "|---|---:|",
    ]
    lines.extend(f"| {k} | {n} |" for k, n in counts.items())
    lines += [
        "",
        "한 결함에 여러 원인이 있을 수 있다. 거부된 행동, 깊이, 선언된 불변식, 실제 출력 순으로 분류한다. 사례 ID별 경로와 분류는 [미탐 기록](../results/misses.json)에 있다.",
    ]
    (ROOT / "reports" / "metrics.md").write_text("\n".join(lines) + "\n")


def sources():
    lines = [
        "# 공식 규칙 자료",
        "",
        "2026-12-04 KST에 확인한 판본이다. 한국어 설명과 상태 전이는 이 저장소에서 작성했다. 공식 규칙서, 삽화, 카드 도안과 상표의 권리는 각 권리자에게 있다. 원문 파일은 배포물에 포함하지 않는다. 새 외부 라이브러리는 추가하지 않았다. 기존 오픈소스 버전과 라이선스는 [고지 목록](../THIRD_PARTY_NOTICES.md)에 있다.",
        "",
    ]
    for p in sorted((ROOT / "games").glob("*/reference.json")):
        g = read(p)
        lines += [
            f"## {g['name']}",
            "",
            g["edition"] + ".",
            "",
            g["sections"] + " [공식 규칙](" + g["source"] + ")",
            "",
        ]
        for name, desc in g["mapping"].items():
            lines.append(f"- **{name}** — {desc}")
        lines += [
            "",
            " ".join(g["limits"]),
            "",
            f"[정상 YAML](games/{g['slug']}/model.yaml) · [원본과 모델의 대응 및 판본](games/{g['slug']}/reference.json)",
            "",
        ]
    (ROOT / "SOURCES.md").write_text("\n".join(lines))


if __name__ == "__main__":
    metrics(summaries())
    sources()
