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
