"""Independent expectations for graph, contract and inference interactions."""

import json
import subprocess
import sys

from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.liveness import analyze_liveness
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import verify_semantic


def board():
    bit = {"type": "int", "min": 0, "max": 3, "initial": 0, "scope": "shared"}
    return {
        "schema_version": 1,
        "id": "junction",
        "actors": ["a"],
        "state": {"place": bit, "passage": bit},
        "reward": {"min": 0, "max": 1, "initial": 0},
        "contribution": {"unit": {"min": 0, "max": 1, "initial": 0}},
        "actions": [
            {"id": "wait", "guard": "place == 0", "effects": []},
            {
                "id": "step",
                "guard": "place == 0",
                "effects": [{"set": "place", "value": 1}],
            },
            {
                "id": "finish",
                "guard": "place == 1",
                "effects": [{"set": "place", "value": 2}],
            },
            {
                "id": "fork",
                "guard": "place == 1",
                "effects": [{"set": "place", "value": 3}],
            },
            {"id": "orbit", "guard": "place == 3", "effects": []},
            {
                "id": "unlock",
                "guard": "passage == 1",
                "effects": [{"set": "passage", "value": 1}],
            },
            {"id": "cross", "guard": "passage == 1", "effects": []},
        ],
        "terminal": "place == 2",
        "normal_actions": [],
    }


def request(depth=8):
    return SemanticRequest.model_validate(
        {
            "mode": "intent",
            "bounds": {"depth": depth},
            "symmetry_inference": True,
            "properties": [
                {
                    "id": "journey",
                    "kind": "transition",
                    "action": "cross",
                    "expect": True,
                }
            ],
        }
    )


def test_closed_loop_escape_vacuity_and_dependency_candidates():
    c = compile_model(json.dumps(board()))
    req = request()
    main = verify_semantic(c, req)
    audit = analyze_liveness(c, req, ["place == 2"])
    assert main.contract_coverage.dynamic["journey"].status == "vacuous"
    assert (
        audit["graph_complete"] and audit["actions"]["cross"]["status"] == "unreachable"
    )
    assert audit["ending"]["status"] == "reachable" and 0 in audit["can_finish"]
    assert len(audit["closed_nonterminal_components"]) == 1
    assert audit["closed_nonterminal_components"][0]["enabled_actions"] == ["orbit"]
    assert audit["actions"]["cross"]["cause_candidates"] == [
        ["actions", 6, "guard"],
        ["actions", 5, "effects", 0],
    ]
    assert req.symmetry_inference and audit["request"]["symmetry_inference"]


def test_frontier_keeps_exit_and_absence_unknown():
    c = compile_model(json.dumps(board()))
    audit = analyze_liveness(c, request(1), ["place == 2"])
    assert (
        audit["graph_complete"] is False and audit["ending"]["status"] == "unobserved"
    )
    assert audit["actions"]["cross"]["status"] == "unobserved"
    assert not audit["cannot_finish"] and not audit["closed_nonterminal_components"]
    assert (
        verify_semantic(c, request(1)).contract_coverage.dynamic["journey"].status
        == "not_reached_within_bounds"
    )


def test_graph_api_cli_match_with_adoptable_contract_and_symmetry(lab, tmp_path):
    source = json.dumps(board())
    contract = request().model_dump(mode="json")
    model_path, contract_path = tmp_path / "board.json", tmp_path / "intent.json"
    model_path.write_text(source)
    contract_path.write_text(json.dumps(contract))
    response = lab[0].post(
        "/api/v1/semantic/liveness",
        json={"source": source, "contract": contract, "targets": ["place == 2"]},
    )
    assert response.status_code == 200
    cli = subprocess.check_output(
        [
            sys.executable,
            "-m",
            "rulebreak.verify.liveness",
            str(model_path),
            "--contract",
            str(contract_path),
            "--target",
            "place == 2",
        ]
    )
    assert response.json() == json.loads(cli)
