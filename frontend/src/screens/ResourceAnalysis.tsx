import { useEffect, useMemo, useRef, useState } from "react";
import { one, type Schemas } from "../api/client";
import { ErrorBox } from "../components/UI";
import { downloadText } from "../download";
import { resourceEvidenceLinks } from "./resourceEvidence";

type Report = Schemas["ResourceReport"];

function formula(weights: Record<string, number>) {
  return Object.entries(weights)
    .map(([f, w]) => (w === 1 ? f : `${w} × ${f}`))
    .join(" + ");
}

function markdown(report: Report) {
  const lines = [
    "# 자원 보존량 검사",
    report.candidate_hash,
    report.reason,
    ...report.limits,
  ];
  for (const relation of report.relations) {
    lines.push(
      "## " + formula(relation.weights),
      "도달한 보존 행동 · " + relation.reached_preserving.join(", "),
    );
  }
  for (const warning of report.warnings) {
    lines.push(
      "### 잠재 위험 · " +
        formula(report.relations[warning.relation]?.weights ?? {}),
      "행동 · " + warning.witness.moves?.at(-1)?.action,
      "위반량 · " + warning.difference,
      "전후 · " +
        JSON.stringify(warning.before) +
        " → " +
        JSON.stringify(warning.after),
      "수순 · " + JSON.stringify(warning.witness.moves),
      "원인 후보 · " +
        warning.cause_candidates.map((c) => c.path.join(".")).join(", "),
    );
  }
  for (const pending of report.pending_replays ?? []) {
    lines.push(
      "### 재생 대기 · " + pending.witness.property_id,
      "수순 · " + JSON.stringify(pending.witness.moves),
    );
  }
  return lines.join("\n\n") + "\n";
}

export function ResourceAnalysis({
  source,
  bounds,
  ready,
  analysis,
}: {
  source: string;
  bounds: Schemas["SemanticBounds"];
  ready: boolean;
  analysis?: Schemas["SemanticReport"];
}) {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState<unknown>();
  const [busy, setBusy] = useState(false);
  const [matched, setMatched] = useState<Record<string, boolean>>({});
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  const links = useMemo(
    () =>
      report
        ? resourceEvidenceLinks(report, analysis)
        : new Map<number, string>(),
    [report, analysis],
  );
  async function run() {
    const ctl = new AbortController();
    active.current?.abort();
    active.current = ctl;
    setBusy(true);
    setError(undefined);
    setReport(undefined);
    setMatched({});
    try {
      const value = await one(
        "ResourceReport",
        "/semantic/resources",
        { source, bounds },
        ctl.signal,
      );
      if (!ctl.signal.aborted) setReport(value);
    } catch (e) {
      if (!ctl.signal.aborted) setError(e);
    } finally {
      if (!ctl.signal.aborted) setBusy(false);
    }
  }
  async function replay(witness: Schemas["SemanticWitness-Output"]) {
    if (!report?.replay_request) return;
    const ctl = active.current;
    setError(undefined);
    try {
      const value = await one(
        "SemanticReplay",
        "/semantic/replay",
        {
          source,
          contract: report.replay_request,
          candidate_hash: report.candidate_hash,
          witness,
        },
        ctl?.signal,
      );
      if (!ctl?.signal.aborted)
        setMatched((old) => ({ ...old, [witness.property_id]: value.matched }));
    } catch (e) {
      if (!ctl?.signal.aborted) setError(e);
    }
  }
  return (
    <details className="search-settings">
      <summary>자원 보존량 추론</summary>
      <button disabled={!ready || busy} onClick={() => void run()}>
        자원 이동 검사
      </button>
      {busy && <p role="status">도달 가능한 자원 이동을 검사하고 있습니다.</p>}
      {error != null && <ErrorBox error={error} />}
      {report && (
        <section aria-label="자원 분석 결과">
          <p role="status">
            후보식 {report.relations.length}개 ·{" "}
            {links.size > 0 ? (
              <>
                추가 잠재 위험 {report.warnings.length - links.size}건 · 행동
                대칭성 위험에 연결한 자원 근거 {links.size}건
              </>
            ) : (
              <>잠재 위험 {report.warnings.length}건</>
            )}{" "}
            · 방문 상태 {report.states}개 · {report.reason}
          </p>
          {report.limits.length > 0 && (
            <p>검사 제한 · {report.limits.join(", ")}</p>
          )}
          {report.relations.map((rel, i) => (
            <p key={i}>
              <strong>{formula(rel.weights)}</strong> · 도달한 보존 행동{" "}
              {rel.reached_preserving.join(", ") || "없음"}
            </p>
          ))}
          {report.warnings.map((warn, i) => (
            <article key={warn.witness.property_id}>
              <h4>
                {links.has(i) ? "연결된 자원 근거" : "잠재 위험"} ·{" "}
                {warn.witness.moves?.at(-1)?.action}
              </h4>
              {links.has(i) && (
                <p>
                  행동 대칭성 위험 {links.get(i)} · 같은 수순에서 같은 갱신의
                  차이가 보존량 위반 전체를 설명합니다.
                </p>
              )}
              <p>
                {formula(report.relations[warn.relation]?.weights ?? {})} ·
                변화량 {warn.difference}
              </p>
              <p>
                전후 자원량 · {JSON.stringify(warn.before)} →{" "}
                {JSON.stringify(warn.after)}
              </p>
              <p>
                실행 수순 ·{" "}
                {warn.witness.moves
                  ?.map(
                    (m) =>
                      m.actor +
                      " / " +
                      m.action +
                      " " +
                      JSON.stringify(m.params),
                  )
                  .join(" → ")}
              </p>
              <p>
                원인 후보 ·{" "}
                {warn.cause_candidates.map((c) => c.path.join(".")).join(", ")}
              </p>
              <button onClick={() => void replay(warn.witness)}>
                자원 반례 재생
              </button>
              {matched[warn.witness.property_id] !== undefined && (
                <span role="status">
                  {matched[warn.witness.property_id]
                    ? "재생 일치"
                    : "재생 불일치"}
                </span>
              )}
            </article>
          ))}
          {report.pending_replays?.map((pending) => (
            <article key={pending.witness.property_id}>
              <h4>재생 대기 · {pending.witness.moves?.at(-1)?.action}</h4>
              <p>
                탐색 중 수순을 확보했고 시간 제한으로 독립 재생을 보류했습니다.
              </p>
              <button onClick={() => void replay(pending.witness)}>
                보류 수순 재생
              </button>
              {matched[pending.witness.property_id] !== undefined && (
                <span role="status">
                  {matched[pending.witness.property_id]
                    ? "재생 일치"
                    : "재생 불일치"}
                </span>
              )}
            </article>
          ))}
          <button
            onClick={() =>
              downloadText(
                "resource-analysis.json",
                JSON.stringify(report, null, 2),
                "application/json",
              )
            }
          >
            자원 분석 JSON
          </button>
          <button
            onClick={() =>
              downloadText(
                "resource-analysis.md",
                markdown(report),
                "text/markdown",
              )
            }
          >
            자원 분석 Markdown
          </button>
        </section>
      )}
    </details>
  );
}
