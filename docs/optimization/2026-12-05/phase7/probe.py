"""Experiment-only instrumentation injected into disposable copies of the product."""

from collections import defaultdict
from functools import wraps
from time import perf_counter_ns

searches = []
stack = []


def search(function):
    @wraps(function)
    def run(*args, **kwargs):
        record = {
            "insertions": 0,
            "revisits": 0,
            "duties": defaultdict(lambda: [0, 0]),
            "first_witness_ms": None,
        }
        searches.append(record)
        stack.append((perf_counter_ns(), record))
        try:
            result = function(*args, **kwargs)
            record.update(
                states=result.states,
                attempts=result.transitions,
                reason=result.reason,
                extent=result.search_extent,
                findings=len(result.findings),
            )
            assert result.states == record["insertions"]
            return result
        finally:
            stack.pop()
            record.pop("monitor", None)

    return run


def attached(function):
    @wraps(function)
    def run(machine, *args, **kwargs):
        witness = function(machine, *args, **kwargs)
        if stack:
            start, row = stack[-1]
            if row.get("monitor") is machine.checks and row["first_witness_ms"] is None:
                row["first_witness_ms"] = (perf_counter_ns() - start) / 1e6
                row["first_witness"] = [
                    witness.property_id,
                    witness.actor,
                    len(witness.moves),
                ]
        return witness

    return run


def duties(monitor, channel, bounds):
    if not stack or stack[-1][1].get("monitor") is not monitor:
        yield from bounds
        return
    rows = stack[-1][1]["duties"]
    for bound in bounds:
        row = rows[channel + "/" + bound.spec.id]
        row[0] += 1
        start = perf_counter_ns()
        try:
            yield bound
        finally:
            row[1] += perf_counter_ns() - start


def legacy(key, predicate, *args):
    """Profile the requested step of a V1 check while its hunt is active."""
    if not searches or not searches[-1].get("active"):
        return predicate(*args)
    count = searches[-1]["duties"].setdefault(key, [0, 0])
    count[0] += 1
    start = perf_counter_ns()
    try:
        return predicate(*args)
    finally:
        count[1] += perf_counter_ns() - start
