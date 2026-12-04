import { useEffect, useMemo, useState } from "react";
import { api, one, type Job } from "../api/client";
import { isRunning, readHunt } from "../api/hunt";
import { FindingReplay } from "../components/FindingReplay";
import { ledger } from "../components/Trace";
import {
  Badge,
  Empty,
  ErrorBox,
  Icon,
  Inspector,
  Intro,
  Metric,
  Panel,
  formatDate,
} from "../components/UI";
import type { ScreenProps } from "../workspace";

export default function Hunter({
  revision,
  project,
  selection,
  setSelection,
  runs,
  navigate,
  refreshRuns,
}: ScreenProps) {
  const [depth, setDepth] = useState(8),
    [states, setStates] = useState(50000),
    [seconds, setSeconds] = useState(10),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(null);
  const job = selection.hunt;
  const result = useMemo(() => {
    try {
      return { data: readHunt(job), error: null };
    } catch (e) {
      return { data: null, error: e };
    }
  }, [job]);
  const data = result.data,
    active = isRunning(job);
  const setHunt = (next: Job) =>
    setSelection((s) =>
      s.hunt?.id === next.id
        ? { ...s, hunt: next }
        : { ...s, hunt: next, pairIndex: 0 },
    );
  useEffect(() => {
    if (!active || !job) return;
    const ctl = new AbortController();
    let timer = 0;
    const poll = async () => {
      try {
        const next = await api.job(job.id, ctl.signal);
        if (!ctl.signal.aborted) {
          setHunt(next);
          if (isRunning(next))
            timer = window.setTimeout(() => void poll(), 240);
          else await refreshRuns();
        }
      } catch (e) {
        if (!ctl.signal.aborted) setError(e);
      }
    };
    timer = window.setTimeout(() => void poll(), 180);
    return () => {
      ctl.abort();
      window.clearTimeout(timer);
    };
  }, [active, job?.id]);
  const command = async (fn: () => Promise<Job>) => {
    setBusy(true);
    setError(null);
    try {
      setHunt(await fn());
      await refreshRuns();
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };
  const choose = (i: number) => {
    setSelection((s) => ({ ...s, pairIndex: i }));
    navigate("replay");
  };
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="ANALYSIS / BOUNDED SEARCH"
          title="Exploit Hunter"
          actions={
            job?.result && (
              <a
                className="btn"
                href={`#/${project.id}/report?run=${encodeURIComponent(job.id)}`}
              >
                이 실행의 보고서
              </a>
            )
          }
          description="같은 기여와 최종 조건을 가진 두 경로의 최고 보상을 비교합니다."
        />
        <Panel title="탐색 범위">
          <form
            className="inset"
            onSubmit={(e) => {
              e.preventDefault();
              void command(() =>
                one("Job", "/runs/hunt", {
                  revision_id: revision.id,
                  bounds: { depth, max_states: states, timeout_s: seconds },
                }),
              );
            }}
          >
            <div className="form-row">
              {[
                {
                  name: "최대 깊이",
                  value: depth,
                  min: 0,
                  max: 16,
                  update: setDepth,
                },
                {
                  name: "상태 한도",
                  value: states,
                  min: 1,
                  max: 200000,
                  update: setStates,
                },
                {
                  name: "시간 한도 (초)",
                  value: seconds,
                  min: 0.01,
                  max: 60,
                  update: setSeconds,
                },
              ].map((x) => (
                <label className="field" key={x.name}>
                  {x.name}
                  <input
                    type="number"
                    min={x.min}
                    max={x.max}
                    step={x.min === 0.01 ? 0.01 : 1}
                    value={x.value}
                    onChange={(e) => x.update(Number(e.target.value))}
                    required
                  />
                </label>
              ))}
            </div>
            <div className="action-row">
              <button className="primary" disabled={busy || active}>
                <Icon name="hunter" size={15} />
                탐색 시작
              </button>
              {active && job && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void command(() => api.cancel(job.id))}
                >
                  탐색 취소
                </button>
              )}
              {job && (
                <Badge tone={job.status === "COMPLETE" ? "good" : "warn"}>
                  {job.status}
                </Badge>
              )}
            </div>
          </form>
        </Panel>
        {error != null && <ErrorBox error={error} />}
        {result.error != null && <ErrorBox error={result.error} />}
        <Panel
          title="동일 기여 경로"
          trail={data && <span className="count">{data.pairs.length}</span>}
        >
          {data?.pairs.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>참여자 · 기여</th>
                    <th>정상 보상</th>
                    <th>대안 보상</th>
                    <th>격차</th>
                    <th>재현</th>
                  </tr>
                </thead>
                <tbody>
                  {data.pairs.map((p, i) => (
                    <tr key={i}>
                      <td>
                        <strong>{p.actor}</strong>
                        <small>
                          {ledger(p.signature.contribution[p.actor] || {})}
                        </small>
                      </td>
                      <td>{p.normal_reward}</td>
                      <td>{p.alternative_reward}</td>
                      <td className="gap">+{p.gap}</td>
                      <td>
                        <button
                          aria-label={i + 1 + "번 경로 재현"}
                          onClick={() => choose(i)}
                        >
                          재현
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty
              title={
                active
                  ? "탐색 중…"
                  : job?.status === "CANCELLED"
                    ? "탐색이 취소되었습니다"
                    : job?.status === "FAILED"
                      ? "탐색을 완료하지 못했습니다"
                      : data
                        ? "이 범위에서 양의 보상 격차가 발견되지 않았습니다"
                        : "실행된 탐색이 없습니다"
              }
            >
              {data?.status === "PARTIAL"
                ? "예산 한도로 일부 경로만 조사했습니다."
                : job?.cutoff ||
                  "깊이와 예산은 오른쪽 검사기에서 확인할 수 있습니다."}
            </Empty>
          )}
        </Panel>
        {data && (
          <Panel
            title="불변식 위반"
            trail={<span className="count">{data.violations.length}</span>}
          >
            {data.violations.length ? (
              data.violations.map((v) => (
                <div className="inset" key={job?.id + v.rule_id}>
                  <strong>{v.rule_id}</strong>
                  <p>
                    <code>
                      {String(
                        revision.ast.invariants?.[
                          Number(v.rule_id.split(".").at(-1))
                        ] ?? "",
                      )}
                    </code>
                  </p>
                  <p>
                    {v.moves.map((m) => m.action).join(" → ") || "초기 상태"}
                  </p>
                  <FindingReplay revisionId={revision.id} moves={v.moves} />
                </div>
              ))
            ) : (
              <p className="inset muted">
                조사한 상태에서 위반이 발견되지 않았습니다.
              </p>
            )}
          </Panel>
        )}
        {!!data?.progress_findings?.length && (
          <Panel title="게임 진행 경고">
            {data.progress_findings.map((f) => (
              <div className="inset" key={job?.id + f.kind}>
                <strong>
                  {f.kind === "deadlock" ? "교착 상태" : "탈출할 수 없는 순환"}
                </strong>
                <p>
                  {f.kind === "deadlock"
                    ? "종료 조건을 충족하지 않은 상태에서 실행 가능한 행동이 없습니다."
                    : "표시된 순환에서 가능한 모든 행동은 같은 다음 상태로 이어집니다."}
                </p>
                <p>
                  {f.moves
                    .map((m, i) => (i === f.loop_start ? "↻ " : "") + m.action)
                    .join(" → ") || "초기 상태"}
                </p>
                <code>{f.locations.join(", ")}</code>
                <FindingReplay revisionId={revision.id} moves={f.moves} />
              </div>
            ))}
          </Panel>
        )}
      </main>
      <Inspector>
        <h3>탐색 설정</h3>
        <Metric name="규칙 SHA" value={revision.sha256.slice(0, 10)} />
        <label className="field">
          저장된 탐색
          <select
            value={job?.id || ""}
            onChange={(e) =>
              e.target.value && void command(() => api.job(e.target.value))
            }
          >
            <option value="">검색 기록 선택</option>
            {runs
              .filter((r) => r.revision_id === revision.id && r.kind === "hunt")
              .map((r) => (
                <option key={r.id} value={r.id}>
                  {formatDate(r.created_at)} · {r.status}
                </option>
              ))}
          </select>
        </label>
        {job && (
          <>
            <Metric name="작업 상태" value={job.status} />
            <Metric name="중단 사유" value={job.cutoff || "없음"} />
            <Metric name="설정 깊이" value={String(job.bounds.depth)} />
            <Metric name="상태 예산" value={String(job.bounds.max_states)} />
            <Metric
              name="시간 예산"
              value={String(job.bounds.timeout_s) + "초"}
            />
          </>
        )}
        {data && (
          <>
            <hr />
            <h3>조사 범위</h3>
            <Metric name="방문 상태" value={data.visited} />
            <Metric name="도달 깊이" value={data.depth_reached} />
            <Metric name="비교 가능" value={data.comparable} />
            <Metric name="정상 기준 없음" value={data.missing_baseline} />
          </>
        )}
        <hr />
        <h3>점수 기준</h3>
        <p>
          각 기여 그룹의 대안 최고 보상에서 정상 최고 보상을 뺍니다. 양의 격차를
          우선 표시합니다.
        </p>
      </Inspector>
    </div>
  );
}
