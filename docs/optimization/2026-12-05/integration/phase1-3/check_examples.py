"""Verify the bundled protected scenarios using the shipped catalog loader."""

import json

from rulebreak.api.examples import CATALOG, load_example
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens

rows = []
for item in CATALOG:
    source, goldens = load_example(item.id)
    engine = Engine(compile_model(source))
    cases = tuple(
        GoldenCase.from_data(g.model_dump(exclude_none=True), engine.actors[0])
        for g in goldens
    )
    for result in evaluate_goldens(engine, cases):
        rows.append({"example": item.id, "id": result.id, "passed": result.passed})
print(json.dumps(rows, indent=2))
assert rows and all(r["passed"] for r in rows)
