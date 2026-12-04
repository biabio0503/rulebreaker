"""A modeled field and a monitor fact with the same spelling remain distinguishable."""

import yaml
from scenarios import scenario


def analyze(client, model, props):
    source = yaml.safe_dump(model, sort_keys=False)
    response = client.post(
        "/api/v1/semantic/result?include_violation_step=true",
        json={"source": source, "contract": {"mode": "intent", "properties": props}},
    )
    response.raise_for_status()
    p = response.json()
    assert p["analysis"]["status"] == "CONFIRMED"
    w = p["analysis"]["witness"]
    assert p["finding_details"][0]["violation_step"] == len(w["moves"])
    return source, w


def assert_cause_at(source, w, path):
    site = next(
        loc for loc in w["causes"] if loc["side"] == "candidate" and loc["path"] == path
    )
    node = yaml.compose(source)
    for key in path:
        node = (
            node.value[key]
            if isinstance(key, int)
            else next(v for k, v in node.value if k.value == key)
        )
    assert (site["line"], site["column"]) == (
        node.start_mark.line + 1,
        node.start_mark.column + 1,
    )


def integer(value):
    return {"type": "int", "min": 0, "max": 6, "initial": value}


def enum(value):
    return {"type": "enum", "values": [value, "other"], "initial": value}


def test_declared_flag_cannot_turn_a_missing_predecessor_into_a_completed_one(lab):
    model, props = scenario("action_order", defect=True)
    model["state"]["prerequisites_met"] = {"type": "bool", "initial": True}
    props[0]["expect"] = "prerequisites_met"
    source, w = analyze(lab[0], model, props)
    assert [m["action"] for m in w["moves"]] == ["finish"]
    assert w["trace"][0]["before"]["east"]["state"]["prerequisites_met"] is True
    assert w["observed"]["prerequisites_met"] is False
    assert w["observed"]["field.prerequisites_met"] is True
    assert_cause_at(source, w, ["actions", 1, "guard"])


def test_denial_reason_survives_condition_reading_a_game_field_of_same_name(lab):
    model, props = scenario("permission", defect=True)
    model["state"]["step_reason"] = {"type": "bool", "initial": True}
    props[0]["when"] = "stage == 1 and step_reason"
    source, w = analyze(lab[0], model, props)
    assert (w["trace"][-1]["allowed"], w["trace"][-1]["reason"]) == (
        False,
        "GUARD_FALSE",
    )
    assert w["observed"]["step_reason"] == "GUARD_FALSE"
    assert w["observed"]["field.step_reason"] is True
    assert w["trace"][-1]["before"] == w["trace"][-1]["after"]
    assert_cause_at(source, w, ["actions", 1, "guard"])


def test_table_seat_rotation_explanation_uses_actual_previous_and_next_seats(lab):
    model, props = scenario("turn_transition", defect=True)
    model["actors"].append("west")
    model["state"].update(
        previous_turn=integer(1), expected_turn=integer(2), next_turn=integer(3)
    )
    props[0].update(
        rotation={"field": "turn", "order": ["east", "west"]},
        expect="previous_turn < expected_turn and expected_turn < next_turn and pre_turn == post_turn",
    )
    source, w = analyze(lab[0], model, props)
    f = w["trace"][-1]
    assert (
        f["before"][w["actor"]]["state"]["turn"]
        == f["after"][w["actor"]]["state"]["turn"]
        == "east"
    )
    assert (w["expected"], w["actual"]) == ("west", "east")
    for key, seat, game_value in [
        ("previous_turn", "east", 1),
        ("expected_turn", "west", 2),
        ("next_turn", "east", 3),
    ]:
        assert w["observed"][key] == seat
        assert w["observed"]["field." + key] == game_value
    assert w["observed"]["pre_turn"] == w["observed"]["post_turn"] == "east"
    assert_cause_at(source, w, ["actions", 1, "effects", 3, "value"])


def test_bounded_response_preserves_both_clock_and_authored_values(lab):
    model, props = scenario("required_action", defect=True)
    model["state"].update(
        age=integer(3),
        within=integer(4),
        reason=enum("green"),
        required_action=enum("blue"),
        matched_response_move={"type": "bool", "initial": True},
    )
    props[0]["expect"] = (
        "age == 3 and within == 4 and reason == 'green' and required_action == 'blue'"
        " and matched_response_move and stage == 2"
    )
    _, w = analyze(lab[0], model, props)
    assert [m["action"] for m in w["moves"]] == ["prepare", "idle"]
    facts = {
        "age": 1,
        "within": 1,
        "reason": "terminal",
        "required_action": "finish",
        "matched_response_move": False,
    }
    authored = {
        "age": 3,
        "within": 4,
        "reason": "green",
        "required_action": "blue",
        "matched_response_move": True,
    }
    for key, expected in facts.items():
        assert w["observed"][key] == expected
        assert w["observed"]["field." + key] == authored[key]
        assert w["trace"][-1]["after"]["east"]["state"][key] == authored[key]
    assert w["causes"] == []
