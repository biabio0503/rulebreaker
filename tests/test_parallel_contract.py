"""Replay published v1 samples through the existing public API, including graph claims."""

import hashlib
import json
from pathlib import Path

import pytest
import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.verify.semantic_types import ActorView

FIXTURES = Path(__file__).resolve().parents[1] / "docs/parallel/fixtures"


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def post(client, path, data):
    response = client.post(f"/api/v1/{path}", json=data)
    response.raise_for_status()
    return response.json()


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        ("normal", []),
        ("defect", ["state"]),
        ("deadlock", ["deadlock"]),
        ("cycle", ["closed_cycle"]),
        ("unreachable", ["reachability"]),
    ],
)
def test_published_evidence_matches_analysis_and_replays(lab, name, kinds):
    client, _ = lab
    packet = fixture(name)
    data, report = packet["input"], packet["analysis"]
    live = post(client, "semantic/analyze", data)
    for key in ("mode", "bounds", "candidate_hash", "reference_hash", "status"):
        assert live[key] == report[key]
    # A different traversal may change work counters or add valid witnesses.
    # The old evidence and receipt must still replay on their original input.
    if not kinds:
        assert live["search_extent"] == "exhaustive" and live["findings"] == []
    for archived in report["findings"]:
        assert any(
            all(
                fresh[k] == archived[k]
                for k in ("kind", "property_id", "basis", "certainty", "actor")
            )
            for fresh in live["findings"]
        )
    assert report["mode"] == data["contract"]["mode"]
    assert report["search_extent"] == "exhaustive"
    assert report["status"] == ("CONFIRMED" if kinds else "PROVEN")
    assert [w["kind"] for w in report["findings"]] == kinds
    assert report["witness"] == next(iter(report["findings"]), None)
    details = packet["finding_details"]
    assert len({d["finding_id"] for d in details}) == len(details)
    assert len(report["impacts"]) == len(details)

    for side, source_key in (("candidate", "source"), ("reference", "reference")):
        subject = packet[side]
        if subject is None:
            assert data.get(source_key) is None and report[f"{side}_hash"] is None
            continue
        source = data[source_key]
        assert hashlib.sha256(source.encode()).hexdigest() == subject["source_sha256"]
        engine = Engine(compile_model(source))
        assert engine.model.id == subject["model_id"]
        assert engine.compiled.digest == report[f"{side}_hash"]
        assert subject["initial"] == {
            a: ActorView(
                **engine.snapshot(engine.initial, a),
                terminal=engine.terminal(engine.initial, a),
                outcome=engine.outcome(engine.initial, a),
            ).model_dump(mode="json")
            for a in engine.actors
        }

    for w, digest, detail in zip(
        report["findings"], report["evidence_hashes"], details, strict=True
    ):
        assert detail["evidence_sha256"] == digest
        replay = {
            **data,
            "candidate_hash": report["candidate_hash"],
            "reference_hash": report["reference_hash"],
        }
        receipt = {k: w[k] for k in ("kind", "actor", "property_id", "moves")}
        assert post(client, "semantic/replay", {**replay, "witness": w}) == {
            "matched": True
        }
        assert post(
            client,
            "semantic/replay",
            {**replay, "receipt": {**receipt, "sha256": digest}},
        ) == {"matched": True}
        for side, prefix in (("candidate", ""), ("reference", "reference_")):
            if packet[side] is None:
                continue
            before = packet[side]["initial"]
            assert w[prefix + "initial"] == before
            for _, frame in zip(w[prefix + "moves"], w[prefix + "trace"], strict=True):
                assert frame["before"] == before
                before = frame["after"]

        if name == "deadlock":
            assert w["observed"]["tested_choices"] > 0 and w["certificate"] is None
        if name in {"cycle", "unreachable"}:
            cert = w["certificate"]
            assert cert["members"] > 0
            if name == "cycle":
                assert 0 <= w["loop_start"] < len(w["moves"])
                assert w["trace"][w["loop_start"]]["before"] == w["trace"][-1]["after"]
            else:
                assert w["moves"] == [] and cert["members"] == report["states"]
            tampered = {**w, "certificate": {**cert, "digest": "0" * 64}}
            assert post(client, "semantic/replay", {**replay, "witness": tampered}) == {
                "matched": False
            }


