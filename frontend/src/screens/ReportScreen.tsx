import { useEffect, useState } from "react";
import { one, type Schemas } from "../api/client";
import {
  Badge,
  Empty,
  ErrorBox,
  formatDate,
  Inspector,
  Intro,
  Metric,
  Panel,
} from "../components/UI";
import type { ScreenProps } from "../workspace";
import "./report.css";

const operation: Record<string, string> = {
  hunt: "보상 차이 탐색",
  patch: "과거 수정 탐색 기록",
  verify: "과거 검증 기록",
};

function SummaryView({ data }: { data: Schemas["Summary"] }) {
  const metrics = [
    ["방문 상태", data.visited],
    ["비교 가능한 기여 조합", data.comparable],
    ["발견된 경로 쌍", data.pair_count],
    [
      "범위 내 최대 격차",
      data.max_gap == null ? undefined : String(data.max_gap) + "점",
    ],
    ["불변식 위반", data.violation_count],
  ] as const;
  return (
    <>
      <dl className="report-metrics">
        {metrics
          .filter(([, v]) => v != null)
          .map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
      </dl>
      {!!data.witnesses?.length && (
        <div className="report-scroll">
          <table>
            <caption>동일 기여 경로</caption>
            <thead>
              <tr>
                <th>행위자</th>
                <th>기여</th>
                <th>정상 보상</th>
                <th>대안 보상</th>
                <th>차이</th>
              </tr>
            </thead>
            <tbody>
              {data.witnesses.map((w, i) => (
                <tr key={i}>
                  <td>{w.actor}</td>
                  <td>
                    {Object.entries(w.contribution)
                      .map(([k, v]) => k + " " + v)
                      .join(", ")}
                  </td>
                  <td>{w.normal_reward}</td>
                  <td>{w.alternative_reward}</td>
                  <td>+{w.gap}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {!!data.reasons?.length && (
        <p className="inset">{data.reasons.join(" · ")}</p>
      )}
    </>
  );
}

export default function ReportScreen({
  runs,
  project,
  revision,
  navigate,
}: ScreenProps) {
  const [choice, setChoice] = useState(
    () => new URLSearchParams(location.hash.split("?")[1]).get("run") ?? "",
  );
  const [record, setRecord] = useState<Schemas["RunReport"] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  const searches = runs.filter((run) => run.kind === "hunt");
  const archive = runs.filter((run) => run.kind !== "hunt");
  const id = runs.some((r) => r.id === choice) ? choice : searches[0]?.id;
  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    setRecord(null);
    if (id)
      one(
        "RunReport",
        `/runs/${encodeURIComponent(id)}/report`,
        undefined,
        controller.signal,
      )
        .then((r) => {
          if (!controller.signal.aborted) setRecord(r);
        })
        .catch((e) => {
          if (!controller.signal.aborted) setError(e);
        });
    return () => controller.abort();
  }, [id, project.id, attempt]);
  const data = record?.run_id === id ? record : null;
  const download = id
    ? `/api/v1/runs/${encodeURIComponent(id)}/report?format=`
    : "";
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="실행 기록"
          title="Report"
          description="저장된 분석의 결과와 검증 범위를 확인하고 내보냅니다."
          actions={
            data && (
              <div className="report-actions">
                <a className="btn" href={download + "json"} download>
                  JSON 다운로드
                </a>
                <a className="btn primary" href={download + "md"} download>
                  Markdown 다운로드
                </a>
              </div>
            )
          }
        />
        {searches.length > 0 && (
          <label className="field report-selector">
            보고서 실행 선택
            <select
              value={searches.some((r) => r.id === id) ? id : ""}
              onChange={(e) => setChoice(e.target.value)}
            >
              <option disabled value="">
                탐색 실행 선택
              </option>
              {searches.map((r) => (
                <option key={r.id} value={r.id}>
                  {operation[r.kind] ?? r.kind} · {r.status} ·{" "}
                  {formatDate(r.created_at)} · {r.id.slice(0, 8)}
                </option>
              ))}
            </select>
          </label>
        )}
        {archive.length > 0 && (
          <details className="panel report-related">
            <summary>이전 제품 버전에서 저장한 기록 {archive.length}개</summary>
            {archive.map((run) => (
              <button key={run.id} onClick={() => setChoice(run.id)}>
                {operation[run.kind] ?? run.kind} · {formatDate(run.created_at)}{" "}
                · {run.id.slice(0, 8)}
              </button>
            ))}
          </details>
        )}
        {error != null && (
          <>
            <ErrorBox error={error} />
            <button className="btn" onClick={() => setAttempt((n) => n + 1)}>
              다시 불러오기
            </button>
          </>
        )}
        {!id ? (
          <Panel title="분석 보고서">
            <Empty
              title={
                archive.length
                  ? "현재 제품에서 실행한 탐색이 없습니다"
                  : "저장된 실행이 없습니다"
              }
            >
              <button className="btn" onClick={() => navigate("hunter")}>
                탐색 열기
              </button>
            </Empty>
          </Panel>
        ) : !data && error == null ? (
          <p role="status">보고서를 불러오는 중입니다.</p>
        ) : null}
        {data && (
          <>
            <Panel
              title={operation[data.operation] ?? data.operation}
              trail={
                <Badge tone={data.status === "COMPLETE" ? "cyan" : "warn"}>
                  {data.status}
                </Badge>
              }
            >
              {data.cutoff && (
                <p className="inset">중단 사유 · {data.cutoff}</p>
              )}
              {data.operation === "hunt" ? (
                <SummaryView data={data.summary} />
              ) : (
                <details className="report-related">
                  <summary>저장 당시 분석 결과</summary>
                  <pre className="report-scroll">
                    {JSON.stringify(data.summary, null, 2)}
                  </pre>
                </details>
              )}
              {!data.result_hash && (
                <p className="inset">
                  확정된 분석 결과를 기다리는 중이거나 실행이 종료되었습니다.
                  상태를 확인하세요.
                </p>
              )}
            </Panel>
            {data.related
              .filter((r) => r.operation === "hunt")
              .map((r) => (
                <details className="panel report-related" key={r.run_id}>
                  <summary>
                    연결된 {operation[r.operation] ?? r.operation} · {r.status}
                  </summary>
                  <SummaryView data={r.summary} />
                </details>
              ))}
            <Panel title="해석 범위">
              <ul className="report-notes">
                {data.limitations.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </Panel>
          </>
        )}
      </main>
      <Inspector>
        <h3>실행 근거</h3>
        <Metric name="프로젝트" value={project.name} />
        {data && (
          <>
            <Metric
              name="규칙 버전"
              value={
                data.revision_id === revision.id ? "현재 버전" : "이전 버전"
              }
            />
            <Metric name="엔진" value={data.engine_version} />
            <Metric name="Seed" value={data.seed} />
            <Metric name="탐색 깊이" value={data.bounds.depth} />
            <Metric name="상태 한도" value={data.bounds.max_states} />
            <Metric
              name="탐색 시간 한도"
              value={data.bounds.timeout_s + "초"}
            />
            <Metric
              name="실제 실행 시간"
              value={
                data.runtime_ms == null ? "미확정" : data.runtime_ms + " ms"
              }
            />
            <h3>규칙 SHA-256</h3>
            <code className="report-hash">{data.revision_hash}</code>
            <h3>결과 SHA-256</h3>
            <code className="report-hash">{data.result_hash ?? "미확정"}</code>
          </>
        )}
      </Inspector>
    </div>
  );
}
