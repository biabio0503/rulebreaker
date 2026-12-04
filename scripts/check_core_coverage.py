"""Check decision coverage of RuleBreak's pure core from coverage.py JSON."""

import json
import sys
from pathlib import Path

CORE = {"dsl", "engine", "search", "blame", "patch", "verify", "graph", "report"}


def main(path: Path) -> int:
    """Print each measured module and gate on actual covered branches."""
    files = json.loads(path.read_text())["files"]
    covered, total = 0, 0
    for filename, data in sorted(files.items()):
        parts = Path(filename).parts
        if "rulebreak" not in parts:
            continue
        module = parts[parts.index("rulebreak") + 1 :]
        if not module or Path(module[0]).stem not in CORE:
            continue
        summary = data["summary"]
        hits, count = summary["covered_branches"], summary["num_branches"]
        print(f"{filename}: {hits}/{count} branches")
        covered += hits
        total += count
    if total == 0:
        print("No core branches measured")
        return 1
    print(f"Core branches: {covered}/{total} ({100 * covered / total:.2f}%)")
    return int(100 * covered < 85 * total)


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
