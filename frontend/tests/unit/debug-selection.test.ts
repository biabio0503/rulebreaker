import { expect, test } from "vitest";
import { parse } from "yaml";
import { decode } from "../../src/api/client";
import { findings } from "../../src/components/explanation/evidence";
import {
  debugReducer,
  debugView,
  initialDebugSelection,
} from "../../src/workbench/debugger/selection";
import fixture from "../../../docs/parallel/fixtures/defect.json";

function run(id: number) {
  const packet = decode("AnalysisPacket", structuredClone(fixture));
  return { id, packet, model: parse(packet.input.source) };
}

test("one cursor tracks the witness, step and actor while preserving a freely selected source", () => {
  const record = run(1);
  let state = debugReducer(initialDebugSelection, {
    type: "run",
    run: record,
    linked: true,
  });
  expect(state.step).toBe(1);
  expect(debugView(state).witness?.property_id).toBe("give_once");
  expect(debugView(state).selectedPath?.[0]).toBe("actions");
  expect(debugView(state).changed.some((r) => r.name === "state.n")).toBe(true);
  state = debugReducer(state, { type: "explore", path: ["terminal"] });
  state = debugReducer(state, { type: "step", runId: 1, index: 0, step: 0 });
  expect(debugView(state).selectedPath).toEqual(["terminal"]);
  expect(debugView(state).move).toBeUndefined();
  state = debugReducer(state, { type: "finding", runId: 1, index: 0 });
  expect(state.mode).toBe("follow");
  expect(debugView(state).move?.action).toBe("give");
});

test("a source edit detaches live paths, stale timers and invalid steps cannot navigate other runs or findings", () => {
  const record = run(1);
  let state = debugReducer(initialDebugSelection, {
    type: "run",
    run: record,
    linked: true,
  });
  state = debugReducer(state, { type: "run", run: record, linked: false });
  expect(debugView(state).scope).toEqual([]);
  expect(debugView(state).selectedPath).toBeNull();
  expect(debugView(state).witness).toBe(findings(record.packet)[0]);
  state = debugReducer(state, { type: "run", run: run(2), linked: true });
  for (const event of [
    { runId: 1, index: 0, step: 0 },
    { runId: 2, index: 1, step: 0 },
    { runId: 2, index: 0, step: 2 },
  ]) {
    expect(debugReducer(state, { type: "step", ...event })).toBe(state);
  }
  expect(debugReducer(state, { type: "finding", runId: 1, index: 0 })).toBe(
    state,
  );
});
