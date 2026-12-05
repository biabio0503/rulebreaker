"""Run a blocked, paired ablation from immutable git backend trees."""

import argparse
import gzip
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
INPUT_HASH = "865f35480fc77b787cf6ae5f460cb8c088c72ddadc86974f7f247036c4f35d9d"
FEATURES = ("cause", "symmetry", "coverage", "resource", "review", "graph")
BEFORE = "885dd6f"
PHASE7 = "4bbfde0"
HISTORICAL = "ceb8405"


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def candidate_delta(old, newer, destination):
    """Merge only Phase 8 product edits onto the frozen pre-Phase-7 backend."""
    files = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", old, newer, "--", "backend"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    info = {}
    for name in files:
        path = destination / name
        before = subprocess.run(
            ["git", "show", f"{old}:{name}"], cwd=ROOT, capture_output=True, check=False
        )
        after = subprocess.run(
            ["git", "show", f"{newer}:{name}"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        if before.returncode:
            assert not path.exists() and not after.returncode
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(after.stdout)
        elif after.returncode:
            assert path.read_bytes() == before.stdout
            path.unlink()
            info[name] = None
            continue
        else:
            with tempfile.TemporaryDirectory() as tmp:
                base_file = Path(tmp) / "base"
                new_file = Path(tmp) / "new"
                base_file.write_bytes(before.stdout)
                new_file.write_bytes(after.stdout)
                merge = subprocess.run(
                    [
                        "git",
                        "merge-file",
                        "-p",
                        "-L",
                        "pre7",
                        "-L",
                        "phase7",
                        "-L",
                        "final",
                        path,
                        base_file,
                        new_file,
                    ],
                    check=False,
                    capture_output=True,
                )
                contents = merge.stdout
                if merge.returncode:
                    # Phase 7 moved proof publication into the inner loop. Keep
                    # pre-7 publication, then apply Phase 8 completeness checks.
                    assert merge.returncode == 1 and name.endswith("/cause_analysis.py")
                    prefix, conflict = contents.split(b"<<<<<<< pre7\n")
                    left, alternatives = conflict.split(b"=======\n")
                    right, suffix = alternatives.split(b">>>>>>> final\n")
                    tail = b"        result.complete = bool(minimal)\n        if not minimal:\n"
                    assert left.startswith(
                        b"        for family, proof in minimal:\n"
                    ) and left.endswith(tail)
                    assert (
                        b"result.complete = bool(minimal) and domains_complete" in right
                    )
                    contents = prefix + left.removesuffix(tail) + right + suffix
                path.write_bytes(contents)
        info[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return info


def grade(rows, features, after7):
    """Counter and witness expectations fixed independently of product output."""
    main = {
        k: [w for w in r["witnesses"] if w["certainty"] == "CONFIRMED"]
        for k, r in rows.items()
    }
    assert {k: [w["id"] for w in v] for k, v in main.items()} == {
        "fault": ["safety"],
        "normal": [],
        "exchange": [],
        "family": [],
        "junction": [],
        "grounded": ["allowed_choice"],
        "writer": ["recorded"],
    }
    checked = [w for r in rows.values() for w in r["witnesses"]]
    checked.append(rows["grounded"]["grounded"])
    assert rows["grounded"]["grounded"]["first"] == (2 if after7 else 1)
    assert rows["grounded"]["grounded"]["moves"][-1]["params"] == {"variant": True}
    risks = [
        w for w in rows["fault"]["witnesses"] if w["certainty"] == "POTENTIAL_RISK"
    ]
    assert len(risks) == int("symmetry" in features) and not rows["normal"]["witnesses"]
    assert all(w["moves"][-1]["action"] == "slide" for w in rows["fault"]["witnesses"])
    if "cause" in features:
        proof = rows["writer"]["cause"]
        assert proof["complete"] and [
            x["path"] for g in proof["minimal_sets"] for x in g
        ] == [["actions", 0, "effects", 0, "value"]]
        assert proof["interventions"][0]["edits"][0]["after"] is True
    if "coverage" in features:
        for key, status in (("fault", "violated"), ("normal", "exercised")):
            duties = rows[key]["coverage"]
            assert (
                duties["unused"]["status"] == "vacuous"
                and duties["unused"]["applications"] == 0
            )
            assert duties["safety"]["status"] == status
    if "resource" in features:
        (w,) = rows["exchange"]["resource"]
        assert w["weights"] == {"bag": 2, "box": 1} and w["difference"] == 2
        assert set(w["support"]) == {"take", "give"}
        assert w["witness"]["certainty"] == "POTENTIAL_RISK"
        checked.append(w["witness"])
    if "review" in features:
        (s,) = rows["family"]["review"]
        (risk,), (hit,) = s["risks"], s["adopted"]
        assert (
            s["action"] == "post"
            and risk["certainty"] == "POTENTIAL_RISK"
            and hit["certainty"] == "CONFIRMED"
        )
        assert risk["moves"] == hit["moves"] and risk["moves"][-1]["params"] == {
            "lot": True
        }
        checked.extend((risk, hit))
    if "graph" in features:
        graph = rows["junction"]["graph"]
        assert (
            graph["complete"]
            and graph["states"] == 4
            and graph["closed"] == [["orbit"]]
        )
        assert graph["targets"][0]["status"] == "reachable"
    assert all(w["replayed"] for w in checked)
    return {
        "confirmed_models": sum(bool(v) for v in main.values()),
        "base_normal_false_confirmed": len(main["normal"]),
        "grounded_correct": int(rows["grounded"]["grounded"]["first"] == 2),
        "symmetry_target": len(risks),
        "resource_target": len(rows["exchange"].get("resource", [])),
        "approved_witness": len(rows["family"].get("review", [])),
        "graph_report": int("graph" in features),
        "cause_proof": int("cause" in features),
        "coverage_statuses": 4 if "coverage" in features else 0,
        "replayed": len(checked),
    }


def execute(folder, features, inputs):
    output = subprocess.check_output(
        [sys.executable, HERE / "worker.py", *features],
        input=inputs,
        cwd=folder,
        env={
            **os.environ,
            "PYTHONPATH": str(folder / "backend"),
            "PYTHONHASHSEED": "0",
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )
    return json.loads(output)


def wide_control(inputs, folders, candidate, repeats):
    entry = json.loads(inputs)["writer"]
    model = entry["model"]
    model["state"]["reading"] = {"type": "int", "min": 0, "max": 97, "initial": 0}
    model["actions"][0]["effects"] = [{"set": "reading", "value": 0}]
    entry["properties"][0]["expect"] = "post_reading == 19"
    data = json.dumps({"writer": entry}).encode()
    results = []
    arms = [BEFORE, PHASE7, "hybrid", candidate]
    for r in range(repeats):
        for rev in arms if r % 2 == 0 else reversed(arms):
            result = execute(folders[rev], ["cause"], data)
            row = result["rows"]["writer"]
            proof = row["cause"]
            assert not proof["complete"] and "value_domain_limit" in proof["scope"]
            assert row["witnesses"][0]["replayed"]
            expected = rev in {"hybrid", candidate}
            assert bool(proof["minimal_sets"]) == expected
            if expected:
                (fix,) = proof["interventions"]
                (edit,) = fix["edits"]
                assert edit["path"] == ["actions", 0, "effects", 0, "value"]
                assert int(edit["after"]) == 19 and fix["protected_scenarios"] > 0
            results.append({"revision": rev, "repeat": r + 1, "result": result})
    return {"inputs_sha256": hashlib.sha256(data).hexdigest(), "rows": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    if args.runs < 3:
        parser.error("At least three replicates are required")
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        parser.error("Choose an empty results directory")
    inputs = (HERE / "models.json").read_bytes()
    assert hashlib.sha256(inputs).hexdigest() == INPUT_HASH
    arms = [
        ("historical", HISTORICAL, (), False),
        ("off", BEFORE, (), False),
        *((f"only-{f}", BEFORE, (f,), False) for f in FEATURES),
        ("only-phase7", PHASE7, (), True),
        ("full", args.candidate, FEATURES, True),
        *(
            (f"without-{f}", args.candidate, tuple(k for k in FEATURES if k != f), True)
            for f in FEATURES
        ),
        ("without-phase7", "hybrid", FEATURES, False),
        ("without-phase7-and-phase8", BEFORE, FEATURES, False),
        ("without-phase8", PHASE7, FEATURES, True),
    ]
    raw = []
    packets = {}
    exact = {}
    with tempfile.TemporaryDirectory() as tmp:
        folders = {}
        for _, rev, _, _ in arms:
            if rev in folders:
                continue
            if rev == "hybrid":
                folder = Path(tmp) / "hybrid"
                folder.mkdir()
                archive = subprocess.check_output(
                    ["git", "archive", BEFORE, "backend"], cwd=ROOT
                )
                subprocess.run(
                    ["tar", "xf", "-", "-C", folder], input=archive, check=True
                )
                merged = candidate_delta(PHASE7, args.candidate, folder)
                exact[rev] = f"{exact[BEFORE]} + Phase 8 delta {digest(merged)}"
                folders[rev] = folder
                continue
            exact[rev] = subprocess.check_output(
                ["git", "rev-parse", "--verify", rev + "^{commit}"], cwd=ROOT, text=True
            ).strip()
            folder = Path(tmp) / exact[rev]
            if not folder.exists():
                folder.mkdir()
                archive = subprocess.check_output(
                    ["git", "archive", exact[rev], "backend"], cwd=ROOT
                )
                subprocess.run(
                    ["tar", "xf", "-", "-C", folder], input=archive, check=True
                )
            folders[rev] = folder
        for r in range(args.runs):
            order = (
                arms
                if r % 3 == 0
                else list(reversed(arms))
                if r % 3 == 1
                else arms[len(arms) // 2 :] + arms[: len(arms) // 2]
            )
            for name, rev, features, after7 in order:
                folder = folders[rev]
                start = perf_counter_ns()
                result = execute(folder, features, inputs)
                wall = (perf_counter_ns() - start) / 1e6
                rows = result.pop("rows")
                grade_result = grade(rows, features, after7)
                packed = digest(rows)
                packets.setdefault(packed, rows)
                raw.append(
                    {
                        "arm": name,
                        "revision": exact[rev],
                        "features": list(features),
                        "repeat": r + 1,
                        "wall_ms": wall,
                        "product_ms": sum(result["ms"].values()),
                        "packet": packed,
                        "grade": grade_result,
                        **result,
                    }
                )
        wide = wide_control(inputs, folders, args.candidate, args.runs)
    summary = {}
    for name, *_ in arms:
        group = [r for r in raw if r["arm"] == name]
        assert len({r["packet"] for r in group}) == 1, name
        vals = [r["product_ms"] for r in group]
        summary[name] = {
            "revision": group[0]["revision"],
            "features": group[0]["features"],
            "grade": group[0]["grade"],
            "packet": group[0]["packet"],
            "median_ms": statistics.median(vals),
            "range_ms": [min(vals), max(vals)],
            "max_rss_mib": max(r["rss_mib"] for r in group),
        }
    info = {
        "inputs_sha256": INPUT_HASH,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "phase8_delta_on_pre7": merged,
        "runs_per_arm": args.runs,
        "models": 7,
        "conditions": len(arms),
        "summary": summary,
    }
    (args.out / "summary.json").write_text(json.dumps(info, indent=2) + "\n")
    for filename, data in (("measurements", raw), ("packets", packets), ("wide", wide)):
        (args.out / (filename + ".json.gz")).write_bytes(
            gzip.compress(json.dumps(data).encode(), mtime=0)
        )


if __name__ == "__main__":
    main()
