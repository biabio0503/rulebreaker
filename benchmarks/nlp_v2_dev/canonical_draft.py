"""Counterpart to direct IR prediction: require full source coverage and compile controlled prose."""

import json
import re
import subprocess
from pathlib import Path

from foundation_draft import numbers
from pydantic import BaseModel, ConfigDict, Field
from rulebreak.drafts.templates import draft_text


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source: str = Field(min_length=1, max_length=4000)
    rendering: str = Field(min_length=1, max_length=512)


class Translation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    complete: bool
    clauses: list[Line] = Field(max_length=32)


def decode(text, response):
    raw = Translation.model_validate(response)
    if not raw.complete or not raw.clauses:
        return {"reason": "unsupported"}
    # Exact sentence correspondence avoids silently dropping an exception on a
    # separate line. It is necessary evidence, not a proof of paraphrase equivalence.
    originals = {m[0].strip() for m in re.finditer(r"[^.;。\n]+", text) if m[0].strip()}
    grounded = {c.source.rstrip(".。;").strip() for c in raw.clauses}
    if grounded != originals:
        return {"reason": "source_coverage"}
    for c in raw.clauses:
        supported_numbers = numbers(c.source)
        values = numbers(c.rendering)
        if not values <= supported_numbers:
            return {"reason": "amount_evidence"}
    canonical = ". ".join(c.rendering.rstrip(". ") for c in raw.clauses) + "."
    interpreted = draft_text(canonical)
    if len(interpreted.candidates) != 1 or interpreted.questions:
        return {"reason": "controlled_parse_failed"}
    item = interpreted.candidates[0]
    return {"reason": "candidate", "source": item.source, "sha256": item.sha256}


def predict(text: str, binary: Path) -> dict:
    try:
        response = subprocess.run(
            [str(binary)],
            input=text,
            text=True,
            capture_output=True,
            check=True,
            timeout=17,
        )
        if len(response.stdout) > 32000:
            return {"reason": "oversized"}
        return decode(text, json.loads(response.stdout))
    except subprocess.TimeoutExpired:
        return {"reason": "timeout"}
    except subprocess.CalledProcessError:
        return {"reason": "provider_unavailable"}
    except (ValueError, KeyError):
        return {"reason": "schema_error"}