def test_extended_sample_uses_actual_simulator_events_for_both_editions(lab):
    client, _ = lab
    packet = fixture("defect")
    w = packet["analysis"]["findings"][0]
    detail = packet["finding_details"][0]
    for side, source_key, prefix in (
        ("candidate", "source", ""),
        ("reference", "reference", "reference_"),
    ):
        project = post(
            client, "projects", {"name": side, "source": packet["input"][source_key]}
        )
        moves = w[prefix + "moves"]
        sim = post(
            client, "simulate", {"revision_id": project["head_id"], "moves": moves}
        )
        assert sim["revision_hash"] == packet["analysis"][side + "_hash"]
        for move, step, frame, extra in zip(
            moves,
            sim["steps"],
            w[prefix + "trace"],
            detail[side + "_steps"],
            strict=True,
        ):
            assert step["move"] == move
            assert (step["allowed"], step["reason"]) == (
                frame["allowed"],
                frame["reason"],
            )
            assert extra["execution"] == {k: step[k] for k in ("guard", "effects")}
            # This fixture's author explicitly designates the "to" parameter as recipient.
            assert extra["targets"] == [
                {"role": "recipient", "parameter": "to", "value": move["params"]["to"]}
            ]
            changes = {}
            for actor, before in frame["before"].items():
                after = frame["after"][actor]["state"]
                fields = [
                    k
                    for k, v in before["state"].items()
                    if (type(v), v) != (type(after[k]), after[k])
                ]
                if fields:
                    changes[actor] = fields
            assert extra["changed_state_variables"] == changes
            assert extra["locations"] == [
                p for p in w["locations"] if p["side"] == side
            ]


def test_cutoffs_and_confirmed_findings_are_independent(lab):
    client, _ = lab
    data = fixture("unreachable")["input"]
    data["contract"]["bounds"]["depth"] = 0
    cutoff = post(client, "semantic/analyze", data)
    assert (cutoff["status"], cutoff["search_extent"], cutoff["reason"]) == (
        "BOUNDED_NO_FINDING",
        "partial",
        "depth_limit",
    )
    assert not cutoff["findings"]

    data["contract"]["properties"] = [
        {"id": "empty", "kind": "invariant", "expect": "n == 0"}
    ]
    data["contract"]["bounds"]["depth"] = 8
    finding = post(client, "semantic/analyze", data)
    assert (finding["status"], finding["search_extent"]) == ("CONFIRMED", "partial")
    assert finding["findings"][0]["certainty"] == "CONFIRMED"


def test_live_envelope_uses_both_engines_and_preserves_legacy_receipt(lab):
    client, _ = lab
    archived = fixture("defect")
    data = archived["input"]
    live = post(client, "semantic/result?include_violation_step=true", data)
    assert live["input"] == data
    assert (
        live["analysis"]["evidence_hashes"] == archived["analysis"]["evidence_hashes"]
    )
    d = live["finding_details"][0]
    assert d["violation_step"] == 1
    for side in ("candidate", "reference"):
        assert live[side] == archived[side]
        step = d[side + "_steps"][0]
        assert "targets" not in step
        for key in ("execution", "changed_state_variables"):
            assert step[key] == archived["finding_details"][0][side + "_steps"][0][key]


