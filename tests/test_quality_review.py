"""Independent finite-model checks discovered during the T-14 review."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

from rulebreak.blame import replay_pair
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch import GoldenCase, synthesize
from rulebreak.search import Bounds, run_hunt
from rulebreak.verify import verify


def case(ledger: str = "work") -> tuple[GoldenCase, ...]:
    return (GoldenCase("initial", "member", (), (), 0, ((ledger, 0),), ()),)


def test_incomparable_old_pair_does_not_count_as_blocked() -> None:
    # Original benchmark: 1 contribution from either action; one pays 5, the other 10.
    # Guarding the alternative's contribution changes its class but does not reject its path.
    contents = """
schema_version: 1
id: changed-class
actors: [member]
state: {}
reward: {min: 0, max: 100, initial: 0}
contribution: {work: {min: 0, max: 10, initial: 0}}
actions:
  - id: basic
    effects: [{add_reward: 5}, {add_contribution: work, value: 1}]
  - id: bonus
    effects: [{add_reward: 10}, {add_contribution: work, value: 1}]
normal_actions: [basic]
patch_allowlist: [{action: bonus, effect: 1, guards: [false]}]
"""
    base = compile_model(contents)
    old = run_hunt(Engine(base), Bounds(depth=1))
    assert len(old.pairs) == 1 and old.pairs[0].gap == 5
    (row,) = synthesize(base, old, case()).candidates
    fixed = compile_model(row.source)
    alt = Engine(fixed).replay(old.pairs[0].alternative)
    assert all(s.allowed for s in alt.steps)
    proof = verify(base, fixed, old, case())
    assert proof.old_pairs[0].reason == "NO_LONGER_COMPARABLE"
    assert row.old_witnesses_blocked == 0


def test_additional_violation_of_an_existing_invariant_cannot_enter_frontier() -> None:
    # The existing short "award" trace is enumerated first in both policies.
    # The candidate independently creates a second violation on "bonus".
    contents = """
schema_version: 1
id: protected-limit
actors: [member]
state: {}
reward: {min: 0, max: 100, initial: 0}
contribution: {work: {min: 0, max: 10, initial: 0}}
actions:
  - {id: award, effects: [{add_reward: 20}]}
  - {id: bonus, effects: [{add_reward: 5}]}
  - {id: receipt, effects: []}
normal_actions: [award, bonus]
invariants: ["reward <= 10"]
patch_allowlist: [{action: bonus, effect: 0, rewards: [30]}]
"""
    base = compile_model(contents)
    engine = Engine(base)
    bounds = Bounds(depth=1)
    old = run_hunt(engine, bounds)
    patch = synthesize(base, old, case())
    (row,) = patch.candidates
    new = Engine(compile_model(row.source))
    moves = (Move("member", "bonus"),)
    assert not engine.invariants(engine.replay(moves).final)
    assert new.invariants(new.replay(moves).final)
    assert not row.eligible and row.sha256 not in patch.frontier
    # The old award is still invalid in both models. Changing 5 -> 8 leaves
    # exactly that old violation in scope and must not be reported as additional.
    retained = compile_model(contents.replace("rewards: [30]", "rewards: [8]"))
    prior = run_hunt(Engine(retained), bounds)
    patch = synthesize(retained, prior, case())
    (row,) = patch.candidates
    assert row.violations and not row.new_violations and row.eligible
    assert row.sha256 in patch.frontier
    proof = verify(retained, compile_model(row.source), prior, case())
    assert proof.verdict == "FAIL" and "INVARIANT_VIOLATION" in proof.reasons


def test_comparison_tracks_beneficiary_when_another_actor_closes_the_period() -> None:
    # A clerk closes the period but receives no points. The member is the measured
    # beneficiary at this endpoint under both identical actor schedules.
    source = """
