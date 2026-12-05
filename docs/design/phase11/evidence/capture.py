"""Capture six Phase 11 display examples from the checked-out product. Run at repo root."""

import argparse
import hashlib
import json
import runpy
import tempfile
from pathlib import Path

import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app

EVENTS = Path("docs/optimization/2026-12-05/phase9-event-benchmark/inputs")
BOUNDS = {"depth": 24, "states": 12000, "seconds": 3.0, "transitions": 1000000}
RESULT = "semantic/result?include_violation_step=true&explanation_version=2"
TITLES = {
    "refund_amount": "취소 후 환불액 초과",
    "turn_gold": "금색의 차례 조건 위반",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def yaml_text(value):
    return yaml.safe_dump(value, allow_unicode=True, sort_keys=False)


def digest(value):
    canonical = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def event(case_id):
    origin = EVENTS / f"models/{case_id}.json"
    properties = read_json(EVENTS / f"contracts/{case_id}.json")
    return str(origin), yaml_text(read_json(origin)), properties


def post(client, route, body):
    response = client.post("/api/v1/" + route, json=body)
    response.raise_for_status()
    return response.json()


def finding(client, body, packet, witness, detail):
    replay = {
        **body,
        "candidate_hash": packet["analysis"]["candidate_hash"],
        "witness": witness,
    }
    matched = post(client, "semantic/replay", replay)["matched"]
    assert matched
    cause = post(client, "semantic/causes", replay)
    steps = []
    for move, frame, site in zip(
        witness["moves"], witness["trace"], detail["candidate_steps"], strict=True
    ):
        actor = move["actor"]
        steps.append(
            {
                "action": move["action"],
                "actor": actor,
                "args": move["params"],
                "before": frame["before"][actor]["state"],
                "after": frame["after"][actor]["state"],
                "allowed": frame["allowed"],
                "reason": frame["reason"],
                "changes": site["changed_state_variables"].get(actor, []),
                "locations": site["locations"],
            }
        )
    prop = witness["property_id"]
    title = TITLES.get(prop, prop)
    if witness["basis"] == "inferred" and "peer_action" in witness["observed"]:
        title = "유사 행동의 허용 조건 차이"
    return {
        "id": detail["finding_id"],
        "title": title,
        "property": prop,
        "kind": witness["kind"],
        "certainty": witness["certainty"],
        "basis": witness["basis"],
        "condition": witness["condition"],
        "expected": witness["expected"],
        "observed": witness["actual"],
        "observations": dict(sorted(witness["observed"].items())),
        "step": detail["violation_step"],
        "steps": steps,
        "locations": witness["locations"],
        "causes": cause["candidates"],
        "causeAnalysis": cause,
        "evidenceHash": detail["evidence_sha256"],
        "matched": matched,
    }


def capture(client, key, title, origin, source, properties, bounds=BOUNDS, **options):
    contract = {
        "mode": "intent" if properties else "rules",
        "bounds": bounds,
        **options,
    }
    if properties:
        contract["properties"] = properties
    body = {"source": source, "contract": contract}
    packet = post(client, RESULT, body)
    analysis = packet["analysis"]
    project = post(client, "projects", {"name": title, "source": source})
    revision = project["head_id"]
    graph = client.get(f"/api/v1/revisions/{revision}/graph")
    graph.raise_for_status()
    findings = [
        finding(client, body, packet, witness, detail)
        for witness, detail in zip(
            analysis["findings"], packet["finding_details"], strict=True
        )
    ]
    result = {
        "title": title,
        "origin": origin,
        "model": yaml.safe_load(source),
        "source": source,
        "mode": "B" if properties else "A",
        "contracts": properties,
        "budget": analysis["bounds"],
        "options": options,
        "hash": analysis["candidate_hash"],
        "sourceHash": packet["candidate"]["source_sha256"],
        "contractHash": digest(contract),
        "status": analysis["status"],
        "extent": analysis["search_extent"],
        "reason": analysis["reason"],
        "complete": analysis["search_extent"] == "exhaustive",
        "states": analysis["states"],
        "transitions": analysis["transitions"],
        "findings": findings,
        "coverage": (analysis.get("contract_coverage") or {}).get("dynamic", {}),
        "initial": packet["candidate"].get("initial"),
        "graph": graph.json(),
    }
    if key == "vip":
        moves = [
            {"actor": "visitor", "action": action}
            for action in ("present_invite", "enter")
        ]
        trace = post(client, "simulate", {"revision_id": revision, "moves": moves})
        result["normalPath"] = {
            "moves": moves,
            "allowed": [s["allowed"] for s in trace["steps"]],
            "final": trace["final"],
        }
    return result


def main(destination):
    origin, refund, contracts = event("p25092fcbf8")
    assert refund.count("cash + 3") == 1
    fixed = refund.replace("cash + 3", "cash + 1")
    risk_origin = "tests/test_action_symmetry.py"
    sample = runpy.run_path(risk_origin)["source"](["count > 0", "count > 0", True])
    game_origin = "examples/connect-four-endgame/model.yaml"
    with (
        tempfile.TemporaryDirectory() as scratch,
        TestClient(
            create_app(Path(scratch) / "design.db"), base_url="http://127.0.0.1:8000"
        ) as client,
    ):
        fixtures = {
            "refund": capture(
                client, "refund", "행사 참가비 환불", origin, refund, contracts
            ),
            "fixed": capture(
                client, "fixed", "환불 효과 수정본", origin, fixed, contracts
            ),
            "partial": capture(
                client,
                "partial",
                "환불 모델 · 상태 한도",
                origin,
                refund,
                contracts,
                {**BOUNDS, "states": 2},
            ),
            "risk": capture(
                client,
                "risk",
                "유사 행동의 권한 차이",
                risk_origin,
                yaml_text(json.loads(sample)),
                [],
                symmetry_inference=True,
            ),
            "vip": capture(client, "vip", "축제 VIP 초대 입장", *event("p6f38a4f2e4")),
            "game": capture(
                client,
                "game",
                "커넥트 포 · 마지막 네 칸",
                game_origin,
                Path(game_origin).read_text(encoding="utf-8"),
                [],
            ),
        }
    refund_result = fixtures["refund"]["findings"][0]
    assert (
        refund_result["step"] == 3 and refund_result["steps"][-1]["after"]["cash"] == 4
    )
    assert fixtures["refund"]["contractHash"] == fixtures["fixed"]["contractHash"]
    assert not fixtures["fixed"]["findings"] and fixtures["fixed"]["complete"]
    assert fixtures["fixed"]["status"] == "INCONCLUSIVE"
    assert fixtures["fixed"]["coverage"]["refund_amount"]["status"] == "exercised"
    assert fixtures["fixed"]["coverage"]["large_bib_deposit"]["status"] == "vacuous"
    assert (
        fixtures["partial"]["reason"] == "state_limit"
        and not fixtures["partial"]["complete"]
    )
    assert {f["certainty"] for f in fixtures["risk"]["findings"]} == {"POTENTIAL_RISK"}
    assert fixtures["vip"]["normalPath"]["allowed"] == [True, True]
    assert not fixtures["vip"]["findings"] and fixtures["vip"]["complete"]
    assert any(f["property"] == "turn_gold" for f in fixtures["game"]["findings"])
    destination.write_text(
        json.dumps(fixtures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
