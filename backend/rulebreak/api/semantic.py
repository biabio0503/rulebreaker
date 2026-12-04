"""Analyze, replay and repair the current editor contents under one semantic contract."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from threading import BoundedSemaphore
from typing import Literal

from fastapi import APIRouter
from pydantic import Field, ValidationError, model_validator

from rulebreak.api.models import DTO, Error, Golden
from rulebreak.api.wire import EditDTO, GoldenEvidence
from rulebreak.dsl.compiler import Compiled, CompileError, compile_model
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.properties import PropertyBinder, PropertyError
from rulebreak.dsl.schema import SemanticProperty
from rulebreak.dsl.source import Path, load_source
from rulebreak.engine import Engine, Move
from rulebreak.verify.board_reference import ReferenceCheck
from rulebreak.verify.board_types import BoardMove, move_key, precise
from rulebreak.verify.semantic_types import (
    SemanticRequest,
    SemanticResult,
    SemanticWitness,
    StateObservation,
)

router = APIRouter(prefix="/api/v1/semantic")
legacy_router = APIRouter(prefix="/api/v1/semantic")
_capacity = BoundedSemaphore(2)


class IntentFileInput(DTO):
    source: str = Field(min_length=1, max_length=262144)
    intent_source: str = Field(min_length=1, max_length=262144)


class IntentFile(DTO):
    properties: list[SemanticProperty] = Field(min_length=1, max_length=64)


@router.post("/intent-file")
def read_intent_file(data: IntentFileInput) -> IntentFile:
    """Validate standalone user intent without merging it into the executable rules."""
    model = compile_model(data.source).model
    value, spans = load_source(data.intent_source)

    def issue(path: Path, message: str) -> CompileError:
        anchor = path
        while anchor and anchor not in spans:
            anchor = anchor[:-1]
        return CompileError("INVALID_INTENT", message, path, spans.get(anchor, (1, 1)))

    try:
        document = IntentFile.model_validate(value)
    except ValidationError as exc:
        err = exc.errors(include_input=False, include_url=False)[0]
        raise issue(err["loc"], err["msg"]) from None
    names = {prop.id for prop in model.obligations}
    binder = PropertyBinder(model)
    for i, prop in enumerate(document.properties):
        if prop.id in names:
            raise issue(
                ("properties", i, "id"),
                "Choose a unique property ID across the model and the intent file.",
            )
        names.add(prop.id)
        try:
            binder.bind(prop)
        except PropertyError as err_prop:
            raise issue(("properties", i, *err_prop.field), str(err_prop)) from None
    return document


class SemanticInput(DTO):
    source: str = Field(min_length=1, max_length=262144)
    contract: SemanticRequest
    reference: str | None = Field(default=None, min_length=1, max_length=262144)
    goldens: list[Golden] = Field(default_factory=list, max_length=128)

    @model_validator(mode="after")
    def reference_mode(self) -> SemanticInput:
        if (self.contract.mode == "reference") != (self.reference is not None):
            raise ValueError("Provide a reference model only for reference comparison.")
        return self


class FindingImpact(DTO):
    severity: Literal["unrated", "medium", "high"]
    reason: Literal[
        "intent_not_confirmed", "game_result_or_progress", "observable_rule_violation"
    ]

    @classmethod
    def for_witness(cls, witness: SemanticWitness) -> FindingImpact:
        """Rate observed effects on play only after the underlying duty is confirmed."""
        if witness.certainty != "CONFIRMED":
            return cls(severity="unrated", reason="intent_not_confirmed")
        touches_result = any(
            location.path[:1] == ["outcomes"] for location in witness.causes
        )
        if touches_result or witness.kind in {
            "outcome",
            "terminal",
            "deadlock",
            "closed_cycle",
            "reachability",
            "contradiction",
        }:
            return cls(severity="high", reason="game_result_or_progress")
        return cls(severity="medium", reason="observable_rule_violation")


class SemanticReport(SemanticResult):
    impacts: list[FindingImpact]
    evidence_hashes: list[str]


class EvidenceReceipt(DTO):
    sha256: str = Field(pattern="^[0-9a-f]{64}$")
    kind: str = Field(min_length=1, max_length=80)
    property_id: str = Field(min_length=1, max_length=160)
    actor: str = Field(min_length=1, max_length=64)
    moves: list[BoardMove] = Field(max_length=256)


class ReplayInput(SemanticInput):
    candidate_hash: str = Field(pattern="^[0-9a-f]{64}$")
    reference_hash: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    witness: SemanticWitness | None = None
    receipt: EvidenceReceipt | None = None

    @model_validator(mode="after")
    def one_witness(self) -> ReplayInput:
        if (self.witness is None) == (self.receipt is None):
            raise ValueError(
                "Provide one complete witness or one compact evidence receipt."
            )
        return self


def fingerprint(witness: SemanticWitness) -> str:
    encoded = json.dumps(
        witness.model_dump(mode="json"),
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class SemanticReplay(DTO):
    matched: bool


class ObservationReplayInput(SemanticInput):
    observation: StateObservation
    candidate_hash: str = Field(pattern="^[0-9a-f]{64}$")
    reference_hash: str = Field(pattern="^[0-9a-f]{64}$")


class ObservationStep(DTO):
    before: Scalar
    after: Scalar
    allowed: bool | None


class ObservationReplay(DTO):
    matched: bool
    candidate: list[ObservationStep]
    reference: list[ObservationStep]


def field_steps(
    engine: Engine, actor: str, field: str, moves: list[Move], observed_at: int
) -> tuple[list[ObservationStep], dict[str, Scalar]]:
    """Replay one actor's field and return the state before the observed action."""
    initial = engine.snapshot(engine.initial, actor)["state"][field]
    result = [ObservationStep(before=initial, after=initial, allowed=None)]
    trace = engine.replay(moves)
    for step in trace.steps:
        result.append(
            ObservationStep(
                before=result[-1].after,
                after=engine.snapshot(step.after, actor)["state"][field],
                allowed=step.allowed,
            )
        )
    before = trace.steps[observed_at - 1].before if observed_at else engine.initial
    return result, engine.snapshot(before, actor)["state"]