schema_version: 1
id: closed-period
actors: [member, clerk]
state: {phase: {type: int, min: 0, max: 2, initial: 0, scope: shared}}
reward: {min: 0, max: 100, initial: 0}
contribution: {work: {min: 0, max: 2, initial: 0}}
actions:
  - id: record
    actors: [member]
    guard: "phase == 0"
    effects: [{set: phase, value: 1}, {add_reward: 5}, {add_contribution: work, value: 1}]
  - id: premium
    actors: [member]
    guard: "phase == 0"
    effects: [{set: phase, value: 1}, {add_reward: 10}, {add_contribution: work, value: 1}]
  - id: close
    actors: [clerk]
    guard: "phase == 1"
    effects: [{set: phase, value: 2}]
normal_actions: [record, close]
context: [phase]
endpoint: "phase == 2"
"""
    base = compile_model(source)
    engine = Engine(base)
    close = Move("clerk", "close")
    normal = (Move("member", "record"), close)
    alt = (Move("member", "premium"), close)
    for word, payout in ((normal, 5), (alt, 10)):
        final = engine.replay(word).final
        assert engine.endpoint(final, "member")
        assert engine.snapshot(final, "member") == {
            "reward": payout,
            "state": {"phase": 2},
            "contribution": {"work": 1},
        }
        assert engine.snapshot(final, "clerk")["reward"] == 0
    baseline = run_hunt(engine, Bounds(depth=2))
    golden = GoldenCase(
        "regular", "member", normal, (True, True), 5, (("work", 1),), (("phase", 2),)
    )
    decision = verify(base, base, baseline, (golden,))
    assert decision.verdict == "FAIL", (decision.verdict, decision.reasons)
    assert [(p.actor, p.gap) for p in baseline.pairs] == [("member", 5)]
    (pair,) = baseline.pairs
    assert pair.normal == normal and pair.alternative == alt
    assert pair.signature.schedule == ("member", "clerk")
    proof = replay_pair(engine, pair, Bounds(depth=2), baseline)
    assert proof.status == "COMPLETE" and proof.one_minimal
    assert sum(r.delta for r in proof.minimal_blame) == 5
    assert len(proof.minimal_normal.steps) == len(proof.minimal_alternative.steps) == 2
    assert decision.fresh is not None and decision.fresh.pairs == baseline.pairs


def test_submission_scan_redacts_credentials_and_rejects_different_zip(
    tmp_path: Path,
) -> None:
    """Exercise the public CLI against a disposable history and source-only archive."""
    tree = tmp_path / "source"
    tool = tree / "scripts" / "audit_tree.py"
    tool.parent.mkdir(parents=True)
    tool.write_bytes(
        (Path(__file__).parents[1] / "scripts" / "audit_tree.py").read_bytes()
    )

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tree, check=True, capture_output=True)

    git("init", "--quiet")
    (tree / "README.md").write_text("Synthetic archive scanner fixture.\n")
    git("add", "README.md", "scripts/audit_tree.py")
    git(
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "fixture",
    )
    archive = tmp_path / "source.zip"
    git("archive", "--format=zip", "--output", str(archive), "HEAD")

    def inspect(*args: str):
        output = subprocess.run(
            [sys.executable, str(tool), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        return output.returncode, json.loads(output.stdout)

    code, report = inspect("--zip", str(archive))
    assert code == 0 and report["tracked_entries"] == 2 and report["archive_sha256"]
    with zipfile.ZipFile(archive, "a") as extra:
        extra.writestr("local-notes.txt", b"Additional content")
    code, report = inspect("--zip", str(archive))
    assert code == 1 and [f["rule"] for f in report["findings"]] == ["extra_zip_file"]
    marker = "gh" + "p_" + "a" * 36
    (tree / "test-note.txt").write_text(marker)
    git("add", "test-note.txt")
    git(
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "test marker",
    )
    code, report = inspect()
    assert code == 1 and report["findings"] == [
        {"path": "test-note.txt", "rule": "github_token", "line": 1}
    ]
    assert marker not in json.dumps(report)
