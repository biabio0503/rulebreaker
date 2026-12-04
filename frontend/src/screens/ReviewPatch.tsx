import { useState } from "react";
import { ParetoPlot } from "./ReviewPlot";
import { ApiError } from "../api/transport";
import { api, decode, type Job, type Schemas } from "../api/client";
import { isRunning } from "../api/hunt";
import { reviewApi } from "../api/review";
import { Badge, Empty, Metric, Panel, formatDate } from "../components/UI";
import type { ScreenProps } from "../workspace";
import {
  Problem,
  Shell,
  Sources,
  Status,
  Value,
  short,
  useAction,
  useReviewJob,
} from "./ReviewCommon";

const reasons: Record<string, string> = {
  COMPLETE_WITHIN_BOUNDS: "지정한 탐색 범위 안에서 검증을 통과했습니다.",
  GOLDEN_MISMATCH: "보호한 정상 시나리오의 기대값과 실행 결과가 다릅니다.",
  PREVIOUS_WITNESS_FAILED:
    "이전 경로의 격차가 남았거나 정상 경로가 거부됐습니다.",
  FRESH_GAP: "새 탐색에서 같은 기여의 보상 격차가 발견됐습니다.",
  INVARIANT_VIOLATION: "새 탐색에서 불변식을 위반했습니다.",
  INSUFFICIENT_BASELINE_COVERAGE:
    "일부 조건에 비교 가능한 정상 기준이 없습니다.",
  OLD_WITNESS_INCOMPARABLE:
    "수정 후 이전 반례와 같은 조건을 비교할 수 없습니다.",
  INCOMPLETE_SEARCH: "재탐색을 끝내지 못했습니다.",
  STATE_LIMIT: "상태 수 한도에 도달했습니다.",
  TIMEOUT: "탐색 시간 한도에 도달했습니다.",
  CANCELLED: "검증이 취소됐습니다.",
  PREDICATE_ERROR: "판정 조건을 평가할 수 없습니다.",
  ALTERNATIVE_BLOCKED: "대안 행동이 거부됐습니다.",
  GAP_ELIMINATED: "보상 격차가 해소됐습니다.",
  GAP_REMAINS: "보상 격차가 남았습니다.",
  NORMAL_PATH_REJECTED: "정상 경로가 거부됐습니다.",
  NO_LONGER_COMPARABLE: "같은 기여 조건을 확인할 수 없습니다.",
};
const oldPairLabels: Record<string, string> = {
  GAP_ELIMINATED: "격차 해소",
  ALTERNATIVE_BLOCKED: "행동 차단",
  GAP_REMAINS: "격차 남음",
  NORMAL_PATH_REJECTED: "정상 경로 거부",
  NO_LONGER_COMPARABLE: "비교 불가",
  PREDICATE_ERROR: "판정 불가",
};
function evidence<K extends "PatchEvidence" | "VerificationEvidence">(
  job: Job | null,
  key: K,
): { data?: Schemas[K]; error?: unknown } {
  try {
    return job?.result ? { data: decode(key, job.result) } : {};
  } catch (error) {
    return { error };
  }
}
function Outcomes({ rows }: { rows: Schemas["GoldenEvidence"][] }) {
  return (
    <div className="review-checks">
      {rows.map((g) => (
        <details key={g.id}>
          <summary>
            <Status value={g.passed ? "PASS" : "FAIL"} />
            <strong>{g.id}</strong>
            <span>보상 차이 {g.reward_loss}점</span>
          </summary>
          <div className="review-columns">
            {[
              ["기대 결과", g.expected],
              ["실행 결과", g.actual],
            ].map(([title, value]) => (
              <div key={String(title)}>
                <b>{String(title)}</b>
                <pre>{JSON.stringify(value, null, 2)}</pre>
              </div>
            ))}
          </div>
        </details>
      ))}
    </div>
  );
}

