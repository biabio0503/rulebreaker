"""Freeze reference-assisted repair outputs, then grade proposed sources in the evaluation process."""

import argparse
import gzip
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml
from build import edited
from oracle import Reference
from reference_run import HERE, ROOT, SPLITS, archive, records, sha
from reference_score import frame, independent_distance, key
from score import assess_candidate


def frozen_worker(candidate, reference, backend, cwd):
    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(HERE / "reference_repair_worker.py"),
                str(backend),
            ],
            input=json.dumps({"candidate": candidate, "reference": reference}),
            text=True,
            capture_output=True,
            check=False,
            cwd=cwd,
            timeout=18,
            env={"PATH": os.defpath, "LANG": "C"},
        )
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "candidates": []}
    if proc.returncode:
        return {
            "status": "ERROR",
            "exit_code": proc.returncode,
            "error": proc.stderr[-1000:],
            "candidates": [],
        }
    return json.loads(proc.stdout)


def trace(oracle, moves):
    states, allowed = oracle.replay(moves)
    return [frame(oracle, s) for s in states], allowed


def check_protected(fixed, original, control):
    """Replay one sealed legitimate position with its independently authored starting options."""
    try:
        variant = Reference(edited(fixed.model, control["edits"])[0])
        sealed = Reference(edited(original.model, control["edits"])[0])
        word = control["witness"]
        states, allowed = variant.replay(word)
        return (
            key(states) == key(control["reference_states"])
            and key(allowed) == key(control["reference_decisions"])
            and key(trace(variant, word)) == key(trace(sealed, word))
            and variant.check(word, control["check"])
        )
    except (KeyError, ValueError, IndexError, StopIteration):
        return False


def grade(case, output, baseout, source, reference, controls):
    c, r = Reference(yaml.safe_load(source)), Reference(yaml.safe_load(reference))
    before = output.get("baseline", {})
    cross = all(
        key(before.get(k)) == key(baseout.get(k))
        for k in ("status", "reason", "witness", "candidate_hash", "reference_hash")
    )
    row = {
        "id": case["id"],
        "game": case["game"],
        "split": case["split"],
        "role": case["role"],
        "repair_status": output["status"],
        "baseline_reproduced": cross,
        "initial_difference": key(c.initial) != key(r.initial),
        "proposed": bool(output["candidates"]),
        "candidates": [],
    }
    for cand in output["candidates"]:
        fixed = Reference(yaml.safe_load(cand["source"]))
        equivalent, collateral, complete = assess_candidate(
            r, c, fixed, depth=8, limit=12000
        )
        distance, bfs = independent_distance(fixed, r)
        own_distance, own_bfs = independent_distance(fixed, c)
        original_word = case["witness"]
        sealed_equal = key(trace(fixed, original_word)) == key(trace(c, original_word))
        ceases = not fixed.check(original_word, case["check"])
        protected = [check_protected(fixed, r, control) for control in controls]
        compatible = (
            equivalent
            and complete
            and not collateral
            and bfs in {"closure", "depth_limit"}
        )
        row["candidates"].append(
            {
                "digest": cand["digest"],
                "historical_equivalent": equivalent,
                "historical_collateral": collateral,
                "historical_complete": complete,
                "reference_oracle_distance": distance,
                "reference_oracle_status": bfs,
                "original_oracle_distance": own_distance,
                "original_oracle_status": own_bfs,
                "original_scenario_frames_equal": sealed_equal,
                "original_assertion_ceases": ceases,
                "control_scenarios_passed": sum(protected),
                "control_scenarios_total": len(protected),
                "strict_mutant_success": case["role"] == "mutant"
                and compatible
                and ceases
                and len(protected) == 5
                and all(protected),
            }
        )
    return row


