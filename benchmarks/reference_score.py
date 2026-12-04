"""Offline second implementation of reachable behavior comparison and sealed assertion scoring."""

import json
import time
from collections import Counter, deque

import yaml
from oracle import Reference, expression


def key(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def frame(oracle, position):
    return {
        "positions": position,
        "terminal": {
            a: bool(expression(oracle.model.get("terminal", False), p))
            for a, p in position.items()
        },
    }


def independent_distance(c, r):
    """Search independently with the scalar interpreter. Return the minimal distance, or a scoped absence."""
    start = (c.initial, r.initial)
    motions = {key(m): m for o in (c, r) for m in o.grounded()}
    seen = {key(start)}
    queue = deque([(start, 0)])
    cutoff = False
    if key(frame(c, start[0])) != key(frame(r, start[1])):
        return 0, "difference"
    deadline = time.monotonic() + 10
    while queue:
        (a, b), d = queue.popleft()
        if d == 8:
            cutoff = True
            continue
        for m in motions.values():
            if time.monotonic() >= deadline:
                return None, "timeout"
            x, xc = c.step(a, m)
            y, yr = r.step(b, m)
            if xc != yr or key(frame(c, x)) != key(frame(r, y)):
                return d + 1, "difference"
            if xc:
                pair = (x, y)
                identity = key(pair)
                if identity not in seen:
                    if len(seen) >= 12000:
                        return None, "state_limit"
                    seen.add(identity)
                    queue.append((pair, d + 1))
    return None, "depth_limit" if cutoff else "closure"


def locations(model, witness):
    paths = []
    for loc in witness["locations"]:
        if loc["side"] != "candidate":
            continue
        parts = list(loc["path"])
        if parts[:1] == ["actions"] and len(parts) > 1 and type(parts[1]) is int:
            parts[1] = model["actions"][parts[1]]["id"]
        paths.append(".".join(map(str, parts)))
    return paths


def grade(case, output, candidate, reference, distance_fn):
    c, r = Reference(yaml.safe_load(candidate)), Reference(yaml.safe_load(reference))
    distance, oracle_status = distance_fn(c, r)
    w = output.get("witness")
    row = {
        "id": case["id"],
        "split": case["split"],
        "role": case["role"],
        "game": case["game"],
        "kind": w["kind"] if w else None,
        "status": output["status"],
        "reason": output["reason"],
        "oracle_distance": distance,
        "oracle_status": oracle_status,
        "replayed": False,
        "confirmed": False,
        "shortest": False,
        "assertion": False,
        "location": False,
        "strict_cause": False,
        "only_candidate_allowed": False,
        "only_reference_allowed": False,
    }
    if not w:
        return row
    moves = w["moves"]
    words = (moves, w["reference_moves"])
    if key(words[0]) != key(words[1]):
        return row
    traces = {}
    for side, oracle, word in zip(
        ("candidate", "reference"), (c, r), words, strict=True
    ):
        positions, allowed = oracle.replay(word)
        traces[side] = {
            "frames": [frame(oracle, s) for s in positions],
            "allowed": allowed,
        }
    row["replayed"] = output.get("replayed") is True and key(traces) == key(
        output.get("traces")
    )
    ca, re = traces["candidate"], traces["reference"]
    if (
        not row["replayed"]
        or not all(ca["allowed"][:-1] + re["allowed"][:-1])
        or key(ca["frames"][:-1]) != key(re["frames"][:-1])
    ):
        return row
    if w["kind"] == "permission" and moves:
        actual, expected = ca["allowed"][-1], re["allowed"][-1]
        row["only_candidate_allowed"] = actual and not expected
        row["only_reference_allowed"] = expected and not actual
    elif w["kind"] == "terminal":
        actual, expected = (
            trace["frames"][-1]["terminal"][w["actor"]] for trace in (ca, re)
        )
    elif w["kind"] in {"state", "contribution", "reward"}:
        field = w["field"] or "reward"
        actual, expected = (
            trace["frames"][-1]["positions"][w["actor"]][field] for trace in (ca, re)
        )
    else:
        return row
    row["confirmed"] = key(actual) != key(expected) and key((actual, expected)) == key(
        (w["actual"], w["expected"])
    )
    row["shortest"] = row["confirmed"] and len(moves) == distance
    if case["role"] == "mutant" and row["confirmed"]:
        row["assertion"] = c.check(moves, case["check"]) and not r.check(
            moves, case["check"]
        )
        edited = {path for path, _ in case["edits"]}
        row["location"] = bool(edited.intersection(locations(c.model, w)))
        row["strict_cause"] = row["location"] and row["assertion"]
    return row


def summary(rows):
    mutants = [r for r in rows if r["role"] == "mutant"]
    controls = [r for r in rows if r["role"] != "mutant"]
    return {
        "n": len(rows),
        "mutants": len(mutants),
        "controls": len(controls),
        "reported_mutants": sum(r["status"] == "CONFIRMED" for r in mutants),
        "control_alerts": sum(r["status"] == "CONFIRMED" for r in controls),
        "oracle_mutants": sum(r["oracle_distance"] is not None for r in mutants),
        "oracle_controls": sum(r["oracle_distance"] is not None for r in controls),
        "replayed": sum(r["replayed"] for r in rows),
        "confirmed": sum(r["confirmed"] for r in rows),
        "shortest": sum(r["shortest"] for r in rows),
        "assertion": sum(r["assertion"] for r in mutants),
        "exact_location": sum(r["location"] for r in mutants),
        "strict_cause": sum(r["strict_cause"] for r in mutants),
        "candidate_only": sum(r["only_candidate_allowed"] for r in rows),
        "reference_only": sum(r["only_reference_allowed"] for r in rows),
        "kinds": dict(Counter(r["kind"] for r in rows if r["kind"])),
        "statuses": dict(Counter(r["status"] for r in rows)),
        "oracle_statuses": dict(Counter(r["oracle_status"] for r in rows)),
    }


def render_report(info):
    o = info["overall"]
    text = [
        "# 정상 기준 비교 모드 독립 검증",
        "",
        f"같은 10개 게임의 결함 {o['mutants']}건과 정상 대조군 {o['controls']}건에 해당 게임의 공개 정상 YAML을 명시적으로 공급했다. 후보와 기준의 관측 가능한 차이를 신고한 결함은 {o['reported_mutants']}건, 정상 대조군 경고는 {o['control_alerts']}건이었다. 독립 인터프리터가 검증한 최단 증인은 {o['shortest']}/{o['confirmed']}건이었다.",
        "",
        "| 분할 | 결함 / 정상 | 독립 전수 탐색의 차이 (결함 / 정상) | 제품 신고 (결함 / 정상) | 봉인 조건 재현 | 변경 필드 정확 일치 | 봉인 조건 및 필드 동시 일치 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, s in [*info["by_split"].items(), ("전체", o)]:
        text.append(
            f"| {name} | {s['mutants']} / {s['controls']} | {s['oracle_mutants']} / {s['oracle_controls']} | {s['reported_mutants']} / {s['control_alerts']} | {s['assertion']} | {s['exact_location']} | {s['strict_cause']} |"
        )
    text += [
        "",
        "## 판정 기준",
        "",
        f"제품에는 사례 ID, 게임명 메타데이터, 정답 경로, 원인 분류를 전달하지 않았다. 새 격리 프로세스가 빈 디렉터리에서 두 YAML만 표준 입력으로 받았다. 기준과 후보의 모든 배우·상태·기여·보상 필드 이름을 그대로 대응시켰다. 제품은 깊이 8, 상태 12,000개, 3초의 한도로 검색했다. 탐지 출력 {o['replayed']}건의 양쪽 경로를 동결한 후 독립 oracle이 처음부터 각 행동의 허용·거부, 각 단계의 모든 배우별 상태·원장·보상·종료 여부를 다시 계산했다. 별도 BFS가 동일한 깊이 및 상태 한도, 시간 10초에서 첫 도달 차이의 길이를 대조했다.",
        "",
        f"후보만 허용한 이동 {o['candidate_only']}건, 기준만 허용한 이동 {o['reference_only']}건을 확인했다. 판정별 건수는 {key(o['statuses'])}이며 독립 탐색 종료 사유는 {key(o['oracle_statuses'])}다. 정상 대조군의 도달 차이도 원래 정상 분모에 그대로 남겼다. 정상 사례에는 공개 기준과 다른 정당한 변형이 들어갈 수 있어 기준과 실제로 달라도 결함 경고의 오탐으로 집계한다.",
        "",
        "봉인 조건 재현은 제품이 선택한 바로 그 경로에서 원래 정답의 조건이 후보에서 참이고 기준에서 거짓인 경우다. 필드 일치는 후보 위치의 action 인덱스를 안정된 ID로 변환한 후 정답 편집 경로와 완전 동일해야 한다. 두 조건을 함께 만족하는 열이 이 모드의 엄격한 원인 지표다. 기존 후보 단독 모드의 원인 재현 33/100 및 정상 오탐 0/50은 별도로 유지된다. 후보 단독 모드는 정상 기준을 받지 않으며 기존의 보고 종류별 원인 검사와 F1을 사용한다. 이 비교 실행은 자동 수정을 평가하지 않는다.",
        "",
        "## 재현",
        "",
        "```sh",
        ".venv/bin/python benchmarks/reference_run.py --out /tmp/rulebreak-reference --report /tmp/rulebreak-reference.md",
        "```",
        "",
        f"작업 트리를 고정해 복사한 Python 백엔드 SHA-256은 `{info['python_backend_sha256']}`다. 전체 입력 쌍의 지문은 `{info['input_pair_set_sha256']}`이다. Python {info['python']}, {info['system']} {info['machine']}에서 제품 처리 시간 P95는 {info['elapsed_ms']['p95']}ms, 프로세스 최대 RSS P95는 {info['rss_bytes']['p95']}바이트였다. 시간과 RSS는 환경에 따라 달라질 수 있다. 코드와 압축 증거의 해시는 [실행 요약](../results/reference-mode/summary.json)에 있다. [원본 응답](../results/reference-mode/outputs.json.gz) · [오프라인 채점 행](../results/reference-mode/grades.json.gz) · [기존 단일 입력 결과](metrics.md)",
        "",
    ]
    return "\n".join(text)
