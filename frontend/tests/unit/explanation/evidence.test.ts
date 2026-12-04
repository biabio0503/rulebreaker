import { expect, test } from "vitest";
import { parse } from "yaml";
import type { RuleModel } from "../../../src/api/client";
import {
  findings,
  type Evidence,
  observation,
  referenceContext,
  rows,
  stepsFor,
} from "../../../src/components/explanation/evidence";
import {
  buildRules,
  traceDependencies,
} from "../../../src/components/explanation/dependencies";
import { markdown } from "../../../src/components/explanation/report";
import defect from "../../../../docs/parallel/fixtures/defect.json";
import cycle from "../../../../docs/parallel/fixtures/cycle.json";
import unreachable from "../../../../docs/parallel/fixtures/unreachable.json";
import deadlock from "../../../../docs/parallel/fixtures/deadlock.json";
import normal from "../../../../docs/parallel/fixtures/normal.json";

const packet = (raw: unknown) => raw as Evidence;
test("exports joint edition substitutions only for the corresponding finding", () => {
  const e = structuredClone(packet(defect));
  expect(referenceContext(e, 0)).toBeUndefined();
  e.analysis.reference_context = [{ "state.x": 0, "reward[south]": 1 }];
  expect(referenceContext(e, 1)).toBeUndefined();
  expect(markdown(e)).toContain("state.x (초기 상태), reward[south] (1수 후)");
});
test("binds optional evidence on both editions to the corresponding witness hash", () => {
  const e = packet(defect),
    w = findings(e)[0]!;
  expect(stepsFor(e, 0, "candidate")?.[0]?.targets?.[0]?.value).toBe("south");
  expect(
    stepsFor(e, 0, "reference")?.[0]?.execution?.effects[0]?.assignment,
  ).toEqual(["n", 1]);
  expect(
    stepsFor(
      {
        ...e,
        finding_details: [
          { ...e.finding_details![0]!, evidence_sha256: "other" },
        ],
      },
      0,
      "candidate",
    ),
  ).toBeUndefined();
  expect(
    rows(w.trace![0]!)
      .filter((r) => r.changed)
      .map((r) => [r.actor, r.name, r.before, r.after]),
  ).toEqual([
    ["north", "state.n", 0, 2],
    ["south", "state.n", 0, 2],
  ]);
  expect(observation(w).step).toBe(1);
  expect(markdown(e)).toContain("recipient");
  expect(markdown(e)).toContain("give.effects.0");
});
test("preserves graph evidence, zero moves and incomplete exploration", () => {
  const proof = (raw: unknown) => observation(findings(packet(raw))[0]!);
  expect(proof(cycle).step).toBeNull();
  expect(proof(cycle).text).toContain("진입 1수");
  expect(proof(unreachable).step).toBeNull();
  expect(proof(unreachable).text).toContain("도달 상태 2개");
  expect(proof(deadlock).text).toContain("선택 2개");
  expect(findings(packet(normal))).toEqual([]);
  const partial = structuredClone(packet(normal));
  partial.analysis.status = "BOUNDED_NO_FINDING";
  partial.analysis.search_extent = "partial";
  partial.analysis.reason = "depth_limit";
  expect(markdown(partial)).toContain("depth_limit");
  expect(markdown(partial)).not.toContain("PROVEN");
});
test("slices latest observed changes through guard and effect reads, across shared state", () => {
  const model: RuleModel = parse(defect.input.source);
  model.actions.unshift({
    id: "open",
    guard: true,
    effects: [{ set: "n", value: 1, if: true }],
  });
  model.actions[1]!.guard = 'n == 1 and to != "n"';
  const g = buildRules(model);
  expect(
    g.edges
      .filter((e) => e.target === "action:give" && e.kind === "read")
      .map((e) => e.source)
      .sort(),
  ).toEqual(["param:give:to", "state:n"]);
  const w = structuredClone(findings(packet(defect))[0]!);
  const first = structuredClone(w.trace![0]!);
  Object.values(first.after).forEach((v) => (v.state.n = 1));
  w.trace![0]!.before = structuredClone(first.after);
  w.trace!.unshift(first);
  w.moves!.unshift({ actor: "south", action: "open" });
  const slice = traceDependencies(g, w);
  expect(slice.links).toContainEqual({
    from: 1,
    to: 2,
    variable: "state:n",
    actor: "north",
  });
  expect(slice.rules.has("open.effects.0")).toBe(true);
});

test("export retains original witnesses, producer, both editions and optional step evidence", async () => {
  const { packet: exportPacket } =
    await import("../../../src/components/explanation/packet");
  const e = packet(defect),
    copy = await exportPacket(e);
  expect(copy.producer_commit).toBe(defect.producer_commit);
  expect(copy.analysis).toEqual(defect.analysis);
  expect(copy.candidate.source_sha256).toBe(defect.candidate.source_sha256);
  expect(copy.reference?.source_sha256).toBe(defect.reference.source_sha256);
  expect(copy.finding_details).toEqual(defect.finding_details);
  expect(await exportPacket(packet(normal))).toMatchObject({
    reference: null,
    finding_details: [],
  });
});

test("links the selected action parameter to a filtered duty", () => {
  const model: RuleModel = parse(defect.input.source);
  const graph = buildRules(model, [
    {
      id: "only_recipient",
      source: "Check this recipient only.",
      basis: "intent",
      when: true,
      exempt_when: false,
      balance: 0,
      kind: "permission",
      action: "give",
      params: { to: "south" },
      expect: false,
    },
  ]);
  expect(graph.edges).toContainEqual({
    source: "param:give:to",
    target: "properties.0",
    kind: "read",
  });
});
