"""Rerun all public inputs with counters in a temporary revision and the original read fence."""

import argparse
import gzip
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from measure import HERE, ROOT, digest, instrument, stats

sys.path.insert(0, str(ROOT / "benchmarks/v2"))
from inputs import payloads


def v1_probe(path):
    p = path / "backend/rulebreak/search/hunt.py"
    s = p.read_text()

    def replace(old, new):
        nonlocal s
        assert s.count(old) == 1, old
        s = s.replace(old, new)

    replace("import math", "import math\nimport probe")
    replace(
        "        self.deadline = time.monotonic() + bounds.timeout_s",
        """        self.deadline = time.monotonic() + bounds.timeout_s
        self.measured = dict(attempts=0, revisits=0, insertions=1, first_witness_ms=None)
        self.started_ns = time.perf_counter_ns()
        probe.searches.append(self.measured)""",
    )
    replace(
        "            step = self.engine.step(node.state, move)",
        "            self.measured['attempts'] += 1\n            step = self.engine.step(node.state, move)",
    )
    replace(
        "                self.queue.append(child)",
        "                self.measured['insertions'] += 1\n                self.queue.append(child)\n            else:\n                self.measured['revisits'] += 1",
    )
    for marker, kind, word, rule in (
        ("self.violations[rule] = node.moves", "invariant", "node.moves", "rule"),
        (
            'self.progress["deadlock"] = [witness]',
            "deadlock",
            "witness.moves",
            "witness.rule",
        ),
        (
            'self.progress["closed_cycle"] = [cycle]',
            "closed_cycle",
            "cycle.moves",
            "cycle.rule",
        ),
        ("pairs.append(", "reward_gap", "alt.moves", "'reward'"),
    ):
        match = next(line for line in s.splitlines() if line.strip() == marker)
        indent = match[: len(match) - len(marker)]
        note = (
            "self.measured['first'] = dict(kind="
            + repr(kind)
            + ",rule="
            + rule
            + ",moves=[dict(actor=m.actor,action=m.action,params=dict(m.params)) for m in "
            + word
            + "])"
        )
        if kind == "reward_gap":
            note += "; self.measured['first'].update(actor=key.actor,normal=[dict(actor=m.actor,action=m.action,params=dict(m.params)) for m in normal.moves],gap=alt.reward-normal.reward)"
        replace(
            match,
            indent
            + "if self.measured['first_witness_ms'] is None:\n"
            + indent
            + "    self.measured['first_witness_ms'] = (time.perf_counter_ns()-self.started_ns)/1e6\n"
            + indent
            + "    "
            + note
            + "\n"
            + match,
        )
    p.write_text(s)


