"""Independent round-two compiler checks over locally modeled synthetic point rules."""

from hashlib import sha256
from pathlib import Path

import pytest
import yaml
from rulebreak.dsl.compiler import CompileError, compile_model

CLUB = (Path(__file__).parents[1] / "examples/club-attendance/model.yaml").read_text()


def source_for(model: dict) -> str:
    return yaml.safe_dump(model, sort_keys=False, allow_unicode=True)


def test_unicode_comments_and_formatting_preserve_hash():
    model = yaml.safe_load(CLUB)
    model["actions"][0]["guard"] = "(((not joined)))"
    model["actions"][2]["effects"][0]["add_reward"] = "+10"
    alt = compile_model("# 가입 규칙 🎟️\n" + source_for(model))
    original = compile_model(CLUB)
    assert alt.canonical == original.canonical
    assert alt.digest == sha256(original.canonical.encode("utf-8")).hexdigest()


@pytest.mark.parametrize(
    "before,after",
    [
        ("normal_actions: [join, attend]", "normal_actions: [join, attend, leave]"),
        ("initial: false", "initial: true"),
        ("type: bool, initial: false", "type: bool, scope: shared, initial: false"),
        ("add_reward: 10", "add_reward: 11"),
        ('endpoint: "joined"', 'endpoint: "not joined"'),
    ],
)
def test_semantically_changed_revision_has_distinct_digest(before, after):
    assert (
        compile_model(CLUB.replace(before, after, 1)).digest
        != compile_model(CLUB).digest
    )


@pytest.mark.parametrize(
    "source",
    [
        "id: !!bool maybe",
        'state: {"\\uD800": true}',
        'state: {x: "\\uD800"}',
        "\0",
        "\udc00",
        "# " + "한" * 87382,
        "a: " + "[" * 40 + "true" + "]" * 40,
        "actors: [1, 2]\n---\nactors: [3]",
    ],
)
def test_invalid_scalar_or_over_budget_input_returns_printable_diagnostic(source):
    with pytest.raises(CompileError) as error:
        compile_model(source)
    diagnostic = error.value.diagnostic()
    assert diagnostic["code"] and diagnostic["message"].encode("utf-8")
    assert diagnostic["line"] >= 1 and diagnostic["column"] >= 1


def test_exact_position_of_wrong_state_type_value():
    source = CLUB.replace(
        "joined: {type: bool, initial: false}",
        "joined:\n    type: bool\n    initial: 7",
        1,
    )
    with pytest.raises(CompileError) as error:
        compile_model(source)
    pos = next(
        (n, line.index("7") + 1)
        for n, line in enumerate(source.splitlines(), 1)
        if "initial: 7" in line
    )
    assert error.value.path == ("state", "joined", "initial")
    assert error.value.span == pos


def test_exact_position_of_malformed_reward_effect():
    source = CLUB.replace("{add_reward: 10}", "{add_reward: []}", 1)
    with pytest.raises(CompileError) as error:
        compile_model(source)
    pos = next(
        (n, line.index("[]") + 1)
        for n, line in enumerate(source.splitlines(), 1)
        if "add_reward: []" in line
    )
    assert error.value.path == ("actions", 2, "effects", 0, "add_reward")
    assert error.value.span == pos


@pytest.mark.parametrize(
    "before,after,path",
    [
        ("id: leave", "id: join", ("actions", 1, "id")),
        ("actors: [member]", "actors: [member, member]", ("actors", 1)),
    ],
)
def test_duplicate_declaration_points_at_second_occurrence(before, after, path):
    with pytest.raises(CompileError) as error:
        compile_model(CLUB.replace(before, after))
    assert error.value.path == path
    assert error.value.span[0] > 1


@pytest.mark.parametrize("negative", ["-1", '"-1"', '"-(1)"'])
def test_constant_negative_contributions_have_identical_validation(negative):
    source = CLUB.replace(
        "add_contribution: attended, value: 1",
        f"add_contribution: attended, value: {negative}",
    )
    with pytest.raises(CompileError) as error:
        compile_model(source)
    assert error.value.path == ("actions", 2, "effects", 4, "value")


def test_enum_parameter_and_shared_state_have_distinct_domains():
    model = yaml.safe_load(CLUB)
    model["actors"] = ["member", "visitor"]
    model["state"]["season"] = {
        "type": "enum",
        "initial": "fall",
        "values": ["fall", "winter"],
        "scope": "shared",
    }
    join = model["actions"][0]
    join["actors"] = ["visitor"]
    join["params"] = {
        "chosen": {"type": "enum", "initial": "snow", "values": ["snow", "rain"]}
    }
    join["guard"] = "season == 'fall' and chosen == 'snow'"
    doc = compile_model(source_for(model))
    expr = doc.expressions[("actions", 0, "guard")]
    assert expr.evaluate({"chosen": "snow", "season": "fall"}) is True
    assert expr.evaluate({"chosen": "rain", "season": "fall"}) is False
    join["guard"] = "season == chosen"
    with pytest.raises(CompileError) as error:
        compile_model(source_for(model))
    assert error.value.path == ("actions", 0, "guard")


@pytest.mark.parametrize("bad_guard", ["true == 1", "joined == 0", "'cold' == joined"])
def test_invalid_comparisons_are_statically_rejected(bad_guard):
    model = yaml.safe_load(CLUB)
    model["actions"][0]["guard"] = bad_guard
    with pytest.raises(CompileError) as error:
        compile_model(source_for(model))
    assert error.value.path == ("actions", 0, "guard")


def test_action_parameter_visibility_and_symbol_collision():
    model = yaml.safe_load(CLUB)
    action = model["actions"][0]
    action["params"] = {"unit": {"type": "int", "min": 1, "max": 3, "initial": 1}}
    action["guard"] = "unit >= 1"
    compile_model(source_for(model))
    model["actions"][1]["guard"] = "unit >= 1"
    with pytest.raises(CompileError) as error:
        compile_model(source_for(model))
    assert error.value.path == ("actions", 1, "guard")
    model["actions"][1]["guard"] = True
    action["params"]["joined"] = action["params"].pop("unit")
    with pytest.raises(CompileError) as error:
        compile_model(source_for(model))
    assert error.value.path[:3] == ("actions", 0, "params")


def test_parameter_and_actor_product_bounded_before_enumeration():
    model = yaml.safe_load(CLUB)
    model["actors"] = ["a", "b"]
    model["actions"] = [model["actions"][0]]
    model["normal_actions"] = ["join"]
    model["patch_allowlist"] = []
    param = {"type": "int", "min": 1, "max": 2048, "initial": 1}
    model["actions"][0]["params"] = {"choice": param}
    compile_model(source_for(model))
    param["max"] += 1
    with pytest.raises(CompileError) as error:
        compile_model(source_for(model))
    assert error.value.path == ("actions",)


def test_equal_enum_domains_accept_reordered_and_keyword_like_members():
    model = yaml.safe_load(CLUB)
    model["state"]["label"] = {
        "type": "enum",
        "initial": "true",
        "values": ["true", "False", "cold"],
    }
    action = model["actions"][0]
    action["params"] = {
        "tag": {"type": "enum", "initial": "cold", "values": ["cold", "False", "true"]}
    }
    action["guard"] = 'label == tag and label != "cold"'
    doc = compile_model(source_for(model))
    expr = doc.expressions[("actions", 0, "guard")]
    assert expr.evaluate({"label": "true", "tag": "true"}) is True
    assert expr.evaluate({"label": "False", "tag": "true"}) is False
    assert expr.evaluate({"label": "cold", "tag": "cold"}) is False
