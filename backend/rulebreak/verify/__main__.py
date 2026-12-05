"""Analyze a rule model with a user-authored design contract and print the JSON report."""

import argparse
import json
import sys
from pathlib import Path

from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.source import MAX_BYTES, CompileError, load_source

from .cause_analysis import analyze_causes
from .semantic_types import SemanticRequest
from .semantic_v2 import verify_semantic


def _read(path: Path) -> str:
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise CompileError("SIZE_LIMIT", f"{path}: exceeds the 256 KiB document limit.")
    return data.decode("utf-8")


def main() -> int:
    """Run the same intent-mode verifier used by the Studio API."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="RuleBreak model YAML")
    parser.add_argument("--contract", type=Path, help="Studio intent YAML or JSON")
    parser.add_argument(
        "--symmetry", action="store_true", help="Check inferred sibling properties"
    )
    parser.add_argument(
        "--cause-index", type=int, help="Investigate this zero-based finding"
    )
    parser.add_argument(
        "--resources",
        action="store_true",
        help="Run the independent rules-only resource analysis",
    )
    args = parser.parse_args()
    if args.resources and (
        args.contract or args.symmetry or args.cause_index is not None
    ):
        parser.error("--resources takes a rule model and runs a separate analysis")
    try:
        model = compile_model(_read(args.model))
        if args.resources:
            from .resource_inference import analyze_resources
            from .semantic_types import SemanticBounds

            resources = analyze_resources(model, SemanticBounds())
            print(resources.model_dump_json(indent=2))
            return (
                2
                if resources.search_extent in {"invalid_input", "evaluation_error"}
                else 0
            )
        document: object = {"mode": "rules"}
        if args.contract:
            document, _ = load_source(_read(args.contract), contract=True)
        if isinstance(document, dict):
            document = {"mode": "intent", **document}
            if args.symmetry:
                document["symmetry_inference"] = True
        request = SemanticRequest.model_validate(document)
        if args.contract and request.mode != "intent":
            raise ValueError("Supply a design contract for intent mode.")
        result = verify_semantic(model, request)
        report = result.model_dump(mode="json")
        if args.cause_index is not None:
            if not 0 <= args.cause_index < len(result.findings):
                raise ValueError("Select an existing zero-based finding index.")
            witness = result.findings[args.cause_index]
            report["cause_analysis"] = analyze_causes(
                model, request, witness
            ).model_dump(mode="json")
            report["cause_index"] = args.cause_index
    except CompileError as exc:
        print(json.dumps(exc.diagnostic(), ensure_ascii=False), file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if result.search_extent in {"invalid_input", "evaluation_error"} else 0


if __name__ == "__main__":
    sys.exit(main())
