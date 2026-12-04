import { parseDocument } from "yaml";
import {
  detailFor,
  findings,
  rows,
  stepsFor,
  type Evidence,
  type Frame,
  type StepEvidence,
  type Witness,
} from "./evidence";

async function subject(source: string, meta: Evidence["candidate"]) {
  const modelId =
    meta?.model_id ?? parseDocument(source, { version: "1.1" }).get("id");
  if (typeof modelId !== "string" || !modelId)
    throw new Error("원문에서 규칙 ID를 확인할 수 없습니다.");
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(source),
  );
  const sha = Array.from(new Uint8Array(digest), (v) =>
    v.toString(16).padStart(2, "0"),
  ).join("");
  if (meta?.source_sha256 && meta.source_sha256 !== sha)
    throw new Error("규칙 원문이 분석한 원문의 지문과 일치하지 않습니다.");
  return { ...meta, model_id: modelId, source_sha256: sha };
}
function frameDetails(
  moves: Witness["moves"],
  frames: Frame[] | undefined,
  extra?: StepEvidence[],
) {
  if (!moves || !frames || moves.length !== frames.length) return undefined;
  return frames.map((f, i) => {
    const supplied = extra?.[i];
    if (supplied?.changed_state_variables) return supplied;
    const changed: Record<string, string[]> = Object.create(null);
    for (const r of rows(f))
      if (r.changed && r.name.startsWith("state.")) {
        (changed[r.actor] ??= []).push(r.name.slice(6));
      }
    return { ...extra?.[i], changed_state_variables: changed };
  });
}
export async function packet(e: Evidence) {
  const all = findings(e),
    a = e.analysis;
  if (
    a.evidence_hashes.length !== all.length ||
    a.impacts.length !== all.length
  )
    throw new Error("발견 항목과 근거 배열이 대응하지 않습니다.");
  const candidate = await subject(e.input.source, e.candidate);
  const reference =
    e.input.reference == null
      ? null
      : await subject(e.input.reference, e.reference ?? undefined);
  return {
    format: "rulebreak.analysis-result.v1",
    ...(e.producer_commit ? { producer_commit: e.producer_commit } : {}),
    input: e.input,
    candidate,
    reference,
    analysis: { ...a, findings: all },
    finding_details: all.map((w, i) => ({
      finding_id: detailFor(e, i)?.finding_id ?? "F-" + (i + 1),
      violation_step: detailFor(e, i)?.violation_step,
      evidence_sha256: a.evidence_hashes[i],
      candidate_steps: frameDetails(
        w.moves,
        w.trace,
        stepsFor(e, i, "candidate"),
      ),
      ...(reference
        ? {
            reference_steps: frameDetails(
              w.reference_moves,
              w.reference_trace,
              stepsFor(e, i, "reference"),
            ),
          }
        : {}),
    })),
  };
}
