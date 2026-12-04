"""Exercise both interpretations of a new bounded track through the fixed public API."""

import argparse
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REV = "79ffe3e599419e61a9d0a54bb753056b5f476cd4"


def run(client, original):
    def post(route, payload):
        response = client.post("/api/v1/" + route, json=payload)
        response.raise_for_status()
        return response.json()

    def draft(text):
        return post("draft", {"text": text, "provider": "template"})

    base, unknown = original["base"], original["unknown"]
    before = draft(base)
    policies = before["clarification_clauses"]
    assert (
        not before["candidates"]
        and before["requires_confirmation"]
        and before["questions"]
    )
    assert len(set(policies)) == len(original["two_decisions"]) == 2
    before_unknown = draft(base + " " + unknown)
    assert (
        not before_unknown["candidates"] and not before_unknown["clarification_clauses"]
    )
    assert client.get("/api/v1/projects").json() == []
    results = {}
    for clause in policies:
        text = base + " " + clause
        selected = draft(text)
        assert (
            len(selected["candidates"]) == 1 and not selected["clarification_clauses"]
        )
        unresolved = draft(text + " " + unknown)
        assert not unresolved["candidates"] and not unresolved["clarification_clauses"]
        deny = "할 수 없다" in clause
        policy = "overshoot_denied" if deny else "stop_at_finish"
        project = post("projects", {"name": policy})
        rev = post(
            "projects/" + project["id"] + "/revisions",
            {"parent_id": None, "source": selected["candidates"][0]["source"]},
        )

        def simulate(ids, revision_id=rev["id"]):
            trace = post(
                "simulate",
                {
                    "revision_id": revision_id,
                    "moves": [{"actor": "p1", "action": a} for a in ids],
                },
            )
            frames = [
                trace["initial"]["p1"]["state"],
                *(s["after"]["state"] for s in trace["steps"]),
            ]
            return {
                "moves": ids,
                "positions": [s["position"] for s in frames],
                "finished": [s["finished"] for s in frames],
                "winners": [s["winner"] for s in frames],
                "allowed": [s["allowed"] for s in trace["steps"]],
                "reasons": [s["reason"] for s in trace["steps"]],
            }

        exact = simulate(["advance_5", "advance_4"])
        assert exact["positions"] == original["expected_exact"] and exact[
            "allowed"
        ] == [True, True]
        assert exact["finished"] == [False, False, True] and exact["winners"] == [
            "none",
            "none",
            "p1",
        ]
        moves = (
            ["advance_5", "advance_5", "advance_4", "advance_4"]
            if deny
            else ["advance_5", "advance_5_stop", "advance_4"]
        )
        overshoot = simulate(moves)
        positions = (
            original["expected_denied"] + [11] if deny else original["expected_stop"]
        )
        assert overshoot["positions"] == positions
        assert overshoot["allowed"] == (
            [True, False, True, False] if deny else [True, True, False]
        )
        assert overshoot["finished"] == [n == 11 for n in positions]
        assert overshoot["winners"] == ["p1" if n == 11 else "none" for n in positions]
        assert overshoot["reasons"][-1] == "TERMINAL"
        results[policy] = {
            "clause": clause,
            "draft": selected,
            "exact": exact,
            "overshoot": overshoot,
            "unknown": unresolved,
        }
    assert set(results) == set(original["two_decisions"])
    return {
        "initial": before,
        "unknown_before_choice": before_unknown,
        "choices": results,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    packed = subprocess.check_output(
        ["git", "archive", REV, "backend", "examples"], cwd=ROOT
    )
    inputs = (HERE / "track-question-input.json").read_bytes()
    with tempfile.TemporaryDirectory(prefix="rulebreak-track-qa-") as tmp:
        checkout = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
            for item in archive:
                if not item.isfile() or ".." in Path(item.name).parts:
                    continue
                dest = checkout / item.name
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(archive.extractfile(item).read())
        sys.path.insert(0, str(checkout / "backend"))
        from rulebreak.api.main import create_app

        with TestClient(
            create_app(checkout / "qa.db"), base_url="http://127.0.0.1:8000"
        ) as client:
            info = run(client, json.loads(inputs))
    doc = {"revision": REV, "input_sha256": hashlib.sha256(inputs).hexdigest(), **info}
    args.out.write_text(
        json.dumps(doc, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        "before",
        len(info["initial"]["candidates"]),
        len(info["initial"]["clarification_clauses"]),
    )
    for key, result in info["choices"].items():
        print(
            key,
            result["overshoot"]["positions"],
            result["overshoot"]["allowed"],
            result["overshoot"]["reasons"][-1],
            len(result["unknown"]["candidates"]),
        )


if __name__ == "__main__":
    main()