@router.post("/observation-replay")
def replay_observation(data: ObservationReplayInput) -> ObservationReplay:
    """Replay both editions' recorded moves against the original unsaved models."""
    with models(data) as (base, reference):
        if reference is None:
            raise Error(422, "REFERENCE_REQUIRED", "비교할 기준 판본을 입력하세요.")
        if (
            base.digest != data.candidate_hash
            or reference.digest != data.reference_hash
        ):
            raise Error(
                409, "STALE_OBSERVATION", "판본이 바뀌었습니다. 다시 분석하세요."
            )
        item = data.observation
        length = len(item.moves)
        try:
            pair = ReferenceCheck(
                Engine(base), Engine(reference), data.contract.alignment
            )
        except ValueError as exc:
            raise Error(422, "UNALIGNED_OBSERVATION", str(exc)) from exc

        def word(steps: list[BoardMove]) -> list[Move]:
            return [
                Move(m.actor, m.action, tuple(sorted(m.params.items()))) for m in steps
            ]

        prefix, other_prefix = word(item.moves), word(item.reference_moves)
        moves = word(item.read_moves) if item.read_moves else prefix
        other = (
            word(item.reference_read_moves)
            if item.reference_read_moves
            else other_prefix
        )
        choices = {
            (move_key(choice.candidate), move_key(choice.reference))
            for choice in pair.choices
            if choice.reference
        }
        if (
            len(moves) > data.contract.bounds.depth
            or pair.actors.get(item.reference_actor) != item.actor
            or pair.fields.get(item.field) != item.candidate_field
            or length != len(other_prefix)
            or len(moves) != len(other)
            or list(map(move_key, moves[:length])) != list(map(move_key, prefix))
            or list(map(move_key, other[:length])) != list(map(move_key, other_prefix))
            or any(
                (move_key(cmove), move_key(rmove)) not in choices
                for cmove, rmove in zip(moves, other, strict=True)
            )
        ):
            raise Error(
                422, "UNALIGNED_OBSERVATION", "두 판본의 관찰 수순을 확인하세요."
            )
        candidate_steps, current = field_steps(
            pair.c, item.actor, item.candidate_field, moves, length
        )
        reference_steps, baseline = field_steps(
            pair.r, item.reference_actor, item.field, other, length
        )
        c, r = candidate_steps[length], reference_steps[length]
        matched = (
            all(s.allowed for s in candidate_steps[1:-1])
            and all(s.allowed for s in reference_steps[1:-1])
            and (length == 0 or c.allowed is True or r.allowed is True)
            and item.basis
            == (
                "initial"
                if not length
                else "permission"
                if c.allowed != r.allowed
                else "effect"
            )
            and precise(c.after) != precise(r.after)
            and c.allowed is item.candidate_allowed
            and r.allowed is item.reference_allowed
            and precise(c.before) == precise(item.candidate_before)
            and precise(r.before) == precise(item.reference_before)
            and precise(c.after) == precise(item.candidate_after)
            and precise(r.after) == precise(item.reference_after)
        )
        for name, recorded in item.context.items():
            mapped = pair.fields.get(name, name)
            if (
                name not in baseline
                or mapped not in current
                or precise(baseline[name]) != precise(recorded)
                or precise(current[mapped]) != precise(recorded)
            ):
                matched = False
                break
        return ObservationReplay(
            matched=matched, candidate=candidate_steps, reference=reference_steps
        )


class SemanticPatch(DTO):
    protected_scenarios: list[GoldenEvidence]
    source: str
    digest: str
    edits: list[EditDTO]
    protected_steps: int
    original_steps: int
    contract_steps: int
    counterfactual_steps: int
    progress_moves: int
    visited: int
    verification: str


class RepairDifferenceDTO(DTO):
    first_digest: str
    second_digest: str
    actor: str
    property_id: str
    first_value: Scalar
    second_value: Scalar
    moves: list[BoardMove]


