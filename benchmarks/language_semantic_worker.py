"""Draft a rule from one sentence on stdin with only the frozen product code available."""

import json
import runpy
import sys
from dataclasses import asdict
from pathlib import Path


def main():
    fence = runpy.run_path(str(Path(__file__).with_name("worker.py")))["restrict_reads"]
    backend = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(backend))
    fence(backend)
    from rulebreak.drafts.templates import draft_text

    text = json.load(sys.stdin)
    if not isinstance(text, str):
        raise TypeError("Worker input must be a single sentence")
    result = draft_text(text)
    print(json.dumps(asdict(result), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
