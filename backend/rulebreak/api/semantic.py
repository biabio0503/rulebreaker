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
from rulebreak.verify.board_types import BoardMove, move_key
from rulebreak.verify.cause_types import CauseAnalysis
from rulebreak.verify.semantic_types import (
    SemanticRequest,
    SemanticResult,
    SemanticWitness,
)

router = APIRouter(prefix="/api/v1/semantic")
legacy_router = APIRouter(prefix="/api/v1/semantic")
_capacity = BoundedSemaphore(2)


class IntentFileInput(DTO):
    source: str = Field(min_length=1, max_length=262144)
    intent_source: str = Field(min_length=1, max_length=262144)


class IntentFile(DTO):
    properties: list[SemanticProperty] = Field(min_length=1, max_length=64)
    include_rule_checks: bool = Field(
        default_factory=lambda: False, exclude_if=lambda enabled: not enabled
    )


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
    goldens: list[Golden] = Field(default_factory=list, max_length=128)


class CauseInput(SemanticInput):
    candidate_hash: str = Field(pattern="^[0-9a-f]{64}$")
    witness: SemanticWitness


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
    witness: SemanticWitness | None = None
    receipt: EvidenceReceipt | None = None

    @model_validator(mode="after")
    def one_witness(self) -> ReplayInput:
        if (self.witness is None) == (self.receipt is None):
            raise ValueError(
                "Provide one complete witness or one compact evidence receipt."
            )
        return self


def fingerprint(witness: SemanticWitness, *, archived_format: bool = False) -> str:
    document = witness.model_dump(mode="json")
    if archived_format:
        # Historical single-model receipts hashed these three empty placeholders.
        # Recreate those bytes only after independently verifying the current witness.
        document.update(reference_moves=[], reference_trace=[], reference_initial={})
    encoded = json.dumps(
        document,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class SemanticReplay(DTO):
    matched: bool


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
def compiled_input(data: SemanticInput) -> Iterator[Compiled]:
    if not _capacity.acquire(blocking=False):
        raise Error(
            429, "SEMANTIC_BUSY", "두 검사가 진행 중입니다. 잠시 후 다시 시도하세요."
        )
    try:
        yield compile_model(data.source)
    finally:
        _capacity.release()


@router.post("/analyze")
def analyze(data: SemanticInput) -> SemanticReport:
    with compiled_input(data) as base:
        return semantic_report(base, data.contract)


def semantic_report(
    base: Compiled,
    contract: SemanticRequest,
    *,
    count_execution: bool = False,
) -> SemanticReport:
    """Bind execution evidence to the v1 witness fingerprints."""
    from rulebreak.verify.semantic_v2 import verify_semantic

    result = verify_semantic(base, contract, count_execution=count_execution)
    return SemanticReport(
        **dict(result),
        evidence_hashes=[fingerprint(w) for w in result.findings],
        impacts=[FindingImpact.for_witness(w) for w in result.findings],
    )


@router.post("/causes")
def causes(data: CauseInput) -> CauseAnalysis:
    """Analyze interventions on a replayed witness under the supplied protections."""
    from rulebreak.patch.scenarios import GoldenCase
    from rulebreak.verify.cause_analysis import InvalidWitness, analyze_causes

    with compiled_input(data) as base:
        if base.digest != data.candidate_hash:
            raise Error(409, "STALE_WITNESS", "규칙이 바뀌었습니다. 다시 분석하세요.")
        goldens = tuple(
            GoldenCase.from_data(g.model_dump(), base.model.actors[0])
            for g in data.goldens
        )
        try:
            return analyze_causes(
                base, data.contract, data.witness, goldens, reject_invalid=True
            )
        except InvalidWitness:
            raise Error(
                422, "INVALID_WITNESS", "이 규칙과 계약에서 반례를 재생할 수 없습니다."
            ) from None


@router.post("/replay")
def replay(data: ReplayInput) -> SemanticReplay:
    from rulebreak.verify.semantic_v2 import replay_semantic_witness

    with compiled_input(data) as base:
        if base.digest != data.candidate_hash:
            raise Error(409, "STALE_WITNESS", "규칙이 바뀌었습니다. 다시 분석하세요.")
        if data.receipt:
            from rulebreak.verify.semantic_v2 import (
                legacy_witnesses,
                previous_witnesses,
                prior_permission_receipts,
                semantic_trace_findings,
                verify_semantic,
            )

            receipt = data.receipt
            if receipt.kind in {"closed_cycle", "deadlock", "reachability"}:
                findings = verify_semantic(base, data.contract).findings
            else:
                try:
                    findings = semantic_trace_findings(
                        base,
                        data.contract,
                        receipt.moves,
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

            def matches(w: SemanticWitness) -> bool:
                return fingerprint(w) == receipt.sha256 or (
                    fingerprint(w, archived_format=True) == receipt.sha256
                )

            return SemanticReplay(
                matched=any(matches(w) for w in bound)
                or any(
                    matches(w) for w in previous_witnesses(base, data.contract, bound)
                )
                or any(
                    matches(w)
                    for w in prior_permission_receipts(base, data.contract, bound)
                )
                or any(matches(w) for w in legacy_witnesses(base, data.contract, bound))
            )
        assert data.witness is not None
        return SemanticReplay(
            matched=replay_semantic_witness(base, data.contract, data.witness)
        )


@legacy_router.post("/repair")
def repair(data: SemanticInput) -> SemanticRepairs:
    from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens
    from rulebreak.patch.semantic_v2 import repair_semantic

    with compiled_input(data) as base:
        cases = tuple(
            GoldenCase.from_data(g.model_dump(), base.model.actors[0])
            for g in data.goldens
        )
        result = repair_semantic(base, data.contract, goldens=cases)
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
