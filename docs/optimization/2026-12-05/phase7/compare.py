"""Pair frozen official and optional evidence by row against the audited integration report."""

import importlib.util
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
I = HERE.parent / "integration"
OLD = I / "phase4-6"


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        historic = Path(tmp)
        for name in ["compare_inference.py", "e0"]:
            arc = subprocess.check_output(
                ["git", "archive", "2b1a623", str((OLD / name).relative_to(ROOT))],
                cwd=ROOT,
            )
            subprocess.run(["tar", "xf", "-", "-C", historic], input=arc, check=True)
        m = module(I / "phase1-3/compare_captures.py")
        m.HERE = HERE
        m.SOURCES = {
            "audited": historic / OLD.relative_to(ROOT) / "e0",
            "baseline_rerun": HERE / "baseline-repeat",
            "candidate_repeat": HERE / "e0-repeat",
            "final": HERE / "e0",
        }
        m.main()
        counts = m.OUT["comparisons"]
        assert all(
            c["rows"] == 506
            and not c["hits_lost"]
            and not c["cause_lost"]
            and not c["grade_changed"]
            for c in counts.values()
        )
        f = module(historic / OLD.relative_to(ROOT) / "compare_inference.py")
        f.D = HERE
        f.ROOT = ROOT
        f.EXP = HERE.parent / "experiments"
        f.BASE = I / "phase1-3"
        f.main()


if __name__ == "__main__":
    main()
