import type { RuleModel } from "../../api/client";
import {
  detailFor,
  findings,
  observation,
  rows,
  stepsFor,
  type Evidence,
} from "../../components/explanation/evidence";

export type SourcePath = (string | number)[];
export interface DebugRun {
  id: number;
  model: RuleModel;
  packet: Evidence;
}

export interface DebugSelection {
  run: DebugRun | null;
  linked: boolean;
  index: number;
  step: number;
  mode: "follow" | "free";
  manualPath: SourcePath | null;
}

export const initialDebugSelection: DebugSelection = {
  run: null,
  linked: false,
  index: 0,
  step: 0,
  mode: "free",
  manualPath: null,
};

export type DebugAction =
  | { type: "run"; run: DebugRun | null; linked: boolean }
  | { type: "finding"; runId: number; index: number }
  | { type: "step"; runId: number; index: number; step: number }
  | { type: "explore"; path: SourcePath | null };

function followFinding(state: DebugSelection, index: number): DebugSelection {
  const packet = state.run?.packet;
  const witness = packet && findings(packet)[index];
  if (!witness || !packet) return state;
  const marker = observation(witness, detailFor(packet, index)).firstStep;
  return {
    ...state,
    index,
    step: marker ?? 0,
    mode: "follow",
    manualPath: null,
  };
}

export function debugReducer(
  state: DebugSelection,
  action: DebugAction,
): DebugSelection {
  switch (action.type) {
    case "run": {
      if (state.run === action.run) {
        if (state.linked === action.linked) return state;
        // A source edit may invalidate every path in the previously linked model.
        return { ...state, linked: action.linked, manualPath: null };
      }
      const next = {
        ...initialDebugSelection,
        run: action.run,
        linked: action.linked,
      };
      const first = action.run
        ? findings(action.run.packet).findIndex(
            (w) => w.certainty === "CONFIRMED",
          )
        : -1;
      return followFinding(next, Math.max(0, first));
    }
    case "finding":
      return state.run?.id === action.runId
        ? followFinding(state, action.index)
        : state;
    case "step": {
      if (state.run?.id !== action.runId || action.index !== state.index)
        return state;
      const end = findings(state.run.packet)[state.index]?.moves?.length ?? 0;
      if (
        !Number.isInteger(action.step) ||
        action.step < 0 ||
        action.step > end
      )
        return state;
      return { ...state, step: action.step };
    }
    case "explore":
      return { ...state, mode: "free", manualPath: action.path };
  }
}

/** Resolve editor paths only against the input from which the witness was produced. */
export function debugView(state: DebugSelection) {
  const { run, index, step } = state;
  const witness = run && findings(run.packet)[index];
  const move = witness?.moves?.[step - 1];
  const actionIndex =
    move && run ? run.model.actions.findIndex((a) => a.id === move.action) : -1;
  const evidence = run ? stepsFor(run.packet, index)?.[step - 1] : undefined;
  const frame =
    witness?.trace?.length === witness?.moves?.length
      ? witness?.trace?.[step - 1]
      : undefined;
  const changed = frame
    ? rows(frame).filter((r) => r.changed && r.name.startsWith("state."))
    : [];
  const actionPath = actionIndex >= 0 ? ["actions", actionIndex, "id"] : null;
  const scope: SourcePath[] = state.linked
    ? [
        ...(actionPath ? [actionPath] : []),
        ...changed.map((r) => ["state", r.name.slice(6)]),
        ...(evidence?.locations ?? [])
          .filter((l) => l.side === "candidate" && l.path.includes("effects"))
          .map((l) => l.path),
      ]
    : [];
  return {
    witness,
    move,
    evidence,
    changed,
    scope,
    selectedPath:
      state.mode === "free"
        ? state.manualPath
        : state.linked
          ? actionPath
          : null,
  };
}
