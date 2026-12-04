import { useState } from "react";
import { reviewApi } from "../api/review";
import { Badge, Empty, Metric, Panel } from "../components/UI";
import type { ScreenProps } from "../workspace";
import { Problem, Shell, short, useResource } from "./ReviewCommon";

import { Neighborhood } from "../components/explanation/Neighborhood";
import { relation, nodeKinds } from "../components/explanation/graphLabels";
export default function GraphScreen({
  revision,
  selection,
  project,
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
  const definition = focus?.path.reduce<unknown>(
    (part, key) =>
      typeof part === "object" && part !== null && Object.hasOwn(part, key)
        ? (part as Record<string | number, unknown>)[key]
        : undefined,
    revision.ast,
  );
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
          {pairId && (
            <a
              className="btn"
              href={`#/${project.id}/report?run=${encodeURIComponent(pairId)}`}
            >
              이 경로의 분석 보고서
            </a>
          )}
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
              {definition !== undefined && (
                <details className="source-compare">
                  <summary>선택한 규칙 정의</summary>
                  <pre>{JSON.stringify(definition, null, 2)}</pre>
                </details>
              )}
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
