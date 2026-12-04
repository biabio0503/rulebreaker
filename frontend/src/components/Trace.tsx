import { useState } from "react";
import type { Schemas } from "../api/client";
import type { Simulation } from "../workspace";
import { Badge, Empty, Metric } from "./UI";

export function ledger(values: Record<string, unknown>) {
  return (
    Object.entries(values)
      .map(([k, v]) => k + " " + String(v))
      .join(" · ") || "—"
  );
}
export function StepDetail({ step }: { step: Schemas["StepDTO"] }) {
  return (
    <div className="step-detail">
      <Metric name="참여자" value={step.move.actor} />
      <Metric name="실행 조건" value={String(step.guard ?? "미평가")} />
      <Metric name="판정" value={step.reason} />
      {step.detail && <p>{step.detail}</p>}
      {step.before && step.after && (
        <>
          <h3>상태 변화</h3>
          {Object.keys(step.before.state).map((key) => (
            <Metric
              key={key}
              name={key}
              value={
                String(step.before?.state[key]) +
                " → " +
                String(step.after?.state[key])
              }
            />
          ))}
          <Metric
            name="보상"
            value={step.before.reward + " → " + step.after.reward}
          />
          <small>기여</small>
          <p>
            {ledger(step.before.contribution)} →{" "}
            {ledger(step.after.contribution)}
          </p>
        </>
      )}
      <h3>규칙 평가</h3>
      {step.effects.map((ef) => (
        <div className="source-link" key={ef.rule_id}>
          <span>
            {ef.rule_id}
            <small>{ef.fired ? " 적용" : " 미적용"}</small>
          </span>
          <strong>
            {ef.reward_delta > 0 ? "+" : ""}
            {ef.reward_delta}
          </strong>
        </div>
      ))}
    </div>
  );
}
export function Timeline({
  trace,
  title,
  onSelect,
}: {
  trace: Simulation;
  title?: string;
  onSelect?: (s: Schemas["StepDTO"]) => void;
}) {
  const [chosen, setChosen] = useState(-1);
  return (
    <section className="timeline">
      {title && <h3>{title}</h3>}
      {trace.steps.length ? (
        trace.steps.map((s, i) => (
          <button
            key={i}
            className={"trace-step " + (chosen === i ? "selected" : "")}
            onClick={() => {
              setChosen(i);
              onSelect?.(s);
            }}
          >
            <small>{i + 1}</small>
            <span>
              <strong>{s.move.action}</strong>
              <small>{s.move.actor}</small>
            </span>
            <Badge tone={s.allowed ? "good" : "bad"}>
              {s.allowed ? "허용" : "거부"}
            </Badge>
            <strong>{s.after?.reward ?? "—"}점</strong>
          </button>
        ))
      ) : (
        <Empty title="실행된 행동이 없습니다" />
      )}
    </section>
  );
}