def summarize(rows):
    mutants = [r for r in rows if r["role"] == "mutant"]
    controls = [r for r in rows if r["role"] == "control"]
    candidates = [c for r in rows for c in r["candidates"]]

    def cases_with(group, predicate):
        return sum(any(predicate(c) for c in r["candidates"]) for r in group)

    return {
        "mutants": len(mutants),
        "controls": len(controls),
        "baseline_reproduced": sum(r["baseline_reproduced"] for r in rows),
        "mutants_with_proposal": sum(r["proposed"] for r in mutants),
        "historical_verified_mutants": cases_with(
            mutants,
            lambda c: (
                c["historical_equivalent"]
                and c["historical_complete"]
                and not c["historical_collateral"]
            ),
        ),
        "strict_verified_mutants": cases_with(
            mutants, lambda c: c["strict_mutant_success"]
        ),
        "normal_with_proposal": sum(r["proposed"] for r in controls),
        "normal_rules_changed": cases_with(
            controls, lambda c: c["original_oracle_distance"] is not None
        ),
        "normal_sealed_trace_changed": cases_with(
            controls, lambda c: not c["original_scenario_frames_equal"]
        ),
        "normal_sealed_assertion_lost": cases_with(
            controls, lambda c: c["original_assertion_ceases"]
        ),
        "initial_difference_mutants": sum(r["initial_difference"] for r in mutants),
        "candidate_count": len(candidates),
        "new_reference_regression": sum(c["historical_collateral"] for c in candidates),
        "incomplete_assessment": sum(
            not c["historical_complete"]
            or c["reference_oracle_status"] in {"timeout", "state_limit"}
            for c in candidates
        ),
        "verified_protective_paths": sum(
            c["control_scenarios_passed"] for r in mutants for c in r["candidates"]
        ),
        "protective_paths": sum(
            c["control_scenarios_total"] for r in mutants for c in r["candidates"]
        ),
        "statuses": dict(Counter(r["repair_status"] for r in rows)),
    }


