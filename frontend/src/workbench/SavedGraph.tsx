import { useState } from "react";
import type { Revision } from "../api/client";
import { reviewApi } from "../api/review";
import { Neighborhood } from "../components/explanation/Neighborhood";
import { nodeKinds, relation } from "../components/explanation/graphLabels";
import type { Jump } from "../components/explanation/evidence";
import { Problem, useResource } from "../screens/ReviewCommon";
import { useWorkbench, WorkspaceSlot } from "./context";

export function SavedGraph({
  revision,
  source,
  jump,
}: {
  revision: Revision | null;
  source: string | null;
  jump: Jump;
}) {
  const session = useWorkbench();
  const [selected, select] = useState("");
  const [edge, setEdge] = useState("");
  const [visited, setVisited] = useState(false);
  const open = session?.tab === "graph";
  if (open && !visited) setVisited(true);
  const result = useResource(
    visited && revision ? revision.id : null,
    (signal) => reviewApi.graph(revision!.id, signal),
  );
  const graph = result.data;
  const sourceMatches = !!revision && source === revision.source;
  const path = session?.selectedPath;
  const matching =
    sourceMatches && path
      ? graph?.nodes
          .filter(
            (n) =>
              n.path.length > 0 &&
              n.path.every((piece, i) => piece === path[i]),
          )
          .sort((a, b) => b.path.length - a.path.length)[0]
      : undefined;
  function selectNode(id: string) {
    select(id);
    const node = graph?.nodes.find((n) => n.id === id);
    if (sourceMatches && node) session?.selectPath(node.path);
  }
  const focus =
    matching ??
    graph?.nodes.find((n) => n.id === selected) ??
    graph?.nodes.find((n) => n.kind === "action") ??
    graph?.nodes[0];
  const active = new Set(
    sourceMatches
      ? graph?.nodes
          .filter((node) =>
            session?.findingPaths.some(
              (path) =>
                node.path.length > 0 &&
                (node.path.every((part, i) => path[i] === part) ||
                  path.every((part, i) => node.path[i] === part)),
            ),
          )
          .map((node) => node.id)
      : [],
  );
  const edges =
    graph?.edges.filter(
      (e) =>
        (e.source === focus?.id || e.target === focus?.id) &&
        (!edge || edge === e.kind),
    ) ?? [];
  return (
    <WorkspaceSlot name="graph">
      <article className="rb-graph">
        <h2>규칙 의존성 그래프</h2>
        <p>
          {revision
            ? "저장 판본 " +
              revision.id.slice(0, 8) +
              " · 읽기, 쓰기, 실행 관계"
            : "규칙을 검증하고 버전을 저장하면 그래프를 열 수 있습니다."}
        </p>
        {revision && source !== revision.source && (
          <p role="status">
            편집본과 다른 저장 판본을 보고 있습니다. 최신 그래프는 버전 저장 후
            확인하세요.
          </p>
        )}
        <Problem error={result.error} retry={result.retry} />
        {result.loading && <p role="status">그래프를 불러오는 중…</p>}
        {graph && focus && (
          <>
            <div className="rb-graph-controls">
              <label>
                그래프 노드
                <select
                  value={focus.id}
                  onChange={(e) => selectNode(e.target.value)}
                >
                  {graph.nodes.map((n) => (
                    <option key={n.id} value={n.id}>
                      {n.label} · {nodeKinds[n.kind] ?? n.kind}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                관계
                <select value={edge} onChange={(e) => setEdge(e.target.value)}>
                  <option value="">모두</option>
                  {Array.from(new Set(graph.edges.map((e) => e.kind))).map(
                    (k) => (
                      <option key={k} value={k}>
                        {relation[k] ?? k}
                      </option>
                    ),
                  )}
                </select>
              </label>
            </div>
            {active.size > 0 && <p>● 선택한 결함의 행동 또는 관측 변수</p>}
            <Neighborhood
              graph={graph}
              focus={focus}
              related={edges}
              active={active}
              select={selectNode}
            />
            <button
              disabled={!revision || source !== revision.source}
              onClick={() => {
                session?.setTab("editor");
                jump(focus.line, focus.column, focus.path);
              }}
            >
              원문에서 열기 · L{focus.line}
            </button>
            <details>
              <summary>인접 관계 {edges.length}개</summary>
              <ul>
                {edges.map((e) => (
                  <li key={JSON.stringify(e)}>
                    <code>{e.source}</code> → {relation[e.kind] ?? e.kind} →{" "}
                    <code>{e.target}</code>
                  </li>
                ))}
              </ul>
            </details>
            {graph.truncated && <p>표시 한도에 도달했습니다.</p>}
          </>
        )}
      </article>
    </WorkspaceSlot>
  );
}
