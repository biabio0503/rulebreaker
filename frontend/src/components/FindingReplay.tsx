import { useState } from "react";
import { one, type Schemas } from "../api/client";
import { StepDetail, Timeline } from "./Trace";
import { ErrorBox } from "./UI";

export function FindingReplay({
  revisionId,
  moves,
}: {
  revisionId: string;
  moves: Schemas["GoldenStep"][];
}) {
  const [trace, setTrace] = useState<Schemas["Simulation"] | null>(null);
  const [step, setStep] = useState<Schemas["StepDTO"] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  async function replay() {
    setBusy(true);
    setError(null);
    try {
      const result = await one("Simulation", "/simulate", {
        revision_id: revisionId,
        moves,
      });
      setTrace(result);
      setStep(result.steps.at(-1) ?? null);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <button onClick={() => void replay()} disabled={busy}>
        {busy ? "재생 중…" : "상태 변화 재생"}
      </button>
      {error != null && <ErrorBox error={error} />}
      {trace &&
        (moves.length ? (
          <Timeline trace={trace} onSelect={setStep} />
        ) : (
          <pre>{JSON.stringify(trace.initial, null, 2)}</pre>
        ))}
      {step && <StepDetail step={step} />}
    </div>
  );
}
