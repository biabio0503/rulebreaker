"""The bootstrap contract accepts only finite, explicitly typed fixture data."""

import pytest
from pydantic import ValidationError

from rulebreak.dsl.schema import Action, EnumField, IntField, Range


def test_integer_bounds_are_inclusive():
    assert Range(min=1, max=1, initial=1).initial == 1


@pytest.mark.parametrize("initial", [2, True, "1", 2**40])
def test_invalid_integer_initial(initial):
    with pytest.raises(ValidationError):
        IntField.model_validate({"type": "int", "min": 0, "max": 1, "initial": initial})


def test_enum_initial_must_belong_to_unique_domain():
    for values, initial in [(["a", "a"], "a"), (["a"], "b")]:
        with pytest.raises(ValidationError):
            EnumField.model_validate(
                {"type": "enum", "initial": initial, "values": values}
            )


def test_every_effect_has_exactly_one_operation():
    with pytest.raises(ValidationError):
        Action.model_validate(
            {"id": "read", "effects": [{"add_reward": 1, "set": "r", "value": 1}]}
        )


@pytest.mark.parametrize(
    "case", ["club-attendance", "quest-receipt", "volunteer-points"]
)
def test_shipped_yaml_conforms_to_model_schema(case):
    from pathlib import Path

    import yaml

    from rulebreak.dsl.schema import Model

    path = Path(__file__).resolve().parents[1] / "examples" / case / "model.yaml"
    model = Model.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    assert model.id == case
    assert Model.model_validate(model.model_dump(by_alias=True)) == model
