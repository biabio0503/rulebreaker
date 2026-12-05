import { findings } from "../../components/explanation/evidence";
import type { Schemas } from "../../api/client";

// Both packets have passed the generated response validator. JSON object order
// is immaterial to the contract, including its parameter and weight mappings.
export function stableKey(value: unknown): string {
  return JSON.stringify(value, (_key, child: unknown) =>
    child && typeof child === "object" && !Array.isArray(child)
      ? Object.fromEntries(
          Object.entries(child).sort(([a], [b]) => a.localeCompare(b)),
        )
      : child,
  );
}

type Packet = Schemas["AnalysisPacket"];
export function compareExecutions(previous: Packet, current: Packet) {
  const comparable =
    stableKey(previous.input.contract) === stableKey(current.input.contract);
  const rows = new Map<
    string,
    {
      id: string;
      actor: string;
      kind: string;
      before: number;
      after: number;
      samePath: boolean;
      pathsRecorded: boolean;
      previousPaths: Set<string>;
    }
  >();
  const ungrouped = { before: 0, after: 0 };
  for (const [side, packet] of [
    ["before", previous],
    ["after", current],
  ] as const) {
    for (const w of findings(packet)) {
      // Only the same explicit duty, including its formula, is a comparable target.
      // An inferred observation or a graph witness need not persist across edits.
      if (!w.condition || w.basis === "inferred" || !comparable) {
        ungrouped[side]++;
        continue;
      }
      const key = stableKey([
        w.property_id,
        w.kind,
        w.actor,
        w.basis,
        w.certainty,
        w.condition,
      ]);
      const row = rows.get(key) ?? {
        id: w.property_id,
        actor: w.actor,
        kind: w.kind,
        before: 0,
        after: 0,
        samePath: false,
        pathsRecorded: true,
        previousPaths: new Set<string>(),
      };
      if (w.moves) {
        const path = stableKey(w.moves);
        if (side === "before") row.previousPaths.add(path);
        else if (row.previousPaths.has(path)) row.samePath = true;
      } else row.pathsRecorded = false;
      row[side]++;
      rows.set(key, row);
    }
  }
  return { comparable, rows: [...rows.values()], ungrouped };
}

export function changedLines(before: string, after: string) {
  const a = before.split("\n"),
    b = after.split("\n");
  let start = 0,
    end = 0;
  while (start < a.length && start < b.length && a[start] === b[start]) start++;
  while (
    end < a.length - start &&
    end < b.length - start &&
    a[a.length - end - 1] === b[b.length - end - 1]
  )
    end++;
  return {
    line: start + 1,
    removed: a.slice(start, a.length - end),
    added: b.slice(start, b.length - end),
  };
}
