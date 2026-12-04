"""Translate one complete finite position, or an explicitly scoped event observation."""

from .board_conditions import conditional_contract, parse_conditional
from .board_counter import counter_position
from .board_fragments import local_contract
from .board_grounding import ground_document
from .board_language import read_clauses
from .board_model import Board, build_position


def from_prose(text: str) -> Board:
    clauses = read_clauses(text, parse_conditional)
    if counter := counter_position(clauses):
        return counter
    clauses = ground_document(clauses)
    fragments = {"conditional", "quota", "stock_gate", "ascending"}
    if any(c.kind in fragments for c in clauses):
        if len(clauses) != 1:
            raise ValueError(
                "단일 조건 검증과 다른 규칙의 조합은 지원하지 않습니다. 원문을 검토하세요."
            )
        return (
            conditional_contract(clauses[0])
            if clauses[0].kind == "conditional"
            else local_contract(clauses[0])
        )
    return build_position(clauses)
