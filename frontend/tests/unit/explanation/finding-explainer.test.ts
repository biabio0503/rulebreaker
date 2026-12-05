import { expect, test } from "vitest";
import { parse } from "yaml";
import { explainFinding } from "../../../src/components/explanation/findingExplainer";
import {
  findings,
  type Evidence,
} from "../../../src/components/explanation/evidence";
import defect from "../../../../docs/parallel/fixtures/defect.json";
import unreachable from "../../../../docs/parallel/fixtures/unreachable.json";
import cycle from "../../../../docs/parallel/fixtures/cycle.json";

const fixture = (raw: unknown) => structuredClone(raw) as Evidence;

test("preserves recorded sequence, result, first violation and linked changes deterministically", () => {
  const e = fixture(defect);
  const model = parse(e.input.source);
  const before = structuredClone(e);
  const explanation = explainFinding(e, model, 0)!;
  const witness = findings(e)[0]!;
  expect(explanation.steps.map((s) => s.move)).toEqual(witness.moves);
  expect(explanation.firstViolation).toBe(
    witness.first_violation_step ?? e.finding_details![0]!.violation_step,
  );
  expect(explanation.expected).toBe(witness.expected);
  expect(explanation.actual).toBe(witness.actual);
  expect(explanation.locations).toEqual(witness.locations);
  expect(explanation.causeCandidates).toEqual(witness.causes ?? []);
  expect(explanation.changes.some((c) => c.related)).toBe(true);
  expect(explainFinding(e, model, 0)).toEqual(explanation);
  expect(e).toEqual(before);
});

test("does not invent witnesses, positions or confirmed causes for missing and unknown evidence", () => {
  const e = fixture(unreachable);
  const model = parse(e.input.source);
  const witness = findings(e)[0]!;
  witness.kind = "future_unknown_kind";
  witness.condition = null;
  witness.certainty = "POTENTIAL_RISK";
  delete witness.first_violation_step;
  e.finding_details = [];
  e.analysis.search_extent = "partial";
  const x = explainFinding(e, model, 0)!;
  expect(x.classification).toBe("POTENTIAL_RISK");
  expect(x.steps).toEqual([]);
  expect(x.firstViolation).toBeNull();
  expect(x.title).toContain("확인 필요");
  expect(x.limitations.join(" ")).toContain("탐색이 완료되지");
  expect(explainFinding(e, model, 99)).toBeUndefined();
});

test("graph-only evidence never gains a fabricated first violation", () => {
  for (const raw of [unreachable, cycle]) {
    const e = fixture(raw);
    expect(
      explainFinding(e, parse(e.input.source), 0)!.firstViolation,
    ).toBeNull();
  }
});

test("missing graph certificates and frames are reported as unknown", () => {
  for (const raw of [unreachable, cycle]) {
    const e = fixture(raw);
    const w = findings(e)[0]!;
    delete w.certificate;
    delete w.trace;
    const x = explainFinding(e, parse(e.input.source), 0)!;
    expect(x.title).toContain("근거 확인 불가");
    expect(x.hasEndpoint).toBe(false);
    expect(x.changes).toEqual([]);
  }
});

test("uses authored names only for display and drops unbound explanation details", () => {
  const e = fixture(defect);
  const m = parse(e.input.source);
  const w = findings(e)[0]!;
  const d = e.finding_details![0]!;
  d.expectation = {
    kind: "exact",
    field: "n",
    before: 0,
    expected: 1,
    actual: 2,
    expected_delta: 1,
    actual_delta: 2,
    difference: 1,
  };
  const raw = explainFinding(e, m, 0)!;
  expect(raw.title).toBe("give 후 n 값이 기대보다 1 높음");
  m.game = {
    action_names: { give: "토큰 지급" },
    state_names: { n: "토큰 수" },
    roles: { [w.moves![0]!.actor]: "진행자" },
  };
  const named = explainFinding(e, m, 0)!;
  expect(named.title).toBe("토큰 지급 후 토큰 수 값이 기대보다 1 높음");
  expect(named.steps[0]).toMatchObject({
    actionLabel: "토큰 지급",
    actorLabel: "진행자",
    move: { action: "give" },
  });
  expect(named.instruction).toContain("기대 변화량은 +1, 실제 변화량은 +2");
  expect(w.source).toBe("The first gift sets the shared token count to one.");
  d.evidence_sha256 = "mismatch";
  expect(explainFinding(e, m, 0)!.outcome).toBeUndefined();
});

test("keeps strict bounds and model-provided enum labels in the displayed result", () => {
  const e = fixture(defect),
    m = parse(e.input.source),
    d = e.finding_details![0]!;
  d.expectation = {
    kind: "range",
    field: "n",
    actual: 2,
    children: [
      { kind: "lower", expected: -1, inclusive: false },
      { kind: "upper", expected: 1, inclusive: true },
    ],
  };
  expect(explainFinding(e, m, 0)!.title).toContain(
    "기대 -1 초과 · 1 이하, 실제 2",
  );
  m.state.stage = {
    type: "enum",
    values: ["a", "b"],
    initial: "a",
    labels: { a: "신청", b: "종료" },
  };
  d.expectation = { kind: "exact", field: "stage", expected: "a", actual: "b" };
  expect(explainFinding(e, m, 0)!.title).toContain("기대 신청, 실제 종료");
});
