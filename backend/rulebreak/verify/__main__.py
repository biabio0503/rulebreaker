"""Analyze a rule model with a user-authored design contract and print the JSON report."""

import argparse
import json
import sys
from pathlib import Path

from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.source import MAX_BYTES, CompileError, load_source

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
    parser.add_argument(
        "--contract", required=True, type=Path, help="Studio intent YAML or JSON"
    )
    args = parser.parse_args()
    try:
        model = compile_model(_read(args.model))
        document, _ = load_source(_read(args.contract))
        if isinstance(document, dict):
            document = {"mode": "intent", **document}
        request = SemanticRequest.model_validate(document)
        if request.mode != "intent":
            raise ValueError("Supply a design contract for intent mode.")
        result = verify_semantic(model, request)
    except CompileError as exc:
        print(json.dumps(exc.diagnostic(), ensure_ascii=False), file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(result.model_dump_json(indent=2))
    return 2 if result.search_extent in {"invalid_input", "evaluation_error"} else 0


if __name__ == "__main__":
    sys.exit(main())