def test_target_bindings_and_exact_emitted_interaction_packet(lab):
    client, _ = lab
    sample = fixture("interaction")
    packet = post(
        client, "semantic/result?include_violation_step=true", sample["input"]
    )
    assert packet == sample
    detail = packet["finding_details"][0]
    first, last = detail["candidate_steps"]
    assert first["targets"] == []
    assert last["targets"] == [
        {"role": "destination", "parameter": "slot", "value": "left"}
    ]
    assert all(
        loc["line"] and loc["column"]
        for step in (first, last)
        for loc in step["locations"]
    )
    # Target labels are source metadata outside the execution digest.
    tree = yaml.safe_load(sample["input"]["source"])
    for a in tree["actions"]:
        a.pop("target_bindings")
    unbound = post(
        client,
        "semantic/result",
        {**sample["input"], "source": yaml.safe_dump(tree, sort_keys=False)},
    )
    assert unbound["analysis"]["candidate_hash"] == packet["analysis"]["candidate_hash"]
    assert unbound["candidate"]["source_sha256"] != packet["candidate"]["source_sha256"]
    assert all(
        "targets" not in s for s in unbound["finding_details"][0]["candidate_steps"]
    )
    assert "violation_step" not in unbound["finding_details"][0]


def test_step_evidence_retains_rolled_back_events_and_unknown_action(lab):
    client, _ = lab
    data = fixture("normal")["input"]
    tree = yaml.safe_load(data["source"])
    action = tree["actions"][0]
    action["effects"] += [{"add_reward": 1}, {"add_reward": 0, "if": False}]
    data["source"] = yaml.safe_dump(tree)
    data["contract"] = {
        "mode": "intent",
        "properties": [
            {"id": a, "kind": "permission", "action": a, "expect": True}
            for a in [action["id"], "absent"]
        ],
    }
    packet = post(client, "semantic/result", data)
    pairs = {
        w["property_id"]: d["candidate_steps"][-1]
        for w, d in zip(
            packet["analysis"]["findings"], packet["finding_details"], strict=True
        )
    }
    rollback = pairs[action["id"]]
    assert rollback["changed_state_variables"] == {}
    assert rollback["execution"]["guard"] is True
    assert [
        (e["condition"], e["fired"], e["assignment"], e["reward_delta"])
        for e in rollback["execution"]["effects"]
    ] == [(True, False, None, 0), (True, False, None, 0), (False, False, None, 0)]
    assert pairs["absent"]["execution"] == {"guard": None, "effects": []}
    assert pairs["absent"]["locations"][0]["path"] == ["actions"]


def test_graph_receipt_uses_typed_params_independent_of_json_key_order(lab):
    client, _ = lab
    data = fixture("cycle")["input"]
    tree = yaml.safe_load(data["source"])
    for a in tree["actions"]:
        a["params"] = {
            "flag": {"type": "bool", "initial": False},
            "other": {"type": "bool", "initial": False},
        }
    data["source"] = yaml.safe_dump(tree)
    packet = post(client, "semantic/result", data)
    report = packet["analysis"]
    w = report["witness"]
    receipt = {k: w[k] for k in ("kind", "property_id", "actor", "moves")}
    receipt["sha256"] = report["evidence_hashes"][0]
    receipt["moves"][0]["params"] = dict(
        reversed(receipt["moves"][0]["params"].items())
    )
    replay = {**data, "candidate_hash": report["candidate_hash"], "receipt": receipt}
    assert post(client, "semantic/replay", replay)["matched"]
    receipt["moves"][0]["params"]["flag"] = int(receipt["moves"][0]["params"]["flag"])
    assert not post(client, "semantic/replay", replay)["matched"]


def test_result_preserves_undefined_initial_verdict_and_invalid_body_errors(lab):
    client, _ = lab
    data = fixture("normal")["input"]
    tree = yaml.safe_load(data["source"])
    tree["terminal"] = "2147483647 + 1 == 0"
    data["source"] = yaml.safe_dump(tree)
    packet = post(client, "semantic/result", data)
    assert "initial" not in packet["candidate"]
    assert packet["analysis"]["search_extent"] == "evaluation_error"
    assert (
        client.post(
            "/api/v1/semantic/result",
            content="x",
            headers={"content-type": "text/plain"},
        ).status_code
        == 415
    )
