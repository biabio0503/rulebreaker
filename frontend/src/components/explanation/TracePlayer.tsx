import { useEffect, useState } from "react";
import type { RuleModel } from "../../api/client";
import {
  guardSummary,
  locText,
  moveText,
  detailFor,
  observation,
  rows,
  stepsFor,
  targetText,
  unknownValue,
  value,
  type Evidence,
  type Frame,
  type Jump,
  type Location,
  type Move,
  type StepEvidence,
  type Views,
  type Witness,
} from "./evidence";

export function SourceLinks({
  items,
  jump,
  referenceJump,
}: {
  items: Location[];
  jump: Jump;
  referenceJump?: Jump;
}) {
  if (!items.length) return <span>{unknownValue}</span>;
  return (
    <div className="ex-locations">
      {items.map((l, i) => {
        const open =
          l.side === "candidate"
            ? jump
            : l.side === "reference"
              ? referenceJump
              : undefined;
        return open && l.line != null ? (
          <button key={i} onClick={() => open(l.line!, l.column ?? 1, l.path)}>
            {locText(l)}
          </button>
        ) : (
          <code key={i}>{locText(l)}</code>
        );
      })}
    </div>
  );
}
function Initial({ views }: { views?: Views | null }) {
  return views && Object.keys(views).length ? (
    <pre>{JSON.stringify(views, null, 2)}</pre>
  ) : (
    <p>초기 상태 {unknownValue}</p>
  );
}
function FrameView({
  model,
  frame,
  move,
  step,
  jump,
  referenceJump,
  selectRule,
}: {
  model?: RuleModel;
  frame?: Frame;
  move?: Move;
  step?: StepEvidence;
  jump: Jump;
  referenceJump?: Jump;
  selectRule?: (rule: string) => void;
}) {
  return (
    <div>
      <p>
        <strong>{move ? moveText(move) : unknownValue}</strong> · 대상{" "}
        {targetText(step)}
      </p>
      <p>
        {frame
          ? (frame.allowed ? "허용" : "거부") + " · " + frame.reason
          : unknownValue}{" "}
        · 행동 조건(guard) <code>{value(step?.execution?.guard)}</code>
      </p>
      {model && (
        <p>
          {guardSummary(model, move, frame, step)}{" "}
          {move &&
            selectRule &&
            model.actions.some((a) => a.id === move.action) && (
              <button onClick={() => selectRule("action:" + move.action)}>
                행동 규칙 보기 · {move.action}
              </button>
            )}
        </p>
      )}
      {step?.execution ? (
        <ul>
          {step.execution.effects.map((effect) => (
            <li key={effect.rule_id}>
              {selectRule ? (
                <button onClick={() => selectRule(effect.rule_id)}>
                  {effect.rule_id}
                </button>
              ) : (
                <code>{effect.rule_id}</code>
              )}{" "}
              · 조건 {value(effect.condition)} ·{" "}
              {effect.fired ? "실행됨" : "실행되지 않음"}
            </li>
          ))}
          {!step.execution.effects.length && <li>기록된 효과 없음</li>}
        </ul>
      ) : (
        <p>효과별 조건과 실행 여부 {unknownValue}</p>
      )}
      {frame && (
        <table className="board-observed">
          <caption>이전 상태와 이후 상태</caption>
          <thead>
            <tr>
              <th>주체</th>
              <th>항목</th>
              <th>이전</th>
              <th>이후</th>
              <th>변화</th>
            </tr>
          </thead>
          <tbody>
            {rows(frame).map((r) => (
              <tr
                key={JSON.stringify([r.actor, r.name])}
                className={r.changed ? "ex-changed" : undefined}
              >
                <th scope="row">{r.actor}</th>
                <td>{r.name}</td>
                <td>{value(r.before)}</td>
                <td>{value(r.after)}</td>
                <td>{r.changed ? "변경" : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {!!step?.locations?.length && (
        <SourceLinks
          items={step.locations}
          jump={jump}
          referenceJump={referenceJump}
        />
      )}
    </div>
  );
}
export function TracePlayer({
  model,
  e,
  index,
  w,
  jump,
  referenceJump,
  selectRule,
}: {
  model: RuleModel;
  e: Evidence;
  index: number;
  w: Witness;
  jump: Jump;
  referenceJump?: Jump;
  selectRule: (rule: string) => void;
}) {
  const moves = w.moves ?? [],
    end = moves.length;
  const [n, setN] = useState(0),
    [playing, setPlaying] = useState(false);
  const observed = observation(w, detailFor(e, index)),
    candidate = stepsFor(e, index, "candidate"),
    reference = stepsFor(e, index, "reference");
  const stopAt = (n: number) => {
    setPlaying(false);
    setN(n);
  };
  useEffect(() => {
    if (!playing || n >= end) return;
    const timer = window.setTimeout(() => {
      setN(n + 1);
      if (n + 1 === end) setPlaying(false);
    }, 1200);
    return () => window.clearTimeout(timer);
  }, [playing, n, end]);
  const tag = (at: number) => {
    if (at === observed.firstStep)
      return w.certainty === "CONFIRMED"
        ? " · 최초 위반 관측"
        : " · 최초 차이 관측";
    if (at === observed.step || (at === end && observed.firstStep !== null))
      return " · 종점 관측";
    if (w.kind === "closed_cycle" && w.loop_start != null && at > 0)
      return at <= w.loop_start ? " · 진입 경로" : " · 순환 구간";
    return "";
  };
  return (
    <section className="ex-trace" aria-label="반례 단계별 재생">
      <h4>반례 재생</h4>
      <label>
        재생할 단계
        <select value={n} onChange={(ev) => stopAt(Number(ev.target.value))}>
          <option value={0}>0 · 초기 상태{tag(0)}</option>
          {moves.map((m, i) => (
            <option key={i} value={i + 1}>
              {i + 1} · {moveText(m)}
              {tag(i + 1)}
            </option>
          ))}
        </select>
      </label>
      <details>
        <summary>전체 행동열 · {end}수</summary>
        <ol>
          {moves.map((m, i) => (
            <li key={i}>
              <button onClick={() => stopAt(i + 1)}>
                {moveText(m)}
                {tag(i + 1)}
              </button>
            </li>
          ))}
        </ol>
      </details>
      <div className="action-row">
        <button disabled={n === 0} onClick={() => stopAt(n - 1)}>
          이전 단계
        </button>
        <button disabled={n === end} onClick={() => stopAt(n + 1)}>
          다음 단계
        </button>
        <button
          disabled={!end}
          onClick={() => {
            setN(0);
            setPlaying(true);
          }}
        >
          처음부터 재생
        </button>
        {playing && (
          <button onClick={() => setPlaying(false)}>일시 정지</button>
        )}
        {observed.step !== null && observed.step !== n && (
          <button onClick={() => stopAt(observed.step!)}>
            판정 단계로 이동
          </button>
        )}
      </div>
      <h5>
        {n === 0 ? "초기 상태" : n + "수"}
        {tag(n)}
      </h5>
      {n === 0 ? (
        <Initial views={w.initial ?? e.candidate?.initial} />
      ) : (
        <FrameView
          model={model}
          frame={w.trace?.[n - 1]}
          move={moves[n - 1]}
          step={candidate?.[n - 1]}
          jump={jump}
          referenceJump={referenceJump}
          selectRule={selectRule}
        />
      )}
      {e.analysis.mode === "reference" && (
        <details>
          <summary>기준 모델의 같은 단계</summary>
          {n === 0 ? (
            <Initial views={w.reference_initial ?? e.reference?.initial} />
          ) : (
            <FrameView
              frame={w.reference_trace?.[n - 1]}
              move={w.reference_moves?.[n - 1]}
              step={reference?.[n - 1]}
              jump={jump}
              referenceJump={referenceJump}
            />
          )}
        </details>
      )}
    </section>
  );
}
