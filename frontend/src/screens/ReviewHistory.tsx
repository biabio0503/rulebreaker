import { useState } from "react";
import { api } from "../api/client";
import { Badge, Metric, Panel, formatDate } from "../components/UI";
import type { ScreenProps } from "../workspace";
import {
  Problem,
  Shell,
  Sources,
  Value,
  short,
  useAction,
  useResource,
} from "./ReviewCommon";

type Change = { path: string; before: unknown; after: unknown };
function compare(left: unknown, right: unknown): Change[] {
  const changes: Change[] = [];
  function walk(a: unknown, b: unknown, path: string) {
    if (a === b || changes.length >= 201) return;
    if (
      a &&
      b &&
      typeof a === "object" &&
      typeof b === "object" &&
      Array.isArray(a) === Array.isArray(b)
    ) {
      const x: Record<string, unknown> = { ...a },
        y: Record<string, unknown> = { ...b };
      for (const k of new Set([...Object.keys(x), ...Object.keys(y)]))
        walk(x[k], y[k], path ? path + "." + k : k);
    } else changes.push({ path, before: a, after: b });
  }
  walk(left, right, "");
  return changes;
}
export default function HistoryScreen({
  project,
  revision,
  onSave,
}: ScreenProps) {
  const history = useResource(project.id + ":" + revision.id, (s) =>
    api.history(project.id, s),
  );
  const [selection, select] = useState(""),
    action = useAction();
  const rows = history.data ?? [];
  const selected = rows.find((r) => r.id === selection) ?? rows[0];
  const loaded = useResource(selected?.id ?? null, (s) =>
    api.revision(selected!.id, s),
  );
  const view = loaded.data;
  const changes = view ? compare(view.ast, revision.ast) : [];
  const restore = async () => {
    if (
      !view ||
      view.id === revision.id ||
      !window.confirm("선택한 버전의 규칙을 새 버전으로 복원할까요?")
    )
      return;
    const r = await api.restore(view.id, revision.id);
    select(r.id);
    onSave(r);
  };
  return (
    <Shell
      title="Version History"
      icon="WORKSPACE / VERSION HISTORY"
      description="저장한 규칙을 현재 버전과 비교하고 이전 규칙을 새 버전으로 복원합니다."
      rail={
        <>
          <h3>현재 버전</h3>
          <div className="rail-value">{revision.ast.id}</div>
          <Metric name="규칙 해시" value={short(revision.sha256)} />
          <Metric name="버전 수" value={history.data?.length ?? "—"} />
          {view && (
            <>
              <h3>선택한 버전</h3>
              <Metric name="생성 시각" value={formatDate(view.created_at)} />
              <Metric name="부모 버전" value={short(view.parent_id)} />
              <Metric name="생성 방식" value={view.provenance.kind ?? "저장"} />
              <p className="hash-wrap">{view.sha256}</p>
              {Object.entries(view.provenance)
                .filter(([k]) => k !== "kind")
                .map(([k, v]) => (
                  <Metric
                    key={k}
                    name={k}
                    value={<code className="provenance-value">{v}</code>}
                  />
                ))}
            </>
          )}
        </>
      }
    >
      <Problem
        error={action.error ?? history.error ?? loaded.error}
        retry={history.error ? history.retry : loaded.retry}
      />
      <Panel
        title="버전 이력"
        trail={history.data && <Badge tone="cyan">{rows.length}개 버전</Badge>}
      >
        {history.loading && (
          <p className="inset" role="status">
            버전 이력을 불러오는 중…
          </p>
        )}
        <div className="history-list">
          {rows.map((r, i) => (
            <button
              key={r.id}
              className={r.id === selected?.id ? "selected" : ""}
              aria-pressed={r.id === selected?.id}
              onClick={() => select(r.id)}
            >
              <i />
              <strong>v{rows.length - i}</strong>
              <code>{short(r.sha256)}</code>
              <span>{formatDate(r.created_at)}</span>
              {r.id === revision.id && <Badge tone="cyan">현재 버전</Badge>}
              <small>{r.provenance.kind}</small>
            </button>
          ))}
        </div>
      </Panel>
      <Panel title="변경된 규칙">
        <div className="inset">
          <label className="field">
            비교할 버전
            <select
              disabled={!rows.length}
              value={selected?.id ?? ""}
              onChange={(e) => select(e.target.value)}
            >
              {rows.map((r, i) => (
                <option key={r.id} value={r.id}>
                  v{rows.length - i} · {short(r.sha256)}
                </option>
              ))}
            </select>
          </label>
          {loaded.loading && <p role="status">버전을 불러오는 중…</p>}
          {view && (
            <>
              {changes.length ? (
                <div className="review-changes">
                  {changes.slice(0, 200).map((c) => (
                    <div key={c.path} className="rule-edit">
                      <code>{c.path}</code>
                      <div className="review-columns">
                        <div className="diff-minus">
                          <small>선택 버전</small>
                          <Value value={c.before} />
                        </div>
                        <div className="diff-plus">
                          <small>현재 버전</small>
                          <Value value={c.after} />
                        </div>
                      </div>
                    </div>
                  ))}
                  {changes.length > 200 && (
                    <p>
                      처음 변경 200개를 표시합니다. 전체 YAML은 아래에서
                      비교하세요.
                    </p>
                  )}
                </div>
              ) : (
                <p>
                  {view.id === revision.id
                    ? "현재 버전을 보고 있습니다."
                    : "두 버전의 규칙이 같습니다."}
                </p>
              )}
              <Sources
                left={view.source}
                right={revision.source}
                leftTitle="선택한 버전 YAML"
                rightTitle="현재 버전 YAML"
              />
              <div className="action-row">
                <button
                  disabled={action.busy || view.id === revision.id}
                  onClick={() => void action.act(restore)}
                >
                  선택한 버전 복원
                </button>
              </div>
            </>
          )}
        </div>
      </Panel>
    </Shell>
  );
}
