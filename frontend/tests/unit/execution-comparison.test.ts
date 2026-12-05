import { findings } from "../../src/components/explanation/evidence";
import { expect, test } from "vitest";
import { decode } from "../../src/api/client";
import {
  changedLines,
  compareExecutions,
  stableKey,
} from "../../src/workbench/analysis/compare";
import defect from "../../../docs/parallel/fixtures/defect.json";

const captured = () => decode("AnalysisPacket", structuredClone(defect));
test("matches an explicit obligation across executions without treating a witness hash as its identity", () => {
  const first = captured(),
    second = captured();
  second.analysis.evidence_hashes = ["different"];
  expect(compareExecutions(first, second).rows[0]).toMatchObject({
    id: "give_once",
    samePath: true,
    before: 1,
    after: 1,
  });
  const other = findings(second)[0]!;
  other.moves = other.moves?.map((m) => ({ ...m, params: { alternate: 1 } }));
  expect(compareExecutions(first, second).rows[0]).toMatchObject({
    samePath: false,
  });
  delete other.moves;
  expect(compareExecutions(first, second).rows[0]?.pathsRecorded).toBe(false);
  second.analysis.findings = [];
  second.analysis.witness = null;
  second.analysis.search_extent = "partial";
  expect(compareExecutions(first, second).rows[0]).toMatchObject({
    before: 1,
    after: 0,
  });
});
test("keeps changes of bound, conjectures, and changed duty formulas out of matched observations", () => {
  const first = captured(),
    second = captured();
  second.input.contract.bounds = { ...second.analysis.bounds, depth: 1 };
  expect(compareExecutions(first, second)).toMatchObject({
    comparable: false,
    rows: [],
  });
  const different = captured();
  const finding =
    different.analysis.findings?.[0] ?? different.analysis.witness!;
  finding.condition!.expect = "post_n == 2";
  expect(
    compareExecutions(first, different).rows.map((r) => [r.before, r.after]),
  ).toEqual([
    [1, 0],
    [0, 1],
  ]);
  finding.basis = "inferred";
  expect(compareExecutions(first, different).ungrouped.after).toBe(1);
});
test("locates a continuous changed range while preserving text and comparison options", () => {
  expect(changedLines("a\nb\nc", "a\nB\nc")).toEqual({
    line: 2,
    removed: ["b"],
    added: ["B"],
  });
  expect(changedLines("a", "a")).toMatchObject({ removed: [], added: [] });
  expect(stableKey({ p: { to: 2, from: 3 }, r: true })).toBe(
    stableKey({ r: true, p: { from: 3, to: 2 } }),
  );
});
