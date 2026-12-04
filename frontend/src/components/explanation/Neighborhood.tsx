import { useId } from "react";
import type { Schemas } from "../../api/client";
import { relation, nodeKinds } from "./graphLabels";
type DisplayNode = Pick<Schemas["GraphNode"], "id" | "kind" | "label">;
type DisplayEdge = Pick<Schemas["GraphEdge"], "source" | "target" | "kind">;
export function Neighborhood({
  graph,
  focus,
  related,
  active,
  select,
}: {
  graph: { nodes: DisplayNode[] };
  focus: DisplayNode;
  related: DisplayEdge[];
  active: Set<string>;
  select: (n: string) => void;
}) {
  const marker = useId();
  const inIds = [
    ...new Set(
      related
        .filter((e) => e.target === focus.id && e.source !== focus.id)
        .map((e) => e.source),
    ),
  ];
  const outIds = [
    ...new Set(
      related
        .filter(
          (e) =>
            e.source === focus.id &&
            e.target !== focus.id &&
            !inIds.includes(e.target),
        )
        .map((e) => e.target),
    ),
  ];
  const height = Math.max(206, Math.max(inIds.length, outIds.length) * 68 + 44);
  const positions = new Map<string, { x: number; y: number }>([
    [focus.id, { x: 295, y: height / 2 }],
  ]);
  for (const [column, ids] of [inIds, outIds].entries()) {
    ids.forEach((id, i) =>
      positions.set(id, {
        x: column === 0 ? 92 : 498,
        y: height / 2 + (i - (ids.length - 1) / 2) * 68,
      }),
    );
  }
  return (
    <div className="graph-scroll">
      <svg
        className="review-graph"
        role="group"
        aria-label="선택한 노드의 인접 규칙 그래프"
        viewBox={`0 0 590 ${height}`}
        style={{ height: Math.max(225, height) }}
      >
        <defs>
          {Object.keys(relation).map((k) => (
            <marker
              key={k}
              id={`${marker}-arrow-${k}`}
              markerWidth="7"
              markerHeight="7"
              refX="6"
              refY="3.5"
              orient="auto"
              viewBox="0 0 7 7"
            >
              <path d="M0 0L7 3.5L0 7" className={k} />
            </marker>
          ))}
        </defs>
        {related.map((e) => {
          const a = positions.get(e.source),
            b = positions.get(e.target);
          if (!a || !b) return null;
          const dir = b.x > a.x ? 1 : -1;
          // Separate the read and write paths of a read-modify-write effect.
          const offset = e.kind === "read" ? -6 : e.kind === "write" ? 6 : 0;
          const fromY = a.y + offset,
            toY = b.y + offset;
          return (
            <path
              key={e.source + e.kind + e.target}
              className={`relation ${e.kind}`}
              d={`M${a.x + dir * 72} ${fromY} C${(a.x + b.x) / 2} ${fromY}, ${(a.x + b.x) / 2} ${toY}, ${b.x - dir * 73} ${toY}`}
              markerEnd={`url(#${marker}-arrow-${e.kind})`}
            >
              <title>
                {relation[e.kind]} · {e.source} → {e.target}
              </title>
            </path>
          );
        })}
        {[...positions].map(([id, p]) => {
          const n = graph.nodes.find((n) => n.id === id);
          if (!n) return null;
          return (
            <g
              key={id}
              transform={`translate(${p.x - 72} ${p.y - 21})`}
              className={`graph-node ${id === focus.id ? "selected" : ""} ${active.has(id) ? "active" : ""}`}
              role="button"
              aria-label={`그래프 노드 ${id}`}
              tabIndex={0}
              onClick={() => select(id)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  select(id);
                }
              }}
            >
              <title>
                {id} · {nodeKinds[n.kind] ?? n.kind}
              </title>
              <rect width="144" height="42" rx="6" />
              <text x="9" y="15" className="node-kind">
                {active.has(id) ? "● " : ""}
                {nodeKinds[n.kind] ?? n.kind}
              </text>
              <text x="9" y="32">
                {n.label.length > 17 ? n.label.slice(0, 16) + "…" : n.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
