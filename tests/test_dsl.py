"""Acceptance tests for the untrusted model boundary, using synthetic score models."""

from pathlib import Path

import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from rulebreak.dsl.compiler import CompileError, compile_model

SOURCE = (Path(__file__).parents[1] / "examples/club-attendance/model.yaml").read_text()


def test_canonical_source_hash_and_spans():
    compiled = compile_model(SOURCE)
    alternate = yaml.safe_load(SOURCE)
    alternate["actions"][0]["guard"] = "( not   joined )"
    assert compile_model(yaml.safe_dump(alternate)).digest == compiled.digest
    path = ("actions", 0, "guard")
    assert "not joined" in SOURCE.splitlines()[compiled.spans[path][0] - 1]


@pytest.mark.parametrize(
    "source",
    [
        "schema_version: 1\nschema_version: 1",
        "a: &item []\nb: *item",
        "x: !custom value",
        "x: [" * 40 + "0" + "]" * 40,
        " " * (256 * 1024 + 1),
        SOURCE.replace("not joined", "undefined_field"),
        SOURCE.replace("not joined", "reward + 1"),
        SOURCE.replace("not joined", "joined()"),
        SOURCE.replace("add_contribution: attended", "add_contribution: missing"),
        SOURCE.replace("set: lifetime_attended", "set: attended_in_membership"),
    ],
)
def test_rejects_invalid_document(source):
    with pytest.raises(CompileError) as captured:
        compile_model(source)
    assert captured.value.code and captured.value.message


@given(st.text(alphabet="abc(){}#: &*012", min_size=0, max_size=90))
def test_arbitrary_text_has_typed_diagnostic(text):
    with pytest.raises(CompileError):
        compile_model(text)


def test_editing_a_form_does_not_mutate_the_compiled_revision():
    base = compile_model(SOURCE)
    form = base.model
    form.actions[0].effects.clear()
    assert base.model.actions[0].effects
    assert base.digest == compile_model(SOURCE).digest
    with pytest.raises(TypeError):
        base.expressions[("terminal",)] = base.expressions[("endpoint",)]
