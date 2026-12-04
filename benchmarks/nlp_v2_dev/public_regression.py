"""Re-evaluate the three already published language corpora without editing V1 outputs."""

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "benchmarks"
PROSE = BENCH / "experiments/prose-paraphrases"
NOUN = BENCH / "results/board-round22/noun-audit"
SCORER_COMMIT = "9a7eed93bb7e4161b922174605b6accd7f42be7e"


def archived(tree, revision, paths):
    blob = subprocess.check_output(["git", "archive", revision, "--", *paths], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(blob)) as bundle:
        bundle.extractall(tree, filter="data")


def run(script, *args, env=None):
    subprocess.run([sys.executable, "-B", script, *args], cwd=ROOT, env=env, check=True)


def official_panel(revision, folder):
    recipe = runpy.run_path(
        str(BENCH / "results/language-semantic-dbb731a/reproduce.py")
    )
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        archived(
            tree,
            SCORER_COMMIT,
            [
                *recipe["PROGRAMS"],
                *(f"benchmarks/games/{g}/reference.json" for g in recipe["PRIMARY"]),
            ],
        )
        archived(tree, revision, ["backend"])
        run(
            tree / "benchmarks/language_semantic.py",
            "--out",
            folder,
            env=dict(os.environ, PYTHONPATH=str(tree / "backend")),
        )
    rows = json.loads(gzip.decompress((folder / "grades.json.gz").read_bytes()))
    stats = {lang: {"inputs": 0, "semantic": 0} for lang in ("ko", "en")}
    for row in rows.values():
        lang = "ko" if re.search(r"[가-힣]", row["sentence"]) else "en"
        stats[lang]["inputs"] += 1
        stats[lang]["semantic"] += row["status"] == "VERIFIED"
    return stats


def noun_panel(revision, folder):
    from fastapi.testclient import TestClient

    sys.path.insert(0, str(BENCH))
    auditor = runpy.run_path(str(NOUN / "verify.py"))
    predictions = folder / "nouns.json.gz"
    run(
        PROSE / "freeze_predictions.py",
        "--revision",
        revision,
        "--only-new",
        "--inputs",
        NOUN / "prompts.json",
        "--out",
        predictions,
    )
    frozen = json.loads(gzip.decompress(predictions.read_bytes()))
    assert frozen["revision"] == revision
    if any(row.get("http") != 200 for row in frozen["outputs"].values()):
        raise ValueError("Published noun worker produced an incomplete response")
    outputs = {
        row["response"]["text"]: row["response"] for row in frozen["outputs"].values()
    }
    stats = {}
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        archived(tree, revision, ["backend"])
        sys.path.insert(0, str(tree / "backend"))
        from rulebreak.api.main import create_app

        with TestClient(
            create_app(tree / "audit.db"), base_url="http://127.0.0.1:8000"
        ) as client:
            for group, grade in [
                ("cases", "check_resource"),
                ("discards", "check_discard"),
            ]:
                tally = {
                    lang: {"inputs": 0, "with_model": 0, "semantic": 0, "probes": 0}
                    for lang in ("ko", "en")
                }
                for row in auditor["read"](group + ".json"):
                    lang = row.get("lang", row.get("language"))
                    stat = tally[lang]
                    stat["inputs"] += 1
                    candidates = outputs[row["text"]]["candidates"]
                    if candidates:
                        stat["with_model"] += 1
                        top = candidates[0]
                        project = auditor["post"](
                            client, "projects", {"name": "noun-regression"}
                        )
                        rev = auditor["post"](
                            client,
                            f"projects/{project['id']}/revisions",
                            {"parent_id": None, "source": top["source"]},
                        )
                        try:
                            result = auditor[grade](client, rev["id"], top, row)
                        except (AssertionError, KeyError, ValueError, IndexError):
                            continue
                        stat["semantic"] += 1
                        stat["probes"] += result["action_checks"]
                stats[group] = tally
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", args.revision + "^{commit}"],
        cwd=ROOT,
        text=True,
    ).strip()
    folder = args.out.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    summary = {
        "product": revision,
        "scorer_baseline": SCORER_COMMIT,
        "official": official_panel(revision, folder / "official"),
    }
    run(
        PROSE / "freeze_predictions.py",
        "--revision",
        revision,
        "--inputs",
        PROSE / "cases.json",
        "--out",
        folder / "prose.json.gz",
    )
    run(
        PROSE / "grade_predictions.py",
        "--inputs",
        PROSE / "cases.json",
        "--historical",
        BENCH / "reports/independent-prose-inputs.json",
        "--outputs",
        folder / "prose.json.gz",
        "--report",
        folder / "prose-grades.json",
        env=dict(os.environ, PYTHONPATH=str(BENCH)),
    )
    prose = json.loads((folder / "prose-grades.json").read_bytes())
    summary["free_prose"] = prose["languages"]
    summary["noun_audit"] = noun_panel(revision, folder)
    summary["raw_prediction_hashes"] = {
        name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
        for name in ("official/drafts.json.gz", "prose.json.gz", "nouns.json.gz")
    }
    (folder / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
