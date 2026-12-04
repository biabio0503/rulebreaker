"""Experimental single-counter decoder. Only the local research harness calls it."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from rulebreak.drafts.board_language import NUMBER, parse_count
from rulebreak.drafts.board_model import Board, integer, write
from rulebreak.drafts.templates import Mapping, candidate
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Choice(Schema):
    source: str = Field(min_length=1, max_length=4000)
    delta: int = Field(ge=-128, le=128)
    boundary: Literal["reject", "stopAtBoundary"]


class Position(Schema):
    status: Literal["supported", "needsClarification", "unsupported"]
    question: str = Field(max_length=600)
    setupSource: str = Field(max_length=4000)
    initial: int = Field(ge=-128, le=128)
    minimum: int = Field(ge=-128, le=128)
    maximum: int = Field(ge=-128, le=128)
    moves: list[Choice] = Field(max_length=16)
    endingSource: str = Field(max_length=4000)
    terminalAt: int | None = Field(default=None, ge=-128, le=128)


def source_span(text, excerpt):
    if not excerpt or text.count(excerpt) != 1:
        raise ValueError("ungrounded_source")
    lo = text.index(excerpt)
    return lo, lo + len(excerpt)


def numbers(surface):
    values = set()
    for match in re.finditer(
        rf"(?<![A-Za-z0-9]){NUMBER}(?![A-Za-z0-9])", surface.lower()
    ):
        values.add(parse_count(match[0]))
    if re.search(r"empty|nothing|비어|빈 |없으면|없을", surface, re.IGNORECASE):
        values.add(0)
    return values


def decoded(text, data):
    reading = Position.model_validate(data)
    if reading.status != "supported" or reading.question.strip():
        reason = "model_question" if reading.question.strip() else reading.status
        return {
            "reason": reason,
            "questions": [reading.question] if reading.question.strip() else [],
        }
    if not reading.moves or not reading.minimum <= reading.initial <= reading.maximum:
        raise ValueError("invalid_domain")
    if reading.initial not in numbers(reading.setupSource):
        raise ValueError("initial_evidence")
    if len({m.delta for m in reading.moves}) != len(reading.moves):
        raise ValueError("indistinct_actions")
    spans = [source_span(text, reading.setupSource)]
    board = Board(["p1"])
    board.state["counter"] = {
        **integer(reading.initial, reading.maximum),
        "min": reading.minimum,
    }
    mappings = [Mapping(*spans[0], "state.counter.initial")]
    if reading.terminalAt is not None:
        if (
            not reading.minimum <= reading.terminalAt <= reading.maximum
            or reading.terminalAt not in numbers(reading.endingSource)
        ):
            raise ValueError("terminal_evidence")
        spans.append(source_span(text, reading.endingSource))
        board.terminal = f"counter == {reading.terminalAt}"
        mappings.append(Mapping(*spans[-1], "terminal"))
    elif reading.endingSource:
        raise ValueError("untranslated_ending")
    for i, move in enumerate(reading.moves):
        spans.append(source_span(text, move.source))
        if not move.delta or abs(move.delta) not in numbers(move.source):
            raise ValueError("amount_evidence")
        nxt = f"counter {'+' if move.delta > 0 else '-'} {abs(move.delta)}"
        bound = reading.maximum if move.delta > 0 else reading.minimum
        within = f"{nxt} {'<=' if move.delta > 0 else '>='} {bound}"
        guard: str | bool = within
        effects = [write("counter", nxt)]
        if move.boundary == "stopAtBoundary":
            if not re.search(r"stop at|stay at|clamp|멈춘다|고정", text, re.IGNORECASE):
                raise ValueError("unsubstantiated_clamp")
            guard = True
            effects = [
                write("counter", nxt, within),
                write("counter", bound, f"not ({within})"),
            ]
        board.actions.append(
            {"id": f"choice_{i + 1}", "guard": guard, "effects": effects}
        )
        mappings.append(Mapping(*spans[-1], f"actions[{i}]"))
    # A source link must touch each sentence. Also check executable transitions
    # throughout the reachable projection against independent integer arithmetic.
    for sentence in re.finditer(r"[^.。;\n]+", text):
        if sentence[0].strip() and not any(
            a < sentence.end() and b > sentence.start() for a, b in spans
        ):
            raise ValueError("unaccounted_sentence")
    item = candidate(
        "experimental-counter",
        "온디바이스 모델 · 원문 의미 검토",
        board.model(),
        mappings,
        [],
    )
    engine = Engine(compile_model(item.source))
    todo = [(reading.initial, engine.initial)]
    seen = set()
    while todo:
        x, state = todo.pop()
        if x in seen:
            continue
        seen.add(x)
        for index, choice in enumerate(reading.moves):
            move = next(m for m in engine.moves if m.action == f"choice_{index + 1}")
            result = engine.step(state, move)
            y = x + choice.delta
            legal = x != reading.terminalAt and (
                choice.boundary == "stopAtBoundary"
                or reading.minimum <= y <= reading.maximum
            )
            y = max(reading.minimum, min(reading.maximum, y)) if legal else x
            if (
                result.allowed,
                engine.snapshot(result.after, "p1")["state"]["counter"],
            ) != (legal, y):
                raise ValueError("transition_verification")
            if legal:
                todo.append((y, result.after))
    return {"reason": "candidate", "source": item.source, "sha256": item.sha256}


def predict(text: str, binary: Path) -> dict:
    """Pass only one synthetic text to the binary via stdin; enforce the contract wall time."""
    try:
        ran = subprocess.run(
            [str(binary)],
            input=text,
            text=True,
            capture_output=True,
            check=True,
            timeout=17,
        )
        if len(ran.stdout) > 32000:
            return {"reason": "oversized"}
        return decoded(text, json.loads(ran.stdout))
    except subprocess.TimeoutExpired:
        return {"reason": "timeout"}
    except subprocess.CalledProcessError:
        return {"reason": "provider_unavailable"}
    except (ValueError, KeyError) as e:
        return {"reason": str(e)[:200] if type(e) is ValueError else "schema_error"}
