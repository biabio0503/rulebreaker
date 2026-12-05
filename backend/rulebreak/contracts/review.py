"""Generate reviewable hypotheses and bind each decision to the exact review inputs."""

import json
from collections import defaultdict
from datetime import UTC, datetime
from hashlib import sha256

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.invariant_domains import necessary_values
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.dsl.schema import Model, SemanticProperty
from rulebreak.engine import Engine
from rulebreak.graph.contract_coverage import static_coverage
from rulebreak.verify.semantic_checks import Checks
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import verify_semantic
from rulebreak.verify.symmetry import shape

from .family import Transfer, transfers
from .questions import coverage_notes, logic_notes
from .types import (
    ContractAdoption,
    ContractReview,
    ContractSuggestion,
    ReviewNote,
    RiskCheck,
)


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _overlap(a: SemanticProperty, b: SemanticProperty) -> bool:
    if a.actor and b.actor and a.actor != b.actor:
        return False
    return all(a.params[k] == b.params[k] for k in a.params.keys() & b.params.keys())


def _extend(
    model: Model, request: SemanticRequest, props: list[SemanticProperty]
) -> SemanticRequest:
    keep_rules = request.mode == "rules" and bool(
        model.invariants or model.terminal is not False or model.outcomes
    )
    return SemanticRequest.model_validate(
        request.model_dump()
        | {
            "mode": "intent",
            "include_rule_checks": request.include_rule_checks or keep_rules,
            "properties": [*request.properties, *props],
        }
    )


CHANNELS = frozenset({"family", "logic", "coverage"})