class SemanticRepairs(DTO):
    original_scenarios: list[GoldenEvidence]
    status: str
    attempted: int
    candidates: list[SemanticPatch]
    rejections: dict[str, int]
    ambiguity: RepairDifferenceDTO | None = None


@contextmanager
def models(data: SemanticInput) -> Iterator[tuple[Compiled, Compiled | None]]:
    if not _capacity.acquire(blocking=False):
        raise Error(
            429, "SEMANTIC_BUSY", "두 검사가 진행 중입니다. 잠시 후 다시 시도하세요."
        )
    try:
        yield (
            compile_model(data.source),
            compile_model(data.reference) if data.reference else None,
        )
    finally:
        _capacity.release()


@router.post("/analyze")
def analyze(data: SemanticInput) -> SemanticReport:
    with models(data) as (base, reference):
        return semantic_report(base, data.contract, reference)


def semantic_report(
    base: Compiled,
    contract: SemanticRequest,
    reference: Compiled | None,
    *,
    count_execution: bool = False,
) -> SemanticReport:
    """Bind execution evidence to the v1 witness fingerprints."""
    from rulebreak.verify.semantic_v2 import verify_semantic

    result = verify_semantic(
        base, contract, reference=reference, count_execution=count_execution
    )
    return SemanticReport(
        **dict(result),
        evidence_hashes=[fingerprint(w) for w in result.findings],
        impacts=[FindingImpact.for_witness(w) for w in result.findings],
    )


@router.post("/replay")
def replay(data: ReplayInput) -> SemanticReplay:
    from rulebreak.verify.semantic_v2 import replay_semantic_witness

    with models(data) as (base, reference):
        if (
            base.digest != data.candidate_hash
            or (reference.digest if reference else None) != data.reference_hash
        ):
            raise Error(
                409, "STALE_WITNESS", "규칙이나 기준이 바뀌었습니다. 다시 분석하세요."
            )
        if data.receipt:
            from rulebreak.verify.semantic_v2 import (
                legacy_witnesses,
                semantic_trace_findings,
                verify_semantic,
            )

            receipt = data.receipt
            if receipt.kind in {"closed_cycle", "deadlock", "reachability"}:
                findings = verify_semantic(
                    base, data.contract, reference=reference
                ).findings
            else:
                try:
                    findings = semantic_trace_findings(
                        base,
                        data.contract,
                        receipt.moves,
                        reference=reference,
                        property_id=receipt.property_id,
                        actor=receipt.actor,
                    )
                except ValueError:
                    return SemanticReplay(matched=False)

            def choices(moves: list[BoardMove]) -> list[object]:
                return [
                    move_key(Move(m.actor, m.action, tuple(m.params.items())))
                    for m in moves
                ]

            bound = [
                w
                for w in findings
                if w.kind == receipt.kind
                and w.property_id == receipt.property_id
                and w.actor == receipt.actor
                and choices(w.moves) == choices(receipt.moves)
            ]
            return SemanticReplay(
                matched=any(fingerprint(w) == receipt.sha256 for w in bound)
                or any(
                    fingerprint(w) == receipt.sha256
                    for w in legacy_witnesses(base, data.contract, bound, reference)
                )
            )
        assert data.witness is not None
        return SemanticReplay(
            matched=replay_semantic_witness(
                base, data.contract, data.witness, reference=reference
            )
        )


@legacy_router.post("/repair")
def repair(data: SemanticInput) -> SemanticRepairs:
    from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens
    from rulebreak.patch.semantic_v2 import repair_semantic

    with models(data) as (base, reference):
        cases = tuple(
            GoldenCase.from_data(g.model_dump(), base.model.actors[0])
            for g in data.goldens
        )
        result = repair_semantic(
            base, data.contract, reference=reference, goldens=cases
        )
        return SemanticRepairs(
            original_scenarios=[
                GoldenEvidence.model_validate(asdict(case))
                for case in evaluate_goldens(Engine(base), cases)
            ]
            if cases
            else [],
            status=result.status,
            attempted=result.attempted,
            rejections=result.rejections,
            ambiguity=RepairDifferenceDTO.model_validate(asdict(result.ambiguity))
            if result.ambiguity
            else None,
            candidates=[
                SemanticPatch(
                    protected_scenarios=[
                        GoldenEvidence.model_validate(asdict(case))
                        for case in patch.protected_scenarios
                    ],
                    source=patch.source,
                    digest=patch.digest,
                    edits=[
                        EditDTO.model_validate({**asdict(e), "path": list(e.path)})
                        for e in patch.edits
                    ],
                    protected_steps=patch.protected_steps,
                    original_steps=patch.original_steps,
                    contract_steps=patch.contract_steps,
                    counterfactual_steps=patch.counterfactual_steps,
                    progress_moves=patch.progress_moves,
                    visited=patch.visited,
                    verification=patch.verification,
                )
                for patch in result.candidates
            ],
        )
