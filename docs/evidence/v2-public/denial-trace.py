"""Locate the two different guard rejections in the ordinary development BFS."""

import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from diagnose import (
    REV,
    historical_backend,
    legacy_trials,
    load_baseline,
    reference_run,
    replay_engines,
)

CASE = "8197f37c2d85ede0"


def run_trace(api, trial, models, frozen):
    from rulebreak.engine import Engine

    request = api.SemanticRequest.model_validate(trial.input("reference")["request"])
    candidate, reference = models
    goal = trial.baseline["witness"]
    first = next(
        w
        for w in frozen["findings"]
        if w["kind"] == "permission"
        and w["moves"][-1]["action"] == goal[-1]
        and w["actual"]
        and w["certainty"] == "CONFIRMED"
    )
    words = {
        "first_report": first["moves"],
        "registered": [
            {"actor": candidate.model.actors[0], "action": a, "params": {}}
            for a in goal
        ],
    }
    held = {}
    ref_engine = Engine(reference)
    for label, word in words.items():
        moves = [
            api.Move(m["actor"], m["action"], tuple(m["params"].items())) for m in word
        ]
        held[label] = {
            "word": word,
            "frames": replay_engines(models, word, trial),
            "reference_denial_site": ref_engine.rejection_site(
                ref_engine.replay(moves).steps[-1]
            ),
        }

    class Observer(api._Machine):
        attempts = 0

        def initial(self):
            start, facts = super().initial()
            self.parents = {start: ()}
            return start, facts

        def step(self, world, choice):
            Observer.attempts += 1
            dest, findings = super().step(world, choice)
            path = self.parents[world] + (choice.candidate,)
            if dest is not None:
                self.parents.setdefault(dest, path)
            if choice.candidate.action != goal[-1] or len(path) != len(goal):
                return dest, findings
            packed = [api.BoardMove.of(m).model_dump() for m in path]
            for row in held.values():
                if packed == row["word"]:
                    row["automatic_attempt"] = Observer.attempts
                    row["automatic_observations"] = [
                        [w.property_id, w.expected, w.actual, w.certainty]
                        for w in findings
                    ]
            return dest, findings

    with patch.object(api, "_Machine", Observer):
        res = api.verify_semantic(candidate, request, reference=reference).model_dump(
            mode="json"
        )
    assert all(
        res[k] == v for k, v in frozen.items() if k not in {"elapsed_ms", "rss_bytes"}
    )
    for row in held.values():
        assert row["automatic_observations"] == [
            ["permission", False, True, "CONFIRMED"]
        ]
        row["submitted_before"] = any(
            w["moves"] == row["word"] for w in frozen["findings"]
        )
    return {
        "revision": REV,
        "id": CASE,
        "registered_check": trial.truth,
        "policy": trial.policy,
        "attempts": Observer.attempts,
        "states": res["states"],
        "paths": held,
    }


if __name__ == "__main__":
    reference_run.SPLITS = {"dev": 90}
    trial = next(t for t in legacy_trials() if t.key == CASE)
    _, packets = load_baseline()
    with tempfile.TemporaryDirectory() as tmp:
        backend, _ = historical_backend(REV, Path(tmp))
        sys.path.insert(0, str(backend))
        from rulebreak.dsl.compiler import compile_model
        from rulebreak.verify import semantic_v2 as api

        models = [compile_model(s) for s in (trial.candidate, trial.reference)]
        print(
            json.dumps(
                run_trace(api, trial, models, packets[CASE + "/reference"]), indent=2
            )
        )