def review_contracts(
    compiled: Compiled,
    request: SemanticRequest,
    *,
    check_risks: bool = False,
    channels: frozenset[str] = CHANNELS,
) -> ContractReview:
    """Use typed original duties and coverage gaps; optionally execute one bounded E1 search."""
    if not channels <= CHANNELS:
        raise ValueError("Unknown contract review channel.")
    engine = Engine(compiled)
    checks = Checks(engine, request).checks
    explicit = [b for b in checks if b.basis != "inferred"]
    model = engine.model
    coverage = static_coverage(engine, explicit)
    notes = logic_notes(model, explicit) if "logic" in channels else []
    if "coverage" in channels:
        notes.extend(coverage_notes(model, coverage))
    binder = PropertyBinder(model)
    contract_hash = _digest(request.model_dump())
    # The execution digest intentionally omits UI target bindings. Review depends on them.
    review_hash = _digest([model.model_dump(by_alias=True), contract_hash])
    used = {b.spec.id for b in checks}
    by_action: dict[str, dict[str, Transfer]] = defaultdict(dict)
    withheld: dict[str, set[str]] = defaultdict(set)
    eligible = []
    for b in explicit:
        if b.spec.action not in coverage.duties[b.spec.id].assertion_actions:
            continue
        clauses = b.when.children if b.when.op == "and" else (b.when,)
        if any(not values for values in necessary_values(b.when).values()) or any(
            clause.op == "not" and clause.children[0] in clauses for clause in clauses
        ):
            continue
        eligible.append(b)
    for item in (
        transfers(compiled, model, eligible)
        if "family" in channels and eligible
        else ()
    ):
        p = item.proposed
        assert p.action is not None
        exprs = binder.bind(p)
        original_row = coverage.duties[item.original.spec.id]
        outputs = {item.mapping.get(n, n) for n in original_row.constraint_variables}
        occupied = [
            b.spec.id
            for b in checks
            if (
                b.spec.action == p.action
                and _overlap(p, b.spec)
                and (
                    p.kind == "permission"
                    or b.spec.kind in {p.kind, "permission", "action_limit"}
                )
            )
            or (
                b.spec.id in coverage.duties
                and b.spec.kind
                in {"invariant", "terminal", "resource_conservation", "resource_growth"}
                and outputs.intersection(
                    coverage.duties[b.spec.id].constraint_variables
                )
            )
        ]
        if occupied:
            withheld[p.action].update(occupied)
            continue
        signature = _digest(
            [
                p.kind,
                p.criterion,
                p.actor,
                p.params,
                shape(exprs.when, {}),
                shape(exprs.expect, {}),
            ]
        )
        by_action[p.action].setdefault(signature, item)
    suggestions: list[ContractSuggestion] = []
    for action, candidates in sorted(by_action.items()):
        for sig, item in sorted(candidates.items()):
            p = item.proposed
            if any(
                other != sig
                and _overlap(p, rival.proposed)
                and rival.proposed.kind == p.kind
                for other, rival in candidates.items()
            ):
                withheld[action].add("서로 다른 원본 계약")
                continue
            if len(request.properties) + len(suggestions) >= 64:
                withheld[action].add("외부 계약 수 한도")
                continue
            ident = "proposal_" + _digest([action, sig])[:20]
            while ident in used:
                ident = "proposal_" + _digest(ident)[:20]
            used.add(ident)
            p = p.model_copy(update={"id": ident})
            suggestions.append(
                ContractSuggestion(
                    token=_digest([review_hash, p.model_dump(), item.original.spec.id]),
                    original=item.original.spec,
                    proposed=p,
                    roles=item.mapping,
                    rationale=f"{item.original.spec.action}와 {action}의 대응 역할, 실행 가드, 조건부 쓰기 대상을 확인하고 전건·기대식의 시점을 보존했습니다.",
                    exception=(
                        "수량 변화가 서로 다릅니다. 의도된 비용·보상이면 거절하세요."
                        if item.rate_differs
                        else "역할이 같아도 특수 능력·가격·면제 규칙이 다를 수 있습니다."
                    ),
                )
            )
    for target, ids in sorted(withheld.items()):
        notes.append(
            ReviewNote(
                kind="NEEDS_INTENT",
                relation="overlap_or_limit",
                targets=[target, *sorted(ids)],
                text="기존 범위와의 중복·충돌 가능성, 경쟁하는 원본 또는 계약 수 한도로 제안을 보류했습니다.",
            )
        )
    report = ContractReview(
        model_hash=compiled.digest,
        contract_hash=contract_hash,
        suggestions=suggestions,
        notes=notes,
    )
    if check_risks and suggestions:
        inferred = [s.proposed for s in suggestions]
        combined = _extend(model, request, inferred)
        res = verify_semantic(compiled, combined)
        if "coverage" in channels and res.contract_coverage:
            for key, row in res.contract_coverage.dynamic.items():
                if row.status in {"vacuous", "not_reached_within_bounds", "incomplete"}:
                    notes_live = ReviewNote(
                        kind="NEEDS_INTENT",
                        relation=row.status,
                        targets=[key],
                        text=f"원래 계약의 검사 {row.checks}회, 적용 {row.applications}회입니다. 전건·면제와 탐색 범위를 검토하세요.",
                    )
                    report.notes.append(notes_live)
        ids_set = {p.id for p in inferred}
        report.risk_check = RiskCheck(
            request=combined,
            search_extent=res.search_extent,
            reason=res.reason,
            states=res.states,
            transitions=res.transitions,
            antecedent_hits={k: v for k, v in res.coverage.items() if k in ids_set},
            findings=[
                w
                for w in res.findings
                if w.property_id in ids_set and w.certainty == "POTENTIAL_RISK"
            ],
        )
    return report


def adopt_contract(
    compiled: Compiled, request: SemanticRequest, token: str, reason: str
) -> ContractAdoption:
    """Regenerate against current inputs; clients cannot submit an altered proposed contract."""
    if not reason.strip() or len(reason) > 500:
        raise ValueError("채택 이유를 1~500자로 입력하세요.")
    report = review_contracts(compiled, request)
    chosen = next((s for s in report.suggestions if s.token == token), None)
    if chosen is None:
        raise ValueError(
            "현재 규칙·계약에서 이 제안을 찾을 수 없습니다. 다시 검토하세요."
        )
    prop = chosen.proposed.model_copy(
        update={
            "basis": "intent",
            "source": f"Reviewed {token} ({chosen.original.id}): {reason.strip()}",
        }
    )
    adopted = _extend(compiled.model, request, [prop])
    return ContractAdoption(
        adopted_at=datetime.now(UTC).isoformat(),
        token=token,
        model_hash=compiled.digest,
        original_contract_hash=report.contract_hash,
        adopted_contract_hash=_digest(adopted.model_dump()),
        original_property=chosen.original.id,
        reason=reason.strip(),
        contract=adopted,
    )
