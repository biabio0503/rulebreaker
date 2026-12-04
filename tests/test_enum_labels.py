"""Display bindings survive the public draft/edit/save path without changing legal moves."""

from itertools import product
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_legacy_app
from rulebreak.drafts.templates import draft_text
from rulebreak.dsl.compiler import CompileError, compile_model
from rulebreak.engine import Engine, Move

FIRST = " When the EmberSeal forces you to discard the IvyBell, you are eliminated from the round."


@pytest.mark.parametrize(
    ("sentence", "cause", "card"),
    [
        (FIRST, "EmberSeal", "IvyBell"),
        (
            "If the IvyBell requires you to discard the EmberSeal, you are eliminated from the round.",
            "IvyBell",
            "EmberSeal",
        ),
        (
            "바다별의 지시로 솔방울을 버리면 이번 라운드에서 탈락한다.",
            "바다별",
            "솔방울",
        ),
        (
            "When the   RaVeN forces you to discard the RAVEN, you are eliminated from the round.",
            "RaVeN",
            "RAVEN",
        ),
    ],
)
def test_public_event_binds_roles_to_their_exact_original_spans(sentence, cause, card):
    (candidate,) = draft_text(sentence).candidates
    model = compile_model(candidate.source)
    action = model.model.actions[0]
    for name, noun in (("cause", cause), ("card", card)):
        field = action.params[name]
        assert field.values == ["specified", "other"]
        assert field.labels == {"specified": noun}
        exact = [
            m
            for m in candidate.mapping
            if m.field == f"actions[0].params.{name}.labels.specified"
        ]
        assert len(exact) == 1 and sentence[exact[0].start : exact[0].end] == noun
    engine = Engine(model)
    for forced, trigger, target in product(
        (False, True), ("specified", "other"), ("specified", "other")
    ):
        step = engine.step(
            engine.initial,
            Move(
                "p1",
                "discard",
                (("forced", forced), ("cause", trigger), ("card", target)),
            ),
        )
        assert step.allowed
        assert engine.snapshot(step.after, "p1")["state"]["eliminated"] is (
            forced and trigger == "specified" and target == "specified"
        )


def test_edit_save_and_readback_keep_labels_and_legacy_digest(tmp_path: Path):
    with TestClient(
        create_legacy_app(tmp_path / "db"), base_url="http://127.0.0.1:8000"
    ) as c:
        (candidate,) = c.post("/api/v1/draft", json={"text": FIRST}).json()[
            "candidates"
        ]
        raw = yaml.safe_load(candidate["source"])
        for field in [*raw["state"].values(), *raw["actions"][0]["params"].values()]:
            field.pop("labels", None)
        legacy_digest = compile_model(yaml.safe_dump(raw)).digest
        assert (
            candidate["sha256"]
            == legacy_digest
            == "049fb9536eaf68bd7f988d5dcf5586515e288f47ec45f09f4f065298d0df0eab"
        )
        project = c.post(
            "/api/v1/projects",
            json={"name": "Rune bindings", "source": candidate["source"]},
        ).json()
        previous = c.get("/api/v1/revisions/" + project["head_id"]).json()
        ast = previous["ast"]
        ast["actions"][0]["params"]["cause"]["labels"]["specified"] = "다른 문양"
        rendered = c.post("/api/v1/render-model", json={"ast": ast})
        assert rendered.status_code == 200
        edited = rendered.json()
        saved = c.post(
            "/api/v1/projects/" + project["id"] + "/revisions",
            json={"parent_id": previous["id"], "source": edited["source"]},
        )
        assert saved.status_code == 201 and saved.json()["sha256"] == legacy_digest
        assert saved.json()["id"] != previous["id"]
        for revision, label in [
            (saved.json()["id"], "다른 문양"),
            (previous["id"], "EmberSeal"),
        ]:
            record = c.get("/api/v1/revisions/" + revision).json()
            assert (
                yaml.safe_load(record["source"])["actions"][0]["params"]["cause"][
                    "labels"
                ]["specified"]
                == label
            )
            assert (
                record["ast"]["actions"][0]["params"]["cause"]["labels"]["specified"]
                == label
            )


@pytest.mark.parametrize(
    "labels",
    [
        {"missing": "Rune"},
        {"specified": ""},
        {"specified": " "},
        {"specified": "a" * 81},
        {"specified": "bad\nline"},
        {"specified": "a\u202eb"},
        {"specified": 43},
    ],
)
def test_label_domain_and_safe_printable_limits(labels):
    (candidate,) = draft_text(FIRST).candidates
    raw = yaml.safe_load(candidate.source)
    raw["actions"][0]["params"]["cause"]["labels"] = labels
    with pytest.raises(CompileError):
        compile_model(yaml.safe_dump(raw))
