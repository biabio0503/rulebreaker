"""Check frozen outputs and replay actual typed payloads from a fixed product checkout."""

import argparse
import gzip
import hashlib
import itertools
import json
import sys
import tempfile
from pathlib import Path

import yaml
from fastapi.testclient import TestClient
from run import historical_backend

HERE = Path(__file__).resolve().parent
REVISION = "6311a5f4632d1283bce12b0be49ef84d4768d533"


def read(name):
    return json.loads((HERE / name).read_bytes())


def frozen(name):
    data = json.loads(gzip.decompress((HERE / name).read_bytes()))
    assert data["revision"] == REVISION
    return {r["response"]["text"]: r for r in data["outputs"].values()}


def post(client, path, data):
    r = client.post("/api/v1/" + path, json=data)
    r.raise_for_status()
    return r.json()


def play(client, revision, moves):
    return post(client, "simulate", {"revision_id": revision, "moves": moves})


def move(actor, action, params=None):
    return {"actor": actor, "action": action, "params": params or {}}


def check_resource(client, revision, candidate, entry):
    doc = yaml.safe_load(candidate["source"])
    actor = doc["actors"][0]
    # Bind amounts using independently observed initial deltas, not the action names.
    actions = {}
    for a in doc["actions"]:
        first = play(client, revision, [move(actor, a["id"])])["steps"][0]
        fields = [
            k
            for k, v in first["before"]["state"].items()
            if type(v) is int and v == 9 and first["after"]["state"][k] in (8, 6)
        ]
        assert len(fields) == 1
        field = fields[0]
        actions[9 - first["after"]["state"][field]] = a["id"]
    assert set(actions) == {1, 3}
    checks = 0
    for remaining in range(10):
        prefix = [move(actor, actions[1])] * (9 - remaining)
        for amount, ident in actions.items():
            step = play(client, revision, [*prefix, move(actor, ident)])["steps"][-1]
            allowed = remaining >= amount
            assert step["allowed"] == allowed
            assert step["before"]["state"][field] == remaining
            assert step["after"]["state"][field] == (
                remaining - amount if allowed else remaining
            )
            assert (step["reason"] == "TERMINAL") == (remaining == 0)
            checks += 1
    labels = [
        l
        for action in doc["actions"]
        for param in action.get("params", {}).values()
        for l in param.get("labels", {}).values()
    ]
    return {
        "action_checks": checks,
        "nominal_parameter_label": entry["label"] in labels,
    }


def check_discard(client, revision, candidate, entry):
    doc = yaml.safe_load(candidate["source"])
    (act,) = doc["actions"]
    domains = act["params"]
    actor = doc["actors"][0]
    named = {}
    for role in ("cause", "item"):
        label = entry[role]
        matches = [
            (k, raw)
            for k, d in domains.items()
            for raw, l in d.get("labels", {}).items()
            if l == label
        ]
        assert len(matches) == 1, "A named role must have one distinct declared match"
        k, raw = matches[0]
        mapped = [
            m
            for m in candidate["mapping"]
            if m["field"] == f"actions[0].params.{k}.labels.{raw}"
        ]
        assert (
            len(mapped) == 1
            and entry["text"][mapped[0]["start"] : mapped[0]["end"]] == label
        )
        named[role] = {"param": k, "raw": raw, "label": label}
    assert named["cause"]["param"] != named["item"]["param"]
    (boolean,) = (k for k, d in domains.items() if d["type"] == "bool")
    cause, item = named["cause"], named["item"]
    checks = outcomes = 0
    for compulsory, c, i in itertools.product(
        (False, True),
        domains[cause["param"]]["values"],
        domains[item["param"]]["values"],
    ):
        params = {boolean: compulsory, cause["param"]: c, item["param"]: i}
        step = play(client, revision, [move(actor, act["id"], params)])["steps"][0]
        eliminated = compulsory and c == cause["raw"] and i == item["raw"]
        assert step["allowed"] and step["after"]["state"]["eliminated"] is eliminated
        checks += 1
        outcomes += int(eliminated)
    assert checks == 8 and outcomes == 1
    return {
        "source_spans": 2,
        "labels": named,
        "action_checks": checks,
        "eliminated_outcomes": outcomes,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    cases = read("cases.json")
    discards = read("discards.json")
    controls = read("calibration.json")
    fresh = frozen("candidate-6311a5f.json.gz")
    cal = frozen("calibration-6311a5f.json.gz")
    for filename, digest in [
        (
            "cases.json",
            "c022f3b4fe5a85781eec2c75471efe01daa8e3923a58d3834e016de18c9fb205",
        ),
        (
            "discards.json",
            "e063bf35c0b762d8ec7dd7565ecae0626465be040b08acf6556c0ff6221bbb7b",
        ),
    ]:
        assert hashlib.sha256((HERE / filename).read_bytes()).hexdigest() == digest
    trials = {}
    comparison = {}
    with tempfile.TemporaryDirectory(prefix="noun-binding-api-") as temp:
        backend, _ = historical_backend(REVISION, Path(temp))
        sys.path.insert(0, str(backend))
        from rulebreak.api.main import create_app

        with TestClient(
            create_app(Path(temp) / "audit.db"), base_url="http://127.0.0.1:8000"
        ) as client:
            for group, entries, raw, grade in [
                ("frozen_resources", cases, fresh, check_resource),
                ("frozen_discards", discards, fresh, check_discard),
                ("supported_form_calibration", controls, cal, check_discard),
            ]:
                rows = []
                for entry in entries:
                    text = entry["text"]
                    received = post(
                        client, "draft", {"text": text, "provider": "template"}
                    )
                    assert (
                        received == raw[text]["response"] and raw[text]["http"] == 200
                    )
                    attempts = []
                    for cand in received["candidates"]:
                        proj = post(client, "projects", {"name": group})
                        rev = post(
                            client,
                            f"projects/{proj['id']}/revisions",
                            {"parent_id": None, "source": cand["source"]},
                        )
                        attempts.append(grade(client, rev["id"], cand, entry))
                    rows.append(
                        {
                            "language": entry.get("lang", entry.get("language")),
                            "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                            "candidate_count": len(attempts),
                            "verified": attempts,
                        }
                    )
                trials[group] = rows
            for language in ("ko", "en"):
                left, right = [
                    cal[e["text"]]["response"]["candidates"][0]
                    for e in controls
                    if e["language"] == language
                ]
                compared = post(
                    client,
                    "interpretations/compare",
                    {
                        "left": left["source"],
                        "right": right["source"],
                        "moves": left["example_actions"],
                    },
                )
                assert (
                    not compared["comparable"] and compared["first_divergence"] is None
                )
                comparison[language] = {
                    "comparable": compared["comparable"],
                    "reason": compared["reason"],
                }
    out = {"revision": REVISION, "trials": trials, "renamed_comparisons": comparison}
    args.out.write_text(
        json.dumps(out, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    )
    for group, rows in trials.items():
        print(
            group,
            len(rows),
            sum(bool(r["candidate_count"]) for r in rows),
            sum(a["action_checks"] for r in rows for a in r["verified"]),
        )


if __name__ == "__main__":
    main()
