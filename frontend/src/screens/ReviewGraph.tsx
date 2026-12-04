import { useState } from "react";
import type { Schemas } from "../api/client";
import { reviewApi } from "../api/review";
import { Badge, Empty, Metric, Panel } from "../components/UI";
import type { ScreenProps } from "../workspace";
import { Problem, Shell, short, useResource } from "./ReviewCommon";

type Graph = Schemas["GraphDTO"];
const relation: Record<string, string> = {
  read: "읽기",
  write: "쓰기",
  trigger: "실행",
};
const nodeKinds: Record<string, string> = {
  state: "상태",
  rule: "효과",
  action: "행동",
  reward: "보상",
  contribution: "기여",
  parameter: "매개변수",
  constraint: "제약",
};

function Neighborhood({
  graph,
  focus,
  related,
  active,
  select,
}: {
  graph: Graph;
  focus: Schemas["GraphNode"];
  related: Graph["edges"];
  active: Set<string>;
  select: (n: string) => void;
}) {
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
              id={`arrow-${k}`}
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
          return (
            <path
              key={e.source + e.kind + e.target}
              className={`relation ${e.kind}`}
              d={`M${a.x + dir * 72} ${a.y} C${(a.x + b.x) / 2} ${a.y}, ${(a.x + b.x) / 2} ${b.y}, ${b.x - dir * 73} ${b.y}`}
              markerEnd={`url(#arrow-${e.kind})`}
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

export default function GraphScreen({
  revision,
  selection,
  jumpToSource,
}: ScreenProps) {
  const [node, setNode] = useState(""),
    [edge, setEdge] = useState("all"),
    [route, setRoute] = useState("none");
  const graph = useResource(revision.id, (signal) =>
    reviewApi.graph(revision.id, signal),
  );
  const full = graph.data;
  const focus =
    full?.nodes.find((n) => n.id === node) ??
    full?.nodes
      .filter((n) => n.kind === "action")
      .sort(
        (a, b) =>
          full.edges.filter((e) => e.source === b.id).length -
          full.edges.filter((e) => e.source === a.id).length,
      )[0] ??
    full?.nodes[0];
  const hunt =
    selection.hunt?.revision_id === revision.id ? selection.hunt : null;
  const pairId =
    hunt && (route === "normal" || route === "alternative") ? hunt.id : null;
  const proof = useResource(
    pairId && pairId + ":" + selection.pairIndex,
    (signal) => reviewApi.proof(pairId!, selection.pairIndex, signal),
  );
  const manual =
    selection.simulation?.revision_hash === revision.sha256
      ? selection.simulation
      : null;
  const trace =
    route === "manual"
      ? manual
      : route === "normal"
        ? proof.data?.original.normal
        : route === "alternative"
          ? proof.data?.original.alternative
          : null;
  const active = new Set<string>();
  for (const s of trace?.steps ?? []) {
    if (s.guard !== null) active.add("action:" + s.move.action);
    for (const e of s.effects) if (e.fired) active.add(e.rule_id);
  }
  const links =
    full?.edges.filter(
      (e) =>
        (e.source === focus?.id || e.target === focus?.id) &&
        (edge === "all" || e.kind === edge),
    ) ?? [];
  return (
    <Shell
      title="Rule Graph"
      icon="ANALYSIS / RULE GRAPH"
      description="노드를 선택해 상태 읽기, 보상 쓰기, 행동이 실행하는 효과를 따라갑니다."
      rail={
        <>
          <h3>선택한 노드</h3>
          {focus ? (
            <>
              <div className="rail-value">{focus.label}</div>
              <Metric name="종류" value={nodeKinds[focus.kind] ?? focus.kind} />
              <Metric
                name="원본 위치"
                value={`L${focus.line} · C${focus.column}`}
              />
              {active.has(focus.id) && (
                <Badge tone="cyan">경로에서 실행됨</Badge>
              )}
              <p className="hash-wrap">{focus.id}</p>
              <button onClick={() => jumpToSource(focus.line)}>
                원본 위치 열기
              </button>
            </>
          ) : (
            <p>그래프를 불러오는 중입니다.</p>
          )}
          {full && (
            <>
              <h3>규칙 구조</h3>
              <Metric name="노드" value={full.nodes.length} />
              <Metric name="간선" value={full.edges.length} />
              <Metric name="순환 그룹" value={full.cycles.length} />
              <Metric name="규칙 해시" value={short(revision.sha256)} />
              {full.truncated && <Badge tone="warn">표시 한도 도달</Badge>}
            </>
          )}
        </>
      }
    >
      <Problem
        error={graph.error ?? proof.error}
        retry={graph.error ? graph.retry : proof.retry}
      />
      {graph.loading && <p role="status">규칙 그래프를 불러오는 중…</p>}
      {full && focus ? (
        <>
          <Panel
            title="규칙 연결"
            trail={<Badge tone="cyan">{links.length}개 관계</Badge>}
          >
            <div className="review-controls">
              <label className="field">
                규칙 노드
                <select
                  value={focus.id}
                  onChange={(e) => setNode(e.target.value)}
                >
                  {full.nodes.map((n) => (
                    <option key={n.id} value={n.id}>
                      {nodeKinds[n.kind]} · {n.id}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                간선 유형
                <select value={edge} onChange={(e) => setEdge(e.target.value)}>
                  <option value="all">전체 관계</option>
                  {Object.entries(relation).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                강조할 경로
                <select
                  value={route}
                  onChange={(e) => setRoute(e.target.value)}
                >
                  <option value="none">강조 없음</option>
                  <option disabled={!manual} value="manual">
                    수동 실행
                  </option>
                  <option disabled={!hunt || !hunt.result} value="normal">
                    선택한 정상 경로
                  </option>
                  <option disabled={!hunt || !hunt.result} value="alternative">
                    선택한 대안 경로
                  </option>
                </select>
              </label>
            </div>
            <Neighborhood
              graph={full}
              focus={focus}
              related={links}
              active={active}
              select={setNode}
            />
            <div className="graph-legend">
              {Object.entries(relation).map(([k, v]) => (
                <span key={k} className={k}>
                  {v}
                </span>
              ))}
              {trace && <span>● 경로에서 실행됨</span>}
            </div>
          </Panel>
          <Panel title="인접 관계">
            {links.length ? (
              <div className="review-links">
                {links.map((e) => (
                  <button
                    key={e.source + e.kind + e.target}
                    onClick={() =>
                      setNode(e.source === focus.id ? e.target : e.source)
                    }
                  >
                    <span>{relation[e.kind]}</span>
                    <code>{e.source}</code>
                    <i>→</i>
                    <code>{e.target}</code>
                  </button>
                ))}
              </div>
            ) : (
              <Empty title="이 조건에 해당하는 연결이 없습니다." />
            )}
          </Panel>
          {!!full.cycles.length && (
            <details className="source-compare">
              <summary>순환 그룹 {full.cycles.length}개</summary>
              {full.cycles.map((group) => (
                <p key={group.join("/")} className="hash-wrap">
                  {group.join(" · ")}
                </p>
              ))}
            </details>
          )}
        </>
      ) : (
        !graph.loading &&
        !graph.error && <Empty title="표시할 노드가 없습니다." />
      )}
    </Shell>
  );
}