export function PatchScreen(props: ScreenProps) {
  const { revision, selection, setSelection, navigate, runs, refreshRuns } =
    props;
  const task = useReviewJob(props, "patch"),
    action = useAction();
  const [hash, choose] = useState(""),
    [wanted, setWanted] = useState(""),
    [budget, setBudget] = useState(4),
    [cap, setCap] = useState(200);
  const hunts = runs.filter(
    (r) =>
      r.revision_id === revision.id &&
      r.kind === "hunt" &&
      r.status === "COMPLETE",
  );
  const activeHunt =
    selection.hunt?.revision_id === revision.id &&
    selection.hunt.status === "COMPLETE"
      ? selection.hunt.id
      : "";
  const huntId = wanted || activeHunt || hunts[0]?.id || "";
  const decoded = evidence(task.job, "PatchEvidence"),
    result = decoded.data;
  const chosen =
    result?.candidates.find((c) => c.sha256 === hash) ??
    result?.candidates.find((c) => result.frontier.includes(c.sha256)) ??
    result?.candidates[0];
  const gen = async () => {
    if (!huntId) return;
    const job = await reviewApi.patch({
      revision_id: revision.id,
      hunt_id: huntId,
      max_candidates: cap,
      edit_budget: budget,
    });
    choose("");
    task.save(job);
    await refreshRuns();
  };
  const verify = async () => {
    if (!chosen || !task.job) return;
    const job = await reviewApi.verify({
      revision_id: revision.id,
      patch_run_id: task.job.id,
      candidate_hash: chosen.sha256,
    });
    setSelection((s) => ({ ...s, verification: job }));
    navigate("verify");
    await refreshRuns();
  };
  const pending = action.busy || isRunning(task.job);
  return (
    <Shell
      title="Patch Lab"
      icon="REPAIR / PATCH LAB"
      description="같은 탐색 범위에서 각 수정안의 잔여 격차와 정상 행동 손실을 비교합니다."
      rail={
        <>
          <h3>기준 규칙</h3>
          <div className="rail-value">{revision.ast.id}</div>
          <Metric name="버전 해시" value={short(revision.sha256)} />
          <Metric name="보호 시나리오" value={revision.goldens.length} />
          {result && (
            <>
              <h3>후보 탐색</h3>
              <Metric name="기준 실행" value={short(result.hunt_id)} />
              <Metric name="깊이 한도" value={result.bounds.depth} />
              <Metric name="후보 수" value={result.candidates.length} />
              <Metric name="Pareto 후보" value={result.frontier.length} />
              <Status value={result.status} />
              {result.cutoff && <p>{result.cutoff}</p>}
            </>
          )}
          {chosen && (
            <>
              <h3>선택한 후보</h3>
              <p className="hash-wrap">{chosen.sha256}</p>
              <Metric
                name="기존 반례 차단"
                value={chosen.old_witnesses_blocked ?? "미확인"}
              />
              <Metric name="새 경로 쌍" value={chosen.new_pairs} />
              <Metric name="비교 가능한 조건" value={chosen.comparable} />
              {chosen.new_violations.length > 0 && (
                <p className="error-box">{chosen.new_violations.join(", ")}</p>
              )}
            </>
          )}
        </>
      }
    >
      <Problem
        error={action.error ?? task.error ?? decoded.error}
        retry={task.error ? task.retry : undefined}
      />
      <Panel
        title="후보 생성"
        trail={task.job && <Status value={task.job.status} />}
      >
        <form
          className="inset"
          onSubmit={(e) => {
            e.preventDefault();
            void action.act(gen);
          }}
        >
          <div className="review-controls">
            <label className="field">
              기준 탐색
              <select
                value={huntId}
                onChange={(e) => setWanted(e.target.value)}
                disabled={!hunts.length}
              >
                <option value="" disabled>
                  완료된 탐색이 필요합니다
                </option>
                {hunts.map((h) => (
                  <option key={h.id} value={h.id}>
                    {formatDate(h.created_at)} · {short(h.id)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              편집 비용 한도
              <input
                type="number"
                min={1}
                max={32}
                required
                value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
              />
            </label>
            <label className="field">
              후보 한도
              <input
                type="number"
                min={1}
                max={200}
                required
                value={cap}
                onChange={(e) => setCap(Number(e.target.value))}
              />
            </label>
          </div>
          <div className="action-row">
            <button className="primary" disabled={!huntId || pending}>
              후보 생성
            </button>
            {!huntId && (
              <button type="button" onClick={() => navigate("hunter")}>
                탐색 열기
              </button>
            )}
            {isRunning(task.job) && task.job && (
              <button
                type="button"
                onClick={() =>
                  void action.act(async () =>
                    task.save(await api.cancel(task.job!.id)),
                  )
                }
              >
                생성 취소
              </button>
            )}
          </div>
        </form>
      </Panel>
      <Panel
        title="Pareto 후보 비교"
        trail={
          result && (
            <Badge tone="cyan">{result.frontier.length}개 비지배 후보</Badge>
          )
        }
      >
        {result?.candidates.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>후보</th>
                  <th>잔여 최대 격차</th>
                  <th>정상 실패</th>
                  <th>보상 손실</th>
                  <th>편집 비용</th>
                  <th>분류</th>
                </tr>
              </thead>
              <tbody>
                {result.candidates.map((c, i) => (
                  <tr
                    key={c.sha256}
                    className={c === chosen ? "review-selected" : ""}
                  >
                    <td>
                      <button
                        aria-pressed={c === chosen}
                        aria-label={`후보 ${i + 1} 선택`}
                        onClick={() => choose(c.sha256)}
                      >
                        후보 {i + 1}
                      </button>
                    </td>
                    <td>
                      {c.residual_gap === null
                        ? "미확인"
                        : c.residual_gap + "점"}
                    </td>
                    <td>
                      {c.failed_goldens} / {c.golden_results.length}
                    </td>
                    <td>{c.reward_loss}점</td>
                    <td>{c.edit_cost}</td>
                    <td>
                      <Badge
                        tone={
                          result.frontier.includes(c.sha256)
                            ? "cyan"
                            : "neutral"
                        }
                      >
                        {result.frontier.includes(c.sha256)
                          ? "Pareto"
                          : !c.eligible
                            ? "제외"
                            : result.status === "COMPLETE"
                              ? "비교 후보"
                              : "부분 결과"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty
            title={
              isRunning(task.job)
                ? "후보를 평가하는 중입니다."
                : result
                  ? "생성된 후보가 없습니다."
                  : "아직 생성된 후보가 없습니다."
            }
          >
            {result?.cutoff || "기준 탐색을 선택해 허용된 수정안을 평가하세요."}
          </Empty>
        )}
        {result && (
          <ParetoPlot
            rows={result.candidates}
            frontier={result.frontier}
            chosen={chosen?.sha256}
            select={choose}
          />
        )}
        {result?.status === "PARTIAL" && (
          <p className="review-notice">
            탐색이 중단되어 Pareto 후보를 확정할 수 없습니다. {result.cutoff}
          </p>
        )}
        {!!result?.rejected.length && (
          <details className="source-compare">
            <summary>적용할 수 없는 수정안 {result.rejected.length}개</summary>
            {result.rejected.map((r, i) => (
              <p key={i}>{r.reason}</p>
            ))}
          </details>
        )}
      </Panel>
      {chosen && (
        <>
          <Panel
            title="규칙 변경 내역"
            trail={<span className="count">{chosen.edits.length}개 변경</span>}
          >
            <div className="inset">
              {chosen.edits.map((e) => (
                <div key={e.path.join(".")} className="rule-edit">
                  <code>{e.path.join(".")}</code>
                  <div className="review-columns">
                    <div className="diff-minus">
                      <small>원본</small>
                      <Value value={e.before} />
                    </div>
                    <div className="diff-plus">
                      <small>수정안</small>
                      <Value value={e.after} />
                    </div>
                  </div>
                </div>
              ))}
              <Sources
                left={revision.source}
                right={chosen.source}
                leftTitle="기준 YAML"
                rightTitle="후보 YAML"
              />
              <div className="action-row">
                <button
                  className="primary"
                  disabled={pending || !result || result.status !== "COMPLETE"}
                  onClick={() => void action.act(verify)}
                >
                  선택한 후보 검증
                </button>
              </div>
            </div>
          </Panel>
          <Panel title="정상 시나리오 영향">
            <Outcomes rows={chosen.golden_results} />
          </Panel>
        </>
      )}
    </Shell>
  );
}

export function VerificationScreen(props: ScreenProps) {
  const { revision, onSave, navigate } = props;
  const task = useReviewJob(props, "verification"),
    action = useAction();
  const decoded = evidence(task.job, "VerificationEvidence"),
    data = decoded.data;
  const bound = data?.bounds;
  const pass =
    data?.verdict === "PASS" &&
    data.revision_hash === revision.sha256 &&
    task.job?.revision_id === revision.id &&
    task.job.status === "COMPLETE";
  const apply = async () => {
    if (
      !pass ||
      !data ||
      !task.job ||
      !window.confirm("검증한 후보를 새 버전으로 적용할까요?")
    )
      return;
    onSave(
      await reviewApi.apply(data.candidate_hash, revision.id, task.job.id),
    );
    navigate("history");
  };
  return (
    <Shell
      title="Verification"
      icon="REPAIR / VERIFICATION"
      description="고정된 정상 기대값, 이전 반례, 패치 후 새 탐색 결과를 함께 확인합니다."
      rail={
        <>
          <h3>검증 범위</h3>
          <Metric name="기준 버전" value={short(revision.sha256)} />
          {bound && (
            <>
              <Metric name="최대 깊이" value={bound.depth} />
              <Metric
                name="상태 한도"
                value={bound.max_states.toLocaleString()}
              />
              <Metric name="시간 한도" value={bound.timeout_s + "초"} />
              <h3>증거 이력</h3>
              <Metric name="기준 탐색" value={short(data?.hunt_id)} />
              <Metric name="후보 실행" value={short(data?.patch_run_id)} />
              <Metric name="검증 실행" value={short(task.job?.id)} />
            </>
          )}
        </>
      }
    >
      <Problem
        error={action.error ?? task.error ?? decoded.error}
        retry={task.error ? task.retry : undefined}
      />
      {action.error instanceof ApiError && action.error.status === 409 && (
        <button
          onClick={() =>
            void action.act(async () => {
              const project = await api.project(props.project.id);
              if (project.head_id) {
                onSave(await api.revision(project.head_id));
                navigate("history");
              }
            })
          }
        >
          현재 버전 불러오기
        </button>
      )}
      {!!task.jobs.length && (
        <label className="field run-selector">
          검증 실행 선택
          <select
            value={task.job?.id ?? ""}
            onChange={(e) =>
              void action.act(async () =>
                task.save(await api.job(e.target.value)),
              )
            }
          >
            {task.jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {formatDate(j.created_at)} · {short(j.id)} · {j.status}
              </option>
            ))}
          </select>
        </label>
      )}
      {data ? (
        <>
          <Panel
            title={`검증 결과 · ${data.verdict}`}
            trail={<span className="count">깊이 {data.bounds.depth}</span>}
          >
            <div className="inset">
              <details className="candidate-id">
                <summary>
                  후보 SHA-256 · <code>{short(data.candidate_hash)}…</code>
                </summary>
                <code className="hash-wrap">{data.candidate_hash}</code>
              </details>
              {data.reasons.length > 0 && (
                <ul>
                  {data.reasons.map((r) => (
                    <li key={r} title={r}>
                      {reasons[r] ?? r}
                    </li>
                  ))}
                </ul>
              )}
              <div className="action-row">
                <button
                  className="primary"
                  disabled={!pass || action.busy}
                  onClick={() => void action.act(apply)}
                >
                  검증한 패치 적용
                </button>
                <button onClick={() => navigate("patch")}>
                  후보 비교로 돌아가기
                </button>
              </div>
            </div>
          </Panel>
          <Panel
            title="패치 후 재탐색"
            trail={data.fresh && <Status value={data.fresh.status} />}
          >
            {data.fresh ? (
              <div className="review-stats">
                <Metric name="방문 상태" value={data.fresh.visited} />
                <Metric name="비교 조건" value={data.fresh.comparable} />
                <Metric name="남은 반례 쌍" value={data.fresh.pairs.length} />
                <Metric
                  name="불변식 위반"
                  value={data.fresh.violations.length}
                />
                {data.fresh.cutoff && <p>{data.fresh.cutoff}</p>}
              </div>
            ) : (
              <Empty title="완료된 재탐색이 없습니다." />
            )}
          </Panel>
          <Panel title="정상 시나리오 회귀">
            <Outcomes rows={data.goldens} />
          </Panel>
          <Panel title="이전 반례 재현">
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>경로 쌍</th>
                    <th>재현 결과</th>
                    <th>잔여 격차</th>
                    <th>근거</th>
                  </tr>
                </thead>
                <tbody>
                  {data.old_pairs.map((p) => (
                    <tr key={p.index}>
                      <td>#{p.index + 1}</td>
                      <td>{oldPairLabels[p.reason] ?? "판정 미확인"}</td>
                      <td>{p.gap ?? "—"}</td>
                      <td title={p.reason}>{reasons[p.reason] ?? p.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      ) : (
        <Panel title="검증 실행">
          <div className="inset">
            {task.job && <Status value={task.job.status} />}
            <Empty
              title={
                isRunning(task.job)
                  ? "검증을 실행하는 중입니다."
                  : "이 버전의 검증 결과가 없습니다."
              }
            />
            {isRunning(task.job) && task.job ? (
              <button
                onClick={() =>
                  void action.act(async () =>
                    task.save(await api.cancel(task.job!.id)),
                  )
                }
              >
                검증 취소
              </button>
            ) : (
              <button onClick={() => navigate("patch")}>패치 후보 열기</button>
            )}
          </div>
        </Panel>
      )}
    </Shell>
  );
}
