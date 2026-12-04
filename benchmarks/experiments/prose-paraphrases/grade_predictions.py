"""Independently grade the frozen HTTP responses from each trial; print only aggregates."""

import argparse
import ast
import gzip
import hashlib
import json
from pathlib import Path

from score_protocol import aggregate, evaluate


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--historical", type=Path, required=True)
    p.add_argument("--outputs", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    a = p.parse_args()
    folder = Path(__file__).resolve().parent
    sealed = (folder / "design-oracle-seal.txt").read_bytes()
    executable = (folder / "design_oracle.py").read_bytes()
    required = {
        "design-oracle-seal.txt": "1c9895d586a8009a64deffeebe45f509f547a1d65094e783fd64c40a8e662e0d",
        "score-protocol-seal.txt": "bf9f63540cc98a72dd8d238b30b9265a0825dbc5e46c0483fef47a6ad6d53295",
        "historical_witnesses.py": "d3c30b6c3ab1c055ada2b1c225988c585cc534802275f4148be750da63fce00f",
    }
    if any(
        hashlib.sha256((folder / filename).read_bytes()).hexdigest() != expected
        for filename, expected in required.items()
    ):
        raise ValueError("The precommitted evaluation protocol changed")

    def normalized_grader(path):
        ast_nodes = ast.parse(path.read_bytes()).body
        imports = sorted(
            ast.dump(n)
            for n in ast_nodes
            if isinstance(n, (ast.Import, ast.ImportFrom))
        )
        definitions = [
            ast.dump(n)
            for n in ast_nodes
            if not isinstance(n, (ast.Import, ast.ImportFrom))
        ]
        return imports, definitions

    if normalized_grader(folder / "score-protocol-seal.txt") != normalized_grader(
        folder / "score_protocol.py"
    ):
        raise ValueError(
            "The executed grading logic diverges from the frozen scoring contract"
        )
    if ast.dump(ast.parse(sealed)) != ast.dump(ast.parse(executable)):
        raise ValueError("The executable oracle and precommitted rules differ")
    if (
        hashlib.sha256(a.inputs.read_bytes()).hexdigest()
        != "dd199ca3f5a52ad5b95d8a2c6321cd1d89f1a359729ed3a3dece7b7edadbb780"
    ):
        raise ValueError("The precommitted independent inputs changed")
    data = json.loads(gzip.decompress(a.outputs.read_bytes()))
    if data["new_inputs_sha256"] != hashlib.sha256(a.inputs.read_bytes()).hexdigest():
        raise ValueError("Prediction inputs and frozen texts do not match")
    cases = json.loads(a.inputs.read_bytes())
    prior = json.loads(a.historical.read_bytes())
    if set(data["outputs"]) != {
        *(f"new/{x['case']}" for x in cases),
        *(f"historical/{x['id']}" for x in prior),
    }:
        raise ValueError("Missing/extra frozen responses")
    nr = [evaluate(c, data["outputs"][f"new/{c['case']}"]) for c in cases]
    old = [
        evaluate(c, data["outputs"][f"historical/{c['id']}"], historic=True)
        for c in prior
    ]
    info = {
        "revision": data["revision"],
        "backend_sha256": data["backend_sha256"],
        "predictions_sha256": hashlib.sha256(a.outputs.read_bytes()).hexdigest(),
        "new": aggregate(nr),
        "prior_eight": aggregate(old),
        "languages": {
            v: aggregate([r for r in nr if r["language"] == v]) for v in ["ko", "en"]
        },
        "styles": {
            v: aggregate([r for r in nr if r["style"] == v])
            for v in ["direct", "paraphrase"]
        },
        "families_fully_matched": sum(
            all(r["success"] for r in nr if r["family"] == f)
            for f in {r["family"] for r in nr if r["specified"]}
        ),
    }
    a.report.write_text(
        json.dumps(
            {**info, "new_rows": nr, "prior_rows": old}, ensure_ascii=False, indent=2
        )
        + "\n"
    )
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