def legacy_duties(root):
    """Time individual V1 predicates in the primary hunt, inside its original read fence."""
    path = root / "backend/rulebreak/search/hunt.py"
    source = path.read_text()
    for old, new in (
        (
            "probe.searches.append(self.measured)",
            "self.measured['duties'] = {}\n        self.measured['active'] = True\n        probe.searches.append(self.measured)",
        ),
        (
            "        return Hunt(",
            "        self.measured['active'] = False\n        return Hunt(",
        ),
        (
            "key = signature(self.engine, node.state, node.moves, actor)",
            "key = probe.legacy('reward/signature', signature, self.engine, node.state, node.moves, actor)",
        ),
        (
            "cycle = forced_cycle(self.forced, self.bounds.depth, self.interrupted)",
            "cycle = probe.legacy('cycle/forced', forced_cycle, self.forced, self.bounds.depth, self.interrupted)",
        ),
        (
            "and not all(self.engine.terminal(node.state, a) for a in self.engine.actors)",
            "and not probe.legacy('deadlock/terminal', all, (self.engine.terminal(node.state, a) for a in self.engine.actors))",
        ),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    path.write_text(source)
    path = root / "backend/rulebreak/engine/transitions.py"
    source = path.read_text()
    value = 'self.compiled.expressions[("invariants", i)].evaluate(env)'
    assert source.count(value) == 1
    source = source.replace(
        "from __future__ import annotations",
        "from __future__ import annotations\nimport probe",
    )
    path.write_text(
        source.replace(
            value,
            """probe.legacy(f'invariant/{actor}.{i}', self.compiled.expressions[("invariants", i)].evaluate, env)""",
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--v1-duties", action="store_true")
    args = parser.parse_args()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive = subprocess.check_output(
            ["git", "archive", args.revision, "backend"], cwd=ROOT
        )
        subprocess.run(["tar", "xf", "-", "-C", root], input=archive, check=True)
        instrument(root)
        v1_probe(root)
        if args.v1_duties:
            legacy_duties(root)
        hooks = (HERE / "probe.py").read_text()
        marker = '                row["first_witness"] = ['
        assert hooks.count(marker) == 1
        hooks = hooks.replace(
            marker,
            '                row["first_packet"] = witness.model_dump(mode="json")\n'
            + marker,
        )
        (root / "backend/probe.py").write_text(hooks)
        for rel, marker in (
            ("worker.py", "    peak = resource."),
            ("v2/worker.py", '    result["elapsed_ms"]'),
        ):
            worker = root / rel
            worker.parent.mkdir(exist_ok=True)
            s = (ROOT / "benchmarks" / rel).read_text()
            assert s.count(marker) == 1
            worker.write_text(
                s.replace(
                    marker,
                    "    import probe\n    result['telemetry'] = probe.searches\n"
                    + marker,
                )
            )
        empty = root / "empty"
        empty.mkdir()
        for panel in sorted(args.capture.iterdir()):
            if not panel.is_dir() or (
                args.v1_duties and not panel.name.startswith("v1-")
            ):
                continue
            cohort, split = panel.name.split("-", 1)
            v1 = cohort == "v1"
            raw = json.loads(
                gzip.decompress(
                    (panel / ("evidence.json.gz" if v1 else "raw.json.gz")).read_bytes()
                )
            )
            inputs = (
                {
                    k: (ROOT / "benchmarks/mutations" / (k + ".yaml")).read_text()
                    for k in raw
                }
                if v1
                else {
                    k: json.dumps(v)
                    for k, v in payloads(
                        "legacy" if cohort == "crosswalk" else "new", False, split
                    ).items()
                }
            )
            assert inputs.keys() == raw.keys()
            for k in sorted(raw):
                command = [
                    sys.executable,
                    "-I",
                    "-B",
                    root / ("worker.py" if v1 else "v2/worker.py"),
                    root / "backend",
                ]
                run = subprocess.run(
                    command,
                    cwd=empty,
                    input=inputs[k],
                    text=True,
                    capture_output=True,
                    env={"PATH": os.defpath, "LANG": "C"},
                    timeout=18,
                    check=True,
                )
                new = json.loads(run.stdout)
                searches = new.pop("telemetry")
                old = raw[k]
                residual = lambda r: {
                    k: v
                    for k, v in r.items()
                    if k not in {"elapsed_ms", "rss_bytes", "peak_rss_bytes"}
                }
                equal = digest(residual(old)) == digest(residual(new))
                # Historical V1 may also run preservation hunts after primary timing closes.
                primary = searches[0] if searches else {}
                if primary:
                    assert primary["insertions"] == new.get(
                        "visited", new.get("states")
                    )
                if primary.get("first_witness_ms") is not None:
                    if v1:
                        observation = primary["first"]
                        ok = any(
                            all(
                                w.get(field) == value
                                for field, value in observation.items()
                            )
                            for w in old["reports"]
                        )
                        if not ok and observation["kind"] == "invariant":
                            # A later propagated endpoint may have replaced the shorter prefix in V1.
                            import yaml

                            sys.path.insert(0, str(ROOT / "benchmarks"))
                            from oracle import Reference, expression

                            engine = Reference(yaml.safe_load(inputs[k]))
                            states, allowed = engine.replay(observation["moves"])
                            actor, _, idx = observation["rule"].rsplit(".", 2)
                            ok = all(allowed) and not expression(
                                engine.model["invariants"][int(idx)], states[-1][actor]
                            )
                    else:
                        packet = primary.pop("first_packet")
                        ok = any(digest(w) == digest(packet) for w in old["findings"])
                        primary["first_certainty"] = packet["certainty"]
                    assert ok, (panel.name, k)
                    primary["first_verified"] = True
                rows.append(
                    {
                        "panel": panel.name,
                        "id": digest(k)[:16],
                        "same": equal,
                        "search": primary,
                        "reason": new.get("reason", new.get("cutoff")),
                        "status": new["status"],
                        "plain_ms": old["elapsed_ms"],
                        "instrumented_ms": new["elapsed_ms"],
                        "plain_rss": old.get("rss_bytes", old.get("peak_rss_bytes")),
                        "instrumented_rss": new.get(
                            "rss_bytes", new.get("peak_rss_bytes")
                        ),
                    }
                )
    with gzip.open(args.output, "wt") as f:
        json.dump(rows, f, separators=(",", ":"))
    print(
        json.dumps(
            {
                "rows": len(rows),
                "equal": sum(r["same"] for r in rows),
                "plain": stats([r["plain_ms"] for r in rows]),
                "instrumented": stats([r["instrumented_ms"] for r in rows]),
            }
        )
    )
    assert len(rows) == (182 if args.v1_duties else 506) and all(
        r["same"] for r in rows
    )


if __name__ == "__main__":
    main()
