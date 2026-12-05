import { useWorkbench } from "../context";
import { useEffect, useRef, useState } from "react";
import { Icon } from "../../components/UI";
import type { TracePlayerProps } from "../../components/explanation/TracePlayer";
import {
  detailFor,
  moveText,
  observation,
  stepsFor,
  value,
} from "../../components/explanation/evidence";
import { StateInspector } from "./StateInspector";
import "./debugger.css";

export function CounterexampleDebugger({
  e,
  index,
  w,
  model,
  jump,
}: TracePlayerProps) {
  const moves = w.moves ?? [];
  const end = moves.length;
  const observed = observation(w, detailFor(e, index));
  const marker = observed.firstStep;
  const [fallback, setFallback] = useState(marker ?? 0);
  const workspace = useWorkbench();
  const selection = workspace?.debug;
  const runId =
    selection?.run?.packet.analysis === e.analysis
      ? selection.run.id
      : undefined;
  const tracked = runId !== undefined && index === selection?.index;
  const at = tracked ? selection.step : fallback;
  const dispatch = workspace?.dispatchDebug;
  function setAt(step: number) {
    if (tracked && dispatch) dispatch({ type: "step", runId, index, step });
    else setFallback(step);
  }
  const [playing, setPlaying] = useState(false);
  const timeline = useRef<HTMLDivElement>(null);
  const step = stepsFor(e, index)?.[at - 1];
  const move = moves[at - 1];
  const frame = w.trace?.length === end ? w.trace[at - 1] : undefined;
  const actionIndex = move
    ? model.actions.findIndex((a) => a.id === move.action)
    : -1;
  const location = step?.locations?.find(
    (l) =>
      l.side === "candidate" &&
      l.path.length === 3 &&
      l.path[0] === "actions" &&
      l.path[1] === actionIndex &&
      l.path[2] === "id" &&
      l.line != null,
  );
  useEffect(() => {
    if (!playing || at >= end) return;
    const timer = window.setTimeout(() => {
      setAt(at + 1);
      if (at + 1 === end) setPlaying(false);
    }, 900);
    return () => window.clearTimeout(timer);
  }, [at, end, playing, runId, index]);
  useEffect(() => {
    const strip = timeline.current;
    const active = strip?.children.item(at);
    if (!strip || !active) return;
    const clip = strip.getBoundingClientRect(),
      node = active.getBoundingClientRect();
    if (node.left < clip.left) strip.scrollLeft += node.left - clip.left;
    else if (node.right > clip.right)
      strip.scrollLeft += node.right - clip.right;
  }, [at]);
  function select(next: number, focus = false) {
    setPlaying(false);
    setAt(next);
    if (focus)
      (
        timeline.current?.children.item(next) as HTMLButtonElement | null
      )?.focus({ preventScroll: true });
  }
  const initial =
    w.initial && Object.keys(w.initial).length
      ? w.initial
      : e.candidate?.initial;
  const isRisk = w.certainty !== "CONFIRMED";
  const markName = isRisk ? "최초 차이" : "최초 위반";
  if (w.kind === "reachability" && !end)
    return (
      <section
        id="rb-counterexample"
        className="rb-counterexample"
        tabIndex={-1}
        aria-label="도달성 근거"
      >
        <h3>도달성 인증서</h3>
        <p>{observed.text}</p>
        {w.certificate && <code>{w.certificate.digest}</code>}
        <p>이 발견에는 재생할 행동열이 없습니다.</p>
      </section>
    );
  return (
    <section
      id="rb-counterexample"
      className="rb-counterexample"
      tabIndex={-1}
      aria-label="반례 단계별 재생"
    >
      <div className="rb-trace-header">
        <h3>
          행동 타임라인{" "}
          <span>
            {at} / {end}
          </span>
        </h3>
        <div role="group" aria-label="재생 컨트롤" className="rb-transports">
          {(
            [
              ["초기 상태로", "Ⅰ‹", 0],
              ["이전 단계", "‹", Math.max(0, at - 1)],
            ] as const
          ).map(([label, icon, n]) => (
            <button
              key={label}
              aria-label={label}
              title={label}
              disabled={!at}
              onClick={() => select(n)}
            >
              {icon}
            </button>
          ))}
          <button
            aria-label={playing ? "일시 정지" : "자동 재생"}
            title={playing ? "일시 정지" : "자동 재생"}
            disabled={!end}
            onClick={() => {
              if (!playing && at === end) setAt(0);
              setPlaying(!playing);
            }}
          >
            {playing ? "Ⅱ" : "▷"}
          </button>
          {(
            [
              ["다음 단계", "›", Math.min(end, at + 1)],
              ["마지막 단계", "›Ⅰ", end],
            ] as const
          ).map(([label, icon, n]) => (
            <button
              key={label}
              aria-label={label}
              title={label}
              disabled={at === end}
              onClick={() => select(n)}
            >
              {icon}
            </button>
          ))}
        </div>
      </div>
      <div
        className="rb-timeline"
        ref={timeline}
        role="group"
        aria-label="행동 타임라인"
      >
        {[undefined, ...moves].map((m, n) => {
          const tag =
            n === marker
              ? markName
              : marker === null && n === observed.step
                ? "종점 관측"
                : null;
          return (
            <button
              key={n}
              aria-current={at === n ? "step" : undefined}
              tabIndex={at === n ? 0 : -1}
              data-marker={
                n === marker ? (isRisk ? "risk" : "violation") : undefined
              }
              title={m ? moveText(m) : "초기 상태"}
              onClick={() => select(n)}
              onKeyDown={(ev) => {
                const target = (
                  {
                    ArrowLeft: Math.max(0, n - 1),
                    ArrowRight: Math.min(end, n + 1),
                    Home: 0,
                    End: end,
                  } as Record<string, number>
                )[ev.key];
                if (target !== undefined) {
                  ev.preventDefault();
                  select(target, true);
                }
              }}
            >
              <span className="rb-step-number">{n}</span>
              <span>{m?.action ?? "초기"}</span>
              {m && (
                <span>
                  {m.actor}
                  {w.trace?.length === end
                    ? w.trace[n - 1]?.allowed
                      ? " · 허용"
                      : " · 거부"
                    : ""}
                </span>
              )}
              {tag && <span className="rb-step-marker">{tag}</span>}
            </button>
          );
        })}
      </div>
      <div className="rb-current-step">
        {tracked && (
          <span>
            {selection.linked
              ? selection.mode === "free"
                ? "자유 탐색"
                : "결함 자동 추적"
              : "분석 당시 기록"}
          </span>
        )}
        <strong aria-live={playing ? "off" : "polite"}>
          {at === 0
            ? "초기 상태"
            : at + "수 · " + (move ? moveText(move) : "기록 없음")}
        </strong>
        {frame && (
          <span>
            {frame.allowed ? "허용" : "거부"} · {frame.reason}
          </span>
        )}
        {w.kind === "closed_cycle" && w.loop_start != null && at > 0 && (
          <span>{at <= w.loop_start ? "진입 경로" : "순환 구간"}</span>
        )}
        {location && move && (
          <button
            onClick={() =>
              jump(location.line!, location.column ?? 1, location.path)
            }
          >
            <Icon name="studio" size={13} />
            관련 규칙 열기 · {move.action}
          </button>
        )}
        {marker !== null && at !== marker && (
          <button onClick={() => select(marker)}>
            {markName} {marker}수로 이동
          </button>
        )}
      </div>
      <StateInspector
        initial={initial}
        atStart={!at}
        frame={frame}
        witness={w}
        showObserved={at > 0 && at === end && marker === at}
      />
      {step?.execution && (
        <details className="rb-step-details">
          <summary>조건·효과 실행 근거</summary>
          <p>
            실행 조건 <code>{value(step.execution.guard)}</code>
          </p>
          {step.execution.effects.map((effect) => (
            <p key={effect.rule_id}>
              <code>{effect.rule_id}</code> · 조건 {value(effect.condition)} ·{" "}
              {effect.fired ? "실행됨" : "실행되지 않음"}
            </p>
          ))}
          {step.targets?.map((t) => (
            <p key={t.role}>
              대상 {t.role} · {t.parameter} = {value(t.value)}
            </p>
          ))}
          {step.locations
            ?.filter((l) => l.side === "candidate" && l.line != null)
            .map((l) => (
              <button
                key={JSON.stringify(l.path)}
                onClick={() => jump(l.line!, l.column ?? 1, l.path)}
              >
                {l.path.join(".")} · L{l.line}
              </button>
            ))}
        </details>
      )}
      {w.certificate && (
        <details>
          <summary>그래프 인증서</summary>
          <p>{observed.text}</p>
          <code>{w.certificate.digest}</code>
        </details>
      )}
    </section>
  );
}
