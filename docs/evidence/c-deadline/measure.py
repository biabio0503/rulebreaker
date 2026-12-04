"""Crossed off/focused searches using the original compiled timing fixture.

Run one isolated Python process per series. Native runs use unmodified code.
Events are inserted only at the original deadline start and the rare matching
edge and found-dictionary write. The no-buffer ablation disables only the
baseline's step capture, leaving the focused request and finish path intact.
"""

import argparse
import gzip
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "c-observations"))
from experiment import snapshot

spec = spec_from_file_location(
    "fixture", HERE.parent / "c-observations/timing/measure.py"
)
fixture = module_from_spec(spec)
spec.loader.exec_module(fixture)
MODES = ("off", "focused")
BUDGETS = (7.5, 8, 8.5, 9, 10, 12, 13)
CAPS = (369, 370, 371, 384)


def replace_once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def instruments(backend, kind):
    path = backend / "rulebreak/verify/semantic_v2.py"
    source = path.read_text()
    if kind == "no-buffer":
        source = replace_once(
            source,
            'self.keep_steps = request.state_observation_mode != "off"',
            "self.keep_steps = False",
        )
    if kind != "native":
        source = replace_once(
            source,
            "deadline = monotonic() + bounds.seconds",
            "global event_start, events\n    event_start = monotonic()\n    events = {}\n    deadline = event_start + bounds.seconds",
        )
        for line, name in [
            ("return None, [diff] if diff else []", "discovered"),
            ("found[key] = machine.attach(w, steps, context)", "stored"),
        ]:
            pad = " " * 16
            before = pad + line
            record = pad + f'events["{name}"] = (monotonic() - event_start) * 1000'
            source = replace_once(
                source,
                before,
                (record + "\n" + before)
                if name == "discovered"
                else (before + "\n" + record),
            )
    path.write_text(source)


def run_worker(backend, args):
    sys.path.insert(0, str(backend))
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2 as api

    candidate, reference = map(compile_model, fixture.documents())
    assert api._Machine.__module__ == "rulebreak.verify.semantic_v2"
    assert Path(api.__file__).resolve().is_relative_to(backend.resolve())
    settings = [(b, 100000) for b in BUDGETS] + [(1000, c) for c in CAPS]

    def sample(budget, cap, mode):
        request = api.SemanticRequest.model_validate(
            {
                "mode": "reference",
                "state_observation_mode": mode,
                "reference_policy": {"required": ["permission"]},
                "bounds": {"depth": 24, "seconds": budget / 1000, "transitions": cap},
            }
        )
        begin = time.perf_counter_ns()
        result = api.verify_semantic(candidate, request, reference=reference)
        elapsed = (time.perf_counter_ns() - begin) / 1e6
        witness = result.witness
        hit = witness is not None
        if hit:
            assert len(result.findings) == 1 and witness.property_id == "permission"
            assert (
                witness.certainty == "CONFIRMED" and witness.first_violation_step == 24
            )
            assert [m.action for m in witness.moves] == ["advance"] * 23 + ["claim"]
            assert witness.reference_moves == witness.moves
        events = getattr(api, "events", {})
        if args.kind != "native":
            assert ("stored" in events) == hit
            assert ("discovered" in events) == (result.transitions >= 370)
        row = {
            "hit": hit,
            "reason": result.reason,
            "attempts": result.transitions,
            "status": result.status,
            "optional_limits": result.state_observation_limits,
            "wall_ms": round(elapsed, 5),
        }
        if args.kind != "native":
            row.update(
                {
                    f"{key}_ms": round(events[key], 5) if key in events else None
                    for key in ("discovered", "stored")
                }
            )
        if budget == 1000:
            payload = result.model_dump(
                exclude={"state_observations", "state_observation_limits"}
            )
            row["primary_sha256"] = hashlib.sha256(
                json.dumps(payload, sort_keys=True).encode()
            ).hexdigest()
            assert hit == (cap >= 370) and result.transitions == cap
        return row

    for mode in (*MODES, *reversed(MODES)):
        sample(50, 100000, mode)
    rows = []
    for i in range(args.pairs):
        offset = i % len(settings)
        for budget, cap in settings[offset:] + settings[:offset]:
            if budget == 1000 and i >= 12:
                continue
            order = MODES[::-1] if (i + args.reverse) % 2 else MODES
            pair = {m: sample(budget, cap, m) for m in order}
            if budget == 1000:
                assert (
                    pair["off"]["primary_sha256"] == pair["focused"]["primary_sha256"]
                )
            rows.append(dict(pair=i, budget_ms=budget, cap=cap, first=order[0], **pair))
    return {"models": [candidate.digest, reference.digest], "rows": rows}


def summary(rows):
    out = {}
    for budget, cap in dict.fromkeys((r["budget_ms"], r["cap"]) for r in rows):
        group = [r for r in rows if (r["budget_ms"], r["cap"]) == (budget, cap)]
        distributions = {}
        for mode in MODES:
            values = [r[mode] for r in group]

            def dist(key, values=values):
                seq = sorted(v[key] for v in values if v.get(key) is not None)
                return [min(seq), statistics.median(seq), max(seq)] if seq else None

            distributions[mode] = {
                "hits": sum(v["hit"] for v in values),
                "stops": Counter(v["reason"] for v in values),
                "attempts": dist("attempts"),
                "wall_ms": dist("wall_ms"),
                "discovered_ms": dist("discovered_ms"),
                "stored_ms": dist("stored_ms"),
                "reached_unstored": sum(
                    v["attempts"] >= 370 and not v["hit"] for v in values
                ),
            }
        by_order = {
            first: Counter(
                "".join("+" if r[m]["hit"] else "-" for m in MODES)
                for r in group
                if r["first"] == first
            )
            for first in MODES
        }
        out[f"{budget}ms/{cap}"] = {
            "n": len(group),
            "modes": distributions,
            "by_order": by_order,
        }
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--revision", help="Git revision; defaults to working tree")
    p.add_argument(
        "--kind", choices=("native", "events", "no-buffer"), default="native"
    )
    p.add_argument("--pairs", type=int, default=64)
    p.add_argument("--reverse", action="store_true")
    p.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.worker:
        print(json.dumps(run_worker(args.worker, args), separators=(",", ":")))
        return
    with TemporaryDirectory() as tmp:
        backend, rev, digest = snapshot(Path(tmp), args.revision)
        instruments(backend, args.kind)
        data = json.loads(
            subprocess.check_output(
                [sys.executable, __file__, *sys.argv[1:], "--worker", str(backend)],
                env=os.environ | {"PYTHONHASHSEED": "0"},
            )
        )
    data.update(
        revision=rev,
        backend_sha256=digest,
        kind=args.kind,
        reverse=args.reverse,
        pairs=args.pairs,
        python=sys.version,
        platform=platform.platform(),
        hashseed=0,
    )
    args.out.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )
    args.out.with_suffix("").with_suffix(".summary.json").write_text(
        json.dumps(summary(data["rows"]), indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
