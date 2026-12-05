import { useEffect, useRef, useState } from "react";
import { one, type Schemas } from "../api/client";
import { ErrorBox } from "../components/UI";
import { downloadText } from "../download";

const states: Record<string, string> = {
  reachable: "도달 확인",
  unreachable: "완전 탐색에서 도달 불가",
  unobserved: "탐색 범위에서 미관측",
  unanalysable: "판정 불가",
};

export function LivenessAnalysis({ body }: { body: Schemas["SemanticInput"] }) {
  const [report, setReport] = useState<Schemas["LivenessReport"]>();
  const [error, setError] = useState<unknown>();
  const [busy, setBusy] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  async function run() {
    const ctl = new AbortController();
    active.current = ctl;
    setBusy(true);
    setError(undefined);
    setReport(undefined);
    try {
      const result = await one(
        "LivenessReport",
        "/semantic/liveness",
        body,
        ctl.signal,
      );
      if (!ctl.signal.aborted) setReport(result);
    } catch (cause) {
      if (!ctl.signal.aborted) setError(cause);
    } finally {
      if (!ctl.signal.aborted) setBusy(false);
    }
  }
  return (
    <details className="search-settings">
      <summary>도달 가능성과 종료 경로</summary>
      <button onClick={() => void run()} disabled={busy}>
        상태 그래프 검사
      </button>
      {busy && <p role="status">도달 가능한 전이를 검사하고 있습니다.</p>}
      {error != null && <ErrorBox error={error} />}
      {report && (
        <section aria-label="상태 그래프 결과">
          <p role="status">
            {report.graph_complete === true ? "완전 탐색" : "불완전 탐색"} ·{" "}
            {report.expanded}/{report.states}개 상태 확장 · {report.reason} ·{" "}
            {report.analysis_status}
          </p>
          {report.ending && <p>정상 종료 · {states[report.ending.status]}</p>}
          {report.cannot_finish && (
            <p>종료 경로 부재가 증명된 상태 {report.cannot_finish.length}개</p>
          )}
          {Object.entries(report.actions ?? {}).map(([name, fact]) => (
            <div key={name}>
              <strong>{name}</strong> · {states[fact.status]}
              {fact.cause_candidates && (
                <p>
                  원인 후보 ·{" "}
                  {fact.cause_candidates
                    .map((path) => path.join("."))
                    .join(", ")}
                </p>
              )}
            </div>
          ))}
          {report.risks?.map((risk) => (
            <p key={String(risk.action)}>
              잠재 위험 · {String(risk.action)} · 같은 행동 가족에서 유일하게
              실행 기회가 없습니다.
            </p>
          ))}
          <button
            onClick={() =>
              downloadText(
                "liveness.json",
                JSON.stringify(report, null, 2),
                "application/json",
              )
            }
          >
            그래프 증거 내보내기
          </button>
        </section>
      )}
    </details>
  );
}
