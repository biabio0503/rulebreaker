"""Freeze the public offline draft for each original primary game clause and independently grade it."""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# This historical primary corpus is fixed. Do not discover or load other games.
PRIMARY = (
    "catan",
    "connect-four",
    "coup",
    "lost-cities",
    "love-letter",
    "monopoly",
    "othello",
    "six-nimmt",
    "splendor",
    "uno",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def public_inputs():
    clauses = {}
    for game in PRIMARY:
        g = json.loads((HERE / "games" / game / "reference.json").read_bytes())
        if len(g["prose_inputs"]) != 2:
            raise ValueError("Expected two public inputs for each historical game")
        for j, text in enumerate(g["prose_inputs"], 1):
            clauses[f"{game}-{j}"] = {
                "sentence": text,
                "source": g["source"],
                "game": game,
            }
    return clauses


def freeze(folder):
    clauses = public_inputs()
    raw = {}
    code = hashlib.sha256()
    with tempfile.TemporaryDirectory(prefix="rulebreak-language-") as tmp:
        cwd = Path(tmp) / "empty"
        cwd.mkdir()
        backend = Path(tmp) / "backend"
        for f in sorted((ROOT / "backend/rulebreak").rglob("*.py")):
            name = f.relative_to(ROOT / "backend")
            data = f.read_bytes()
            dest = backend / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            code.update(str(name).encode() + b"\0" + data)
        for ident, entry in clauses.items():
            run = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(HERE / "language_semantic_worker.py"),
                    str(backend),
                ],
                cwd=cwd,
                env={"PATH": os.defpath, "LANG": "C"},
                input=json.dumps(entry["sentence"]),
                text=True,
                capture_output=True,
                timeout=12,
                check=True,
            )
            raw[ident] = json.loads(run.stdout)
    folder.mkdir(parents=True, exist_ok=True)
    packed = gzip.compress(
        json.dumps(
            raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode(),
        mtime=0,
    )
    (folder / "drafts.json.gz").write_bytes(packed)
    proof = {
        "cases": len(raw),
        "input_hashes": {k: sha(v["sentence"].encode()) for k, v in clauses.items()},
        "backend_sha256": code.hexdigest(),
        "drafts_sha256": sha(packed),
        "worker_sha256": sha((HERE / "language_semantic_worker.py").read_bytes()),
    }
    (folder / "freeze.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(f"Frozen {len(raw)} original clause outputs")


def grade(folder):
    from language_clause_checks import inspect_candidate

    proof = json.loads((folder / "freeze.json").read_bytes())
    packed = (folder / "drafts.json.gz").read_bytes()
    if sha(packed) != proof["drafts_sha256"]:
        raise ValueError("Frozen drafts changed")
    raw = json.loads(gzip.decompress(packed))
    criteria_path = HERE / "results/language-semantic/clause-criteria.json"
    criteria = json.loads(criteria_path.read_bytes())
    clauses = public_inputs()
    if (
        raw.keys() != clauses.keys()
        or {k: sha(v["sentence"].encode()) for k, v in clauses.items()}
        != proof["input_hashes"]
    ):
        raise ValueError("Primary input identities changed")
    rows = {}
    for ident, entry in clauses.items():
        game = entry["game"]
        candidates = []
        for c in raw[ident]["candidates"]:
            probe_error = None
            try:
                tests = inspect_candidate(game, c)
            except (ValueError, KeyError, IndexError) as exc:
                tests = []
                probe_error = f"{type(exc).__name__}: an independent mapping or executable model could not be verified."
            behavior = bool(tests) and all(t["passed"] for t in tests)
            # The frozen Love Letter output uses only specified/other for *both*
            # role and card. No returned DSL identifiers or span-to-value mappings
            # attach those abstract values to Prince and Princess respectively.
            terms = c["source"].lower().replace("princess", "공주")
            binds_cause = "prince" in terms or "왕자" in terms
            binds_card = "공주" in terms
            bindings_missing = (
                game == "love-letter"
                and "specified" in terms
                and not (binds_cause and binds_card)
            )
            candidates.append(
                {
                    "candidate_sha256": c["sha256"],
                    "behavior_verified": behavior,
                    "grounded": behavior and not bindings_missing,
                    "requires_named_binding": bindings_missing,
                    "probes": tests,
                    "probe_error": probe_error,
                }
            )
        status = (
            "VERIFIED"
            if any(c["grounded"] for c in candidates)
            else "CONDITIONAL_BINDING"
            if any(c["behavior_verified"] for c in candidates)
            else "UNSUPPORTED"
            if not candidates
            else "INCONCLUSIVE"
        )
        rows[ident] = {
            **entry,
            "criteria": criteria["criteria"][game],
            "status": status,
            "candidates": candidates,
        }
    counts = {
        k: sum(r["status"] == k for r in rows.values())
        for k in ("VERIFIED", "CONDITIONAL_BINDING", "UNSUPPORTED", "INCONCLUSIVE")
    }
    info = {
        "n": len(rows),
        "statuses": counts,
        "candidate_sentences": sum(bool(r["candidates"]) for r in rows.values()),
        "semantic_with_explicit_assumed_bindings": sum(
            any(c["behavior_verified"] for c in r["candidates"]) for r in rows.values()
        ),
        "tests": sum(len(c["probes"]) for r in rows.values() for c in r["candidates"]),
        "passed_tests": sum(
            t["passed"]
            for r in rows.values()
            for c in r["candidates"]
            for t in c["probes"]
        ),
        "backend_sha256": proof["backend_sha256"],
        "drafts_sha256": proof["drafts_sha256"],
        "criteria_sha256": sha(criteria_path.read_bytes()),
        "scorer_sha256": sha(Path(__file__).read_bytes()),
        "probe_sha256": sha((HERE / "language_clause_checks.py").read_bytes()),
    }
    results = gzip.compress(
        json.dumps(
            rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode(),
        mtime=0,
    )
    (folder / "grades.json.gz").write_bytes(results)
    info["grades_sha256"] = sha(results)
    (folder / "summary.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--regrade",
        action="store_true",
        help="independently grade previously frozen outputs",
    )
    args = ap.parse_args()
    if not args.regrade:
        freeze(args.out)
    grade(args.out)
