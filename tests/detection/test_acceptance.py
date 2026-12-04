"""Acceptance across the structured authoring boundary, semantic API and raw v1 transport."""

import pytest
import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from scenarios import TYPES, scenario


def post(client, path, data):
    response = client.post("/api/v1/" + path, json=data)
    response.raise_for_status()
    return response.json()


def analyze(client, model, props, *, bounds=None, mode="intent"):
    # Use the authoring API to exercise the same AST -> YAML path as the editor.
    rendered = post(client, "render-model", {"ast": model})
    data = {
        "source": rendered["source"],
        "contract": {"mode": mode, "bounds": bounds or {}},
    }
    if mode == "intent":
        data["contract"]["properties"] = props
    packet = post(client, "semantic/result?include_violation_step=true", data)
    assert packet["input"] == data
    assert packet["analysis"]["candidate_hash"] == rendered["sha256"]
    return packet


@pytest.mark.parametrize("kind", TYPES)
def test_supported_defect_and_independent_replay(lab, kind):
    client, _ = lab
    model, props = scenario(kind, defect=True)
    packet = analyze(client, model, props)
    report = packet["analysis"]
    i = next(i for i, w in enumerate(report["findings"]) if w["kind"] == kind)
    w, d = report["findings"][i], packet["finding_details"][i]
    assert w["certainty"] == "CONFIRMED" and w["locations"]
    assert w["basis"] == ("structural" if kind == "contradiction" else "intent")
    assert report["evidence_hashes"][i] == d["evidence_sha256"]
    assert len(w["moves"]) == len(w["trace"]) == len(d["candidate_steps"])
    if kind in {"closed_cycle", "reachability"}:
        assert d["violation_step"] is None and w["certificate"]["members"] > 0
    else:
        assert d["violation_step"] == len(w["moves"])
    # Execute the raw moves from the structured input independently of the verifier.
    engine = Engine(compile_model(yaml.safe_dump(model)))
    state = engine.initial
    for m, frame, detail in zip(
        w["moves"], w["trace"], d["candidate_steps"], strict=True
    ):
        step = engine.step(
            state, Move(m["actor"], m["action"], tuple(m["params"].items()))
        )
        assert (step.allowed, step.reason, step.guard) == (
            frame["allowed"],
            frame["reason"],
            detail["execution"]["guard"],
        )
        assert [e.rule_id for e in step.effects if e.fired] == [
            e["rule_id"] for e in detail["execution"]["effects"] if e["fired"]
        ]
        for actor in engine.actors:
            for before_after, at in (("before", state), ("after", step.after)):
                snap = engine.snapshot(at, actor)
                assert snap == {k: frame[before_after][actor][k] for k in snap}
        state = step.after
    replay = {**packet["input"], "candidate_hash": report["candidate_hash"]}
    assert post(client, "semantic/replay", {**replay, "witness": w})["matched"]
    receipt = {key: w[key] for key in ("kind", "actor", "property_id", "moves")}
    assert post(
        client,
        "semantic/replay",
        {**replay, "receipt": {**receipt, "sha256": d["evidence_sha256"]}},
    )["matched"]
    modified = {**w, "source": w["source"] + "!"}
    assert not post(client, "semantic/replay", {**replay, "witness": modified})[
        "matched"
    ]


@pytest.mark.parametrize("kind", TYPES)
def test_normal_and_permitted_alternative(lab, kind):
    for alternative in (False, True):
        model, props = scenario(kind, exception=alternative)
        report = analyze(lab[0], model, props)["analysis"]
        assert (report["status"], report["search_extent"], report["findings"]) == (
            "PROVEN",
            "exhaustive",
            [],
        )


@pytest.mark.parametrize("kind", TYPES)
def test_compound_cutoff_boundary_and_uncertain_basis(lab, kind):
    client, _ = lab
    model, props = scenario(kind, defect=True)
    props.append({"id": "independent", "kind": "invariant", "expect": "stage == 0"})
    packet = analyze(client, model, props)
    kinds = {w["kind"] for w in packet["analysis"]["findings"]}
    assert kind in kinds and any(
        w["property_id"] == "independent" for w in packet["analysis"]["findings"]
    )
    partial = analyze(client, model, props, bounds={"depth": 0})["analysis"]
    assert (partial["status"], partial["search_extent"]) == (
        "BOUNDED_NO_FINDING",
        "partial",
    )
    # At the shortest path boundary, local witnesses are allowed. Absence/closure still needs all successors.
    length = next(
        len(w["moves"]) for w in packet["analysis"]["findings"] if w["kind"] == kind
    )
    at_boundary = analyze(client, model, props, bounds={"depth": length})["analysis"]
    if kind in {"reachability", "deadlock"}:
        assert not any(w["kind"] == kind for w in at_boundary["findings"])
    else:
        assert any(w["kind"] == kind for w in at_boundary["findings"])
    plausible = [{**p, "basis": "inferred"} for p in props[:-1]]
    speculative = analyze(client, model, plausible)["analysis"]
    assert speculative["status"] == "POTENTIAL_RISK"
    assert all(w["basis"] == "inferred" for w in speculative["findings"])
    # The same physical trace without its design requirement supplies no confirmed diagnosis.
    unknown = analyze(client, model, [], mode="rules")["analysis"]
    assert unknown["status"] in {"NEEDS_INTENT", "POTENTIAL_RISK"}
