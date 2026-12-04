import { useEffect, useRef, useState } from "react";
import { one, type Schemas } from "../api/client";
import {
  Empty,
  ErrorBox,
  Inspector,
  Intro,
  Metric,
  Panel,
} from "../components/UI";
import { ledger, StepDetail, Timeline } from "../components/Trace";
import type { Move, ScreenProps } from "../workspace";

export default function Simulator({
  revision,
  selection,
  setSelection,
}: ScreenProps) {
  const [actor, setActor] = useState(revision.ast.actors[0] || ""),
    actions = revision.ast.actions.filter(
      (a) => !a.actors || a.actors.includes(actor),
    );
  const [actionId, setAction] = useState(""),
    action = actions.find((a) => a.id === actionId) || actions[0];
  const [params, setParams] = useState<NonNullable<Move["params"]>>({}),
    [queue, setQueue] = useState<Move[]>([]),
    [step, setStep] = useState<Schemas["StepDTO"] | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(null);
  const active = useRef<AbortController | null>(null),
    trace = selection.simulation;
  async function play(path: Move[]) {
    active.current?.abort();
    const ctl = new AbortController();
    active.current = ctl;
    setBusy(true);
    setError(null);
    try {
      const next = await one(
        "Simulation",
        "/simulate",
        { revision_id: revision.id, moves: path },
        ctl.signal,
      );
      if (!ctl.signal.aborted) {
        setSelection((s) => ({ ...s, simulation: next }));
        setStep(next.steps.at(-1) || null);
      }
    } catch (e) {
      if (!ctl.signal.aborted) setError(e);
    } finally {
      if (!ctl.signal.aborted) setBusy(false);
    }
  }
  useEffect(() => {
    if (!trace) void play([]);
    return () => active.current?.abort();
  }, [revision.id]);
  useEffect(() => {
    setParams(
      Object.fromEntries(
        Object.entries(action?.params || {}).map(([k, v]) => [k, v.initial]),
      ),
    );
  }, [actor, action?.id]);
  const move = (): Move => ({ actor, action: action!.id, params });
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="ANALYSIS / SIMULATION"
          title="Simulator"
          description="행동을 직접 실행해 각 단계의 상태, 보상, 기여를 확인하세요."
        />
        <Panel title="행동 실행">
          <div className="inset">
            <div className="form-row">
              <label className="field">
                참여자
                <select
                  value={actor}
                  onChange={(e) => setActor(e.target.value)}
                >
                  {revision.ast.actors.map((a) => (
                    <option key={a}>{a}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                실행할 행동
                <select
                  value={action?.id || ""}
                  onChange={(e) => setAction(e.target.value)}
                >
                  {actions.map((a) => (
                    <option key={a.id}>{a.id}</option>
                  ))}
                </select>
              </label>
            </div>
            {Object.entries(action?.params || {}).map(([k, p]) => (
              <label className="field" key={k}>
                {k}
                {p.type === "int" ? (
                  <input
                    type="number"
                    min={p.min}
                    max={p.max}
                    value={Number(params[k] ?? p.initial)}
                    onChange={(e) =>
                      setParams((v) => ({ ...v, [k]: Number(e.target.value) }))
                    }
                  />
                ) : (
                  <select
                    value={String(params[k] ?? p.initial)}
                    onChange={(e) =>
                      setParams((v) => ({
                        ...v,
                        [k]:
                          p.type === "bool"
                            ? e.target.value === "true"
                            : e.target.value,
                      }))
                    }
                  >
                    {(p.type === "bool" ? ["false", "true"] : p.values).map(
                      (v) => (
                        <option key={v}>{v}</option>
                      ),
                    )}
                  </select>
                )}
              </label>
            ))}
            <div className="action-row">
              <button
                className="primary"
                disabled={busy || !action}
                onClick={() =>
                  void play([
                    ...(trace?.steps.map((s) => s.move) || []),
                    move(),
                  ])
                }
              >
                한 단계 실행
              </button>
              <button
                disabled={!action || queue.length >= 128}
                onClick={() => setQueue((q) => [...q, move()])}
              >
                대기열 추가
              </button>
              <button
                disabled={busy}
                onClick={() => {
                  setQueue([]);
                  void play([]);
                }}
              >
                초기화
              </button>
            </div>
            <label className="field">
              보호 시나리오 불러오기
              <select
                value=""
                onChange={(e) => {
                  const g = revision.goldens.find(
                    (row) => row.id === e.target.value,
                  );
                  if (g)
                    setQueue(
                      g.actions.map((m) =>
                        typeof m === "string"
                          ? { actor: g.actor || actor, action: m, params: {} }
                          : m,
                      ),
                    );
                }}
              >
                <option value="">시나리오 선택</option>
                {revision.goldens.map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.id} · {g.actions.length}단계
                  </option>
                ))}
              </select>
            </label>
            {queue.length > 0 && (
              <div className="queue">
                <p>{queue.map((m) => m.action).join(" → ")}</p>
                <button onClick={() => void play(queue)} disabled={busy}>
                  전체 실행
                </button>
                <button onClick={() => setQueue([])}>대기열 비우기</button>
              </div>
            )}
          </div>
        </Panel>
        {error != null && <ErrorBox error={error} />}
        <Panel
          title="행동 타임라인"
          trail={<span className="count">{trace?.steps.length ?? 0}</span>}
        >
          {trace ? (
            <Timeline trace={trace} onSelect={setStep} />
          ) : (
            <p className="inset" aria-busy="true">
              초기 상태 불러오는 중…
            </p>
          )}
        </Panel>
      </main>
      <Inspector>
        <h3>현재 원장</h3>
        {trace?.final[actor] && (
          <>
            <Metric name="누적 보상" value={trace.final[actor].reward + "점"} />
            <p>{ledger(trace.final[actor].contribution)}</p>
          </>
        )}
        <hr />
        {step ? <StepDetail step={step} /> : <Empty title="단계 선택" />}
      </Inspector>
    </div>
  );
}
