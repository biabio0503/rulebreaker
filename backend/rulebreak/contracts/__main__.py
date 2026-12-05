"""Review, check, or explicitly adopt contract extensions for a local RuleBreak model."""

import argparse
import sys
from pathlib import Path

from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.source import CompileError, load_source
from rulebreak.verify.__main__ import _read
from rulebreak.verify.semantic_types import SemanticRequest

from .review import adopt_contract, review_contracts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--contract", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check-risks", action="store_true")
    action.add_argument("--adopt", metavar="TOKEN")
    parser.add_argument("--reason")
    args = parser.parse_args()
    if bool(args.reason) != bool(args.adopt):
        parser.error("--adopt requires --reason")
    try:
        compiled = compile_model(_read(args.model))
        raw: object = {"mode": "rules"}
        if args.contract:
            document, _ = load_source(_read(args.contract), contract=True)
            if not isinstance(document, dict):
                raise ValueError("계약 문서에는 properties 목록이 필요합니다.")
            raw = {"mode": "intent", **document}
        req = SemanticRequest.model_validate(raw)
        if args.adopt:
            result = adopt_contract(compiled, req, args.adopt, args.reason)
            print(result.model_dump_json(indent=2))
        else:
            report = review_contracts(compiled, req, check_risks=args.check_risks)
            print(report.model_dump_json(indent=2))
            if report.risk_check and report.risk_check.search_extent in {
                "invalid_input",
                "evaluation_error",
            }:
                return 2
    except (CompileError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