def report(info):
    o = info["overall"]
    lines = [
        "# 정상 기준을 입력받은 수정 후보의 독립 평가",
        "",
        f"사용자가 제공한 기준 규칙과 후보를 비교해 실제 수정 후보를 요청했다. 결함 {o['mutants']}건 중 {o['strict_verified_mutants']}건에서 원래 봉인 조건 해소, 기준 모델과의 동작 일치, 해당 게임의 정상 보호 경로 5개 보존을 확인했다. 정상 대조군에도 {o['normal_with_proposal']}/{o['controls']}건에서 수정이 제안됐다.",
        "",
        "| 분할 | 결함 / 정상 | 결함에 제안 | 기존 동등성 검사 통과 | 결함 해소 및 5개 경로 통과 | 정상에 제안 | 정상 모델 동작 변경 | 정상 사례의 원래 증인 변화 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, s in [*info["by_split"].items(), ("전체", o)]:
        lines.append(
            f"| {name} | {s['mutants']} / {s['controls']} | {s['mutants_with_proposal']} | {s['historical_verified_mutants']} | {s['strict_verified_mutants']} | {s['normal_with_proposal']} | {s['normal_rules_changed']} | {s['normal_sealed_trace_changed']} |"
        )
    lines += [
        "",
        "## 해석과 재현",
        "",
        f"별도 격리 프로세스에는 후보와 정상 기준 YAML만 제공했다. 제품 API와 같은 `repair_against` 함수를 호출했고 각 모델에 공개된 행위자별 최초 상태를 보호 조건으로 고정했다. 최초 상태가 기준과 다른 결함은 {o['initial_difference_mutants']}건이다. 최초 상태를 바꾸는 수정은 공개 보호 조건과 충돌할 수 있다. 탐색 깊이 8, 상태 12,000개, 패치 예산 3초, 프로세스 한도 18초를 사용했다. 이전 동결 실행의 검출 상태·증인·양쪽 해시는 {o['baseline_reproduced']}/150건이 일치했다.",
        "",
        f"모든 후보 출력을 먼저 동결했다. 채점기는 ① 기존 `assess_candidate`로 수락 여부·상태 동등성과 새 회귀를 검사하고 ② 별도 전수 열거로 행위자별 종료 조건까지 대조했다. ③ 원래 결함 조건이 사라지는지 확인하고 ④ 같은 게임의 봉인된 정상 5개 국면 설정을 각각 적용해 원래 보호 경로 매 단계의 모든 행위자 상태·종료 여부, 허용·거부 및 최종 조건을 대조했다. 결함 사례에 제안한 후보들의 보호 경로 {o['verified_protective_paths']}/{o['protective_paths']}개가 일치했다. 전체 후보 {o['candidate_count']}개에서 기존 기준 동작에 추가한 회귀 {o['new_reference_regression']}개, 검증 중단 {o['incomplete_assessment']}개였다. 이 수치는 명시한 범위에 대한 측정이다.",
        "",
        f"정상 대조군의 제안으로 원래 봉인 조건을 잃는 사례는 {o['normal_sealed_assertion_lost']}건이다. 공통 기준으로 복원해도 정상적인 다른 설정이나 진행 방식을 지울 수 있다. 이 모드의 수정에는 참조 모델이 제공되므로 규칙 단독 모드 자동 수정 성적과 별도다. 어떤 수정도 실제 사용자 프로젝트에 적용하지 않았다.",
        "",
        "```sh",
        ".venv/bin/python benchmarks/reference_repair_run.py --out /tmp/rulebreak-reference-repair --report /tmp/rulebreak-reference-repair.md",
        "```",
        "",
        f"동결한 Python 소스 SHA-256은 `{info['python_backend_sha256']}`이다. [실행 요약](../results/reference-repair/summary.json) · [후보 원본 응답](../results/reference-repair/outputs.json.gz) · [독립 채점 행](../results/reference-repair/grades.json.gz) · [기준 검출 결과](reference-mode.md)",
        "",
    ]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--report", type=Path)
    p.add_argument(
        "--regrade",
        action="store_true",
        help="recheck the archived proposal output without running the product",
    )
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source_run = HERE / "results/reference-mode"
    original = json.loads((source_run / "summary.json").read_bytes())
    sealed = (source_run / "outputs.json.gz").read_bytes()
    if sha(sealed) != original["outputs_sha256"]:
        raise ValueError("First reference-mode outputs changed")
    baseline = json.loads(gzip.decompress(sealed))
    cases = records()
    inputs = {}
    for case in cases:
        cid = case["id"]
        c = (HERE / "mutations" / f"{cid}.yaml").read_text()
        r = (HERE / "games" / case["game"] / "model.yaml").read_text()
        if {"candidate": sha(c.encode()), "reference": sha(r.encode())} != baseline[
            cid
        ]["source_sha256"]:
            raise ValueError("Frozen pair identity changed")
        inputs[cid] = (c, r)
    if args.regrade:
        existing = json.loads((args.out / "summary.json").read_bytes())
        packed = (args.out / "outputs.json.gz").read_bytes()
        raw_hash = sha(packed)
        if (
            raw_hash != existing["outputs_sha256"]
            or existing["baseline_outputs_sha256"] != original["outputs_sha256"]
        ):
            raise ValueError("Archive identity changed before regrading")
        raw = json.loads(gzip.decompress(packed))
        if raw.keys() != inputs.keys():
            raise ValueError("Incomplete frozen proposal set")
        backend_hash = existing["python_backend_sha256"]
    else:
        raw = {}
        with tempfile.TemporaryDirectory(prefix="board-ref-repair-") as tmp:
            backend = Path(tmp) / "backend"
            cwd = Path(tmp) / "empty"
            cwd.mkdir()
            code = hashlib.sha256()
            for file in sorted((ROOT / "backend/rulebreak").rglob("*.py")):
                path = file.relative_to(ROOT / "backend")
                data = file.read_bytes()
                copy = backend / path
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(data)
                code.update(str(path).encode() + b"\0" + data)
            backend_hash = code.hexdigest()
            for cid, (c, r) in inputs.items():
                raw[cid] = frozen_worker(c, r, backend, cwd)
        raw_hash = archive(args.out / "outputs.json.gz", raw)
    print(
        f"Frozen {len(raw)} proposal responses before independent grading.", flush=True
    )
    rows = []
    for c in cases:
        controls = [
            r
            for r in cases
            if r["role"] == "control"
            and r["game"] == c["game"]
            and r["split"] == c["split"]
        ]
        if len(controls) != 5:
            raise ValueError("Expected five sealed protective controls per game")
        rows.append(
            grade(c, raw[c["id"]], baseline[c["id"]], *inputs[c["id"]], controls)
        )
    grades_hash = archive(args.out / "grades.json.gz", rows)
    info = {
        "schema_version": 1,
        "python": platform.python_version(),
        "platform": platform.system(),
        "machine": platform.machine(),
        "python_backend_sha256": backend_hash,
        "baseline_outputs_sha256": original["outputs_sha256"],
        "input_pair_set_sha256": original["input_pair_set_sha256"],
        "outputs_sha256": raw_hash,
        "grades_sha256": grades_hash,
        "files_sha256": {
            str(f.relative_to(ROOT)): sha(f.read_bytes())
            for f in [
                Path(__file__).resolve(),
                HERE / "reference_repair_worker.py",
                HERE / "reference_score.py",
                HERE / "score.py",
                HERE / "worker.py",
                HERE / "oracle.py",
                HERE / "build.py",
                HERE / "reference_run.py",
            ]
        },
        "overall": summarize(rows),
        "by_split": {
            s: summarize([r for r in rows if r["split"] == s]) for s in SPLITS
        },
    }
    (args.out / "summary.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    )
    if args.report:
        args.report.write_text(report(info))
    print(json.dumps(info["overall"], ensure_ascii=False))


if __name__ == "__main__":
    main()
