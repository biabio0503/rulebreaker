import { isNode, LineCounter, parseDocument } from "yaml";
import { Neighborhood } from "./Neighborhood";
import { nodeKinds, relation } from "./graphLabels";
import type { Rules, traceDependencies } from "./dependencies";
import type { Jump } from "./evidence";
import "../../screens/review.css";

export function sourceLookup(source: string) {
  const lineCounter = new LineCounter();
  const normalized = source.replace(/\r\n|[\r\u0085\u2028\u2029]/g, "\n");
  const doc = parseDocument(normalized, { lineCounter, version: "1.1" });
  const lines = normalized.split("\n");
  return (path: (string | number)[]) => {
    const n = doc.getIn(path, true);
    if (doc.errors.length || !isNode(n) || !n.range) return null;
    const { line, col } = lineCounter.linePos(n.range[0]);
    // Studio uses Unicode code points, whereas YAML's offsets are UTF-16.
    return {
      line,
      col: [...(lines[line - 1] ?? "").slice(0, col - 1)].length + 1,
    };
  };
}
export function RuleGraph({
  graph,
  slice,
  selected,
  select,
  lookup,
  jump,
  executed,
  all,
  setAll,
}: {
  all: boolean;
  setAll: (all: boolean) => void;
  graph: Rules;
  slice?: ReturnType<typeof traceDependencies>;
  selected: string;
  select: (id: string) => void;
  lookup: ReturnType<typeof sourceLookup>;
  jump: Jump;
  executed: Set<string>;
}) {
  const visible = graph.nodes.filter(
    (n) => all || !slice || slice.rules.has(n.id),
  );
  const ids = new Set(visible.map((n) => n.id));
  const focus =
    visible.find((n) => n.id === selected) ??
    visible.find((n) => n.kind === "rule") ??
    visible.find((n) => n.kind === "action") ??
    visible[0];
  const edges = focus
    ? graph.edges.filter(
        (e) =>
          (e.source === focus.id || e.target === focus.id) &&
          ids.has(e.target) &&
          ids.has(e.source),
      )
    : [];
  const pos = focus && focus.path[0] !== "properties" && lookup(focus.path);
  return (
    <section className="ex-rule-graph" aria-label="규칙 의존성">
      <h4>규칙 의존성 그래프</h4>
      <div className="board-controls">
        {slice && (
          <label>
            그래프 범위
            <select
              value={all ? "all" : "related"}
              onChange={(e) => setAll(e.target.value === "all")}
            >
              <option value="related">이 발견과 관련된 규칙</option>
              <option value="all">분석 규칙 전체</option>
            </select>
          </label>
        )}
        {focus && (
          <label>
            살펴볼 규칙·변수
            <select value={focus.id} onChange={(e) => select(e.target.value)}>
              {visible.map((n) => (
                <option key={n.id} value={n.id}>
                  {nodeKinds[n.kind]} · {n.id}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {focus ? (
        <>
          <Neighborhood
            graph={graph}
            focus={focus}
            related={edges}
            active={executed}
            select={select}
          />
          <p>
            화살표는 선언된 읽기·쓰기·실행 관계입니다. ●는 실행 기록이 있는
            노드입니다.
          </p>
          <ul>
            {edges.map((e) => (
              <li key={e.source + e.kind + e.target}>
                <code>{e.source}</code> → {relation[e.kind]} →{" "}
                <code>{e.target}</code>
              </li>
            ))}
          </ul>
          <strong>{focus.id}</strong>
          <pre>{JSON.stringify(focus.definition, null, 2)}</pre>
          {pos ? (
            <button onClick={() => jump(pos.line, pos.col, focus.path)}>
              규칙 작성 위치 · {pos.line}행 {pos.col}열
            </button>
          ) : (
            <span>YAML 위치 확인 불가</span>
          )}
        </>
      ) : (
        <p>이 발견에 연결된 규칙을 확인할 수 없습니다.</p>
      )}
      {!!slice?.history.length && (
        <details open>
          <summary>판정 전의 관련 행동 기록</summary>
          <p>
            행동열에서 확인된 선행 행동입니다. 각 수에서 검증 조건이
            적용됐는지는 별도 평가 기록이 필요합니다.
          </p>
          <ol>
            {slice.history.map((h) => (
              <li key={h.step} value={h.step}>
                {h.label}
              </li>
            ))}
          </ol>
        </details>
      )}
      {slice && (
        <details open={slice.links.length > 0}>
          <summary>선행 행동의 상태 변화</summary>
          {slice.links.length ? (
            <ul>
              {slice.links.map((l) => (
                <li key={JSON.stringify(l)}>
                  {l.from}수에서 바뀐{" "}
                  <code>
                    {l.actor} / {l.variable}
                  </code>{" "}
                  값을 {l.to}수의 조건이나 효과가 참조할 수 있습니다.
                </li>
              ))}
            </ul>
          ) : (
            <p>근거가 있는 선행 행동 연결을 확인할 수 없습니다.</p>
          )}
        </details>
      )}
    </section>
  );
}
