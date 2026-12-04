import { useState } from "react";
import { one, type Schemas } from "../api/client";
import { Badge, ErrorBox } from "../components/UI";
import { StepDetail, Timeline } from "../components/Trace";
import "./board.css";

const statuses: Record<string, string> = {
  CONFIRMED: "확인된 차이",
  POTENTIAL: "검토할 진행·보상 경고",
  INCONCLUSIVE: "판단 불가",
  BOUNDED_NO_FINDING: "탐색 범위 내 미발견",
  PROVEN: "도달 가능한 전체 상태에서 일치",
  CANDIDATES: "검증을 통과한 수정 후보",
  NO_WITNESS: "수정할 반례 없음",
  NO_VERIFIED_CANDIDATE: "조건을 충족한 후보 없음",
  BUDGET_LIMIT: "후보 검사 한도 도달",
  INCOMPLETE_SEARCH: "원본 탐색 미완료",
};
const kinds: Record<string, string> = {
  invariant: "불변조건",
  permission: "행동 권한",
  transition: "행동 결과",
  terminal: "종료 조건",
  response: "기한 내 응답",
  state: "상태",
  reward: "보상",
  contribution: "기여",
  closed_cycle: "닫힌 순환",
  closed_region: "종료 경로가 없는 국면",
  deadlock: "교착 상태",
  reward_gap: "보상 차이",
};
const reasons: Record<string, string> = {
  bounded_search: "지정 범위 탐색 완료",
  depth_limit: "깊이 한도 도달",
  state_limit: "상태 한도 도달",
  reachable_counterexample: "도달 가능한 반례",
  reachable_state_space_exhausted: "도달 상태 탐색 완료",
  unexercised_property: "적용된 적 없는 조건",
  timeout: "시간 한도 도달",
  terminal_unreachable: "종료 상태로 가는 경로 없음",
  all_reachable_positions_can_finish: "모든 국면에서 종료 가능",
  replayed_initial_state: "초기 상태에서 확인",
};
type Mode = Schemas["BoardInput"]["mode"] | "finish";
type Prop = Schemas["BoardProperty"];
type Analysis = Schemas["BoardAnalysis"];
type Repairs = Schemas["BoardRepairOutput"];

function ReplayFinding({
  finding,
  onJump,
}: {
  finding: Schemas["BoardFinding"];
  onJump: (n: number) => void;
}) {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState<Schemas["StepDTO"] | null>(null);
  const observed = finding.observed ?? {};
  const labels: Record<string, string> =
    finding.kind === "response"
      ? { age: "경과한 수", within: "응답 기한", reason: "판정 사유" }
      : finding.reference_trace
        ? {
            candidate_reason: "입력 행동 판정",
            reference_reason: "기준 행동 판정",
          }
        : finding.simulation.steps.length
          ? {
              ["$step_reason" in observed ? "$step_reason" : "step_reason"]:
                "행동 판정",
            }
          : {};
  return (
    <article className="board-finding">
      <h4>
        {kinds[finding.kind] || finding.kind} · {finding.rule}
      </h4>
      {finding.expected != null && (
        <p>
          기대값 <code>{String(finding.expected)}</code> · 실제값{" "}
          <code>{String(finding.actual)}</code>
        </p>
      )}
      {Object.keys(observed).length > 0 && (
        <table aria-label="위반 시 관측값" className="board-observed">
          <caption>위반 시 관측값</caption>
          <tbody>
            {Object.entries(observed).map(([field, value]) => (
              <tr key={field}>
                <th scope="row">{labels[field] ?? field}</th>
                <td>
                  <code>{String(value)}</code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="action-row">
        {finding.locations.map((l, i) =>
          l.side === "candidate" && l.line != null ? (
            <button key={i} onClick={() => onJump(l.line!)}>
              {l.path.join(".")} · {l.line}행
            </button>
          ) : (
            <code key={i}>
              {l.side} · {l.path.join(".")}
            </code>
          ),
        )}
      </div>
      <button
        aria-expanded={open}
        onClick={() => {
          setOpen(!open);
          setStep(finding.simulation.steps.at(-1) ?? null);
        }}
      >
        반례 재생
      </button>
      {open && (
        <>
          <Timeline
            title="입력 규칙"
            trace={finding.simulation}
            onSelect={setStep}
          />
          {finding.reference_trace && (
            <Timeline
              title="비교 행동"
              trace={finding.reference_trace}
              onSelect={setStep}
            />
          )}
          {step ? (
            <StepDetail step={step} />
          ) : (
            <pre>{JSON.stringify(finding.simulation.initial, null, 2)}</pre>
          )}
        </>
      )}
    </article>
  );
}

const initialProp = (): Prop => ({
  id: "property_1",
  kind: "invariant",
  expect: "",
  when: true,
  exempt_when: false,
});
export default function BoardPanel({
  source,
  ready,
  goldens,
  onApply,
  onJump,
}: {
  source: string;
  ready: boolean;
  goldens: Schemas["Golden"][];
  onApply: (s: string) => void;
  onJump: (n: number) => void;
}) {
  const [mode, setMode] = useState<Mode>("rules"),
    [reference, setReference] = useState(""),
    [props, setProps] = useState<Prop[]>([initialProp()]),
    [depth, setDepth] = useState(8);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(null);
  const [analysis, setAnalysis] = useState<{
    key: string;
    value: Analysis;
  } | null>(null);
  const [repair, setRepair] = useState<{ key: string; value: Repairs } | null>(
    null,
  );
  const body = {
    source,
    mode,
    reference: mode === "reference" ? reference : null,
    properties: mode === "intent" ? props : [],
    bounds: { depth, states: 12000, seconds: 3 },
    goldens,
  };
  const key = JSON.stringify(body);
  const result = ready && analysis?.key === key ? analysis.value : null;
  const patches = ready && repair?.key === key ? repair.value : null;
  function change(i: number, next: Partial<Prop>) {
    setProps((old) => old.map((p, n) => (n === i ? { ...p, ...next } : p)));
  }
  async function run(repairing: boolean) {
    setBusy(true);
    setError(null);
    try {
      if (repairing) {
        setRepair({
          key,
          value: await one("BoardRepairOutput", "/board/repair", body),
        });
      } else {
        setRepair(null);
        setAnalysis({
          key,
          value:
            mode === "finish"
              ? await one("BoardAnalysis", "/board/finish", {
                  source,
                  bounds: body.bounds,
                })
              : await one("BoardAnalysis", "/board/analyze", body),
        });
      }
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="section board-panel">
      <summary>보드게임 의미 검증</summary>
      <fieldset disabled={busy}>
        <div className="board-controls">
          <label>
            분석 모드
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as Mode)}
            >
              <option value="rules">입력 규칙 단독 분석</option>
              <option value="intent">설계 의도 검증</option>
              <option value="finish">
                설계 의도 · 모든 국면에서 종료 가능
              </option>
              <option value="reference">정상 기준 비교</option>
            </select>
          </label>
          <label>
            탐색 깊이
            <input
              type="number"
              min="0"
              max="16"
              value={depth}
              onChange={(e) => setDepth(e.target.valueAsNumber)}
            />
          </label>
        </div>
        {mode === "reference" && (
          <label>
            정상 기준 YAML
            <textarea
              rows={6}
              value={reference}
              onChange={(e) => setReference(e.target.value)}
              spellCheck={false}
            />
          </label>
        )}
        {mode === "intent" && (
          <>
            <p>
              행동 결과는 이전 값과 이후 값을 <code>pre_필드명</code>,{" "}
              <code>post_필드명</code>으로 비교합니다.
            </p>
            {props.map((p, i) => (
              <div key={i} className="board-property">
                <label>
                  조건 종류
                  <select
                    value={p.kind}
                    onChange={(e) =>
                      change(i, {
                        kind: e.target.value as Prop["kind"],
                        action: null,
                        within: e.target.value === "response" ? 2 : undefined,
                        exempt_when: undefined,
                      })
                    }
                  >
                    {[
                      "invariant",
                      "permission",
                      "transition",
                      "terminal",
                      "response",
                    ].map((k) => (
                      <option key={k} value={k}>
                        {kinds[k]}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  참여자 (선택)
                  <input
                    value={p.actor ?? ""}
                    onChange={(e) =>
                      change(i, { actor: e.target.value || null })
                    }
                  />
                </label>
                {p.kind === "response" && (
                  <>
                    <label>
                      응답 기한 (허용된 수)
                      <input
                        type="number"
                        min="1"
                        max="16"
                        value={p.within ?? 2}
                        onChange={(e) =>
                          change(i, { within: e.target.valueAsNumber })
                        }
                      />
                    </label>
                    <label>
                      기한 면제 조건
                      <input
                        value={String(p.exempt_when ?? false)}
                        onChange={(e) =>
                          change(i, { exempt_when: e.target.value })
                        }
                      />
                    </label>
                  </>
                )}
                {(p.kind === "permission" ||
                  p.kind === "transition" ||
                  p.kind === "response") && (
                  <label>
                    대상 행동
                    <input
                      value={p.action ?? ""}
                      onChange={(e) =>
                        change(i, { action: e.target.value || null })
                      }
                    />
                  </label>
                )}
                <label>
                  적용 조건
                  <input
                    value={String(p.when ?? true)}
                    onChange={(e) => change(i, { when: e.target.value })}
                  />
                </label>
                <label>
                  기대 조건
                  <input
                    value={String(p.expect)}
                    onChange={(e) => change(i, { expect: e.target.value })}
                  />
                </label>
                {props.length > 1 && (
                  <button
                    onClick={() => setProps(props.filter((_, n) => i !== n))}
                  >
                    조건 삭제
                  </button>
                )}
              </div>
            ))}
            <button
              onClick={() =>
                setProps([
                  ...props,
                  {
                    ...initialProp(),
                    id:
                      "property_" +
                      (1 +
                        Math.max(
                          ...props.map((p) => Number(p.id.split("_")[1])),
                        )),
                  },
                ])
              }
            >
              검증 조건 추가
            </button>
          </>
        )}
        <button
          className="primary"
          disabled={
            !ready ||
            !Number.isInteger(depth) ||
            depth < 0 ||
            depth > 16 ||
            (mode === "reference" && !reference.trim()) ||
            (mode === "intent" && props.some((p) => p.expect === ""))
          }
          onClick={() => void run(false)}
        >
          보드게임 분석 실행
        </button>
      </fieldset>
      {busy && <p role="status">검증 중…</p>}
      {error != null && <ErrorBox error={error} />}
      {result && (
        <div aria-live="polite">
          <Badge
            tone={
              result.status === "CONFIRMED"
                ? "bad"
                : result.status === "PROVEN"
                  ? "good"
                  : "warn"
            }
          >
            {mode === "finish" && result.status === "PROVEN"
              ? "모든 도달 국면에서 종료 경로 확인"
              : statuses[result.status] || result.status}
          </Badge>
          <p>
            방문 {result.visited} · 깊이 {result.bounds.depth} ·{" "}
            {reasons[result.reason] ?? result.reason}
          </p>
          {Object.keys(result.coverage ?? {}).length > 0 && (
            <p>
              실제 검사 횟수 ·{" "}
              {Object.entries(result.coverage ?? {})
                .map(([k, v]) => k + " " + v)
                .join(" · ")}
            </p>
          )}
          {result.findings.map((f, i) => (
            <ReplayFinding key={key + "-" + i} finding={f} onJump={onJump} />
          ))}
          {!!result.omitted && (
            <p>화면 표시 한도를 넘은 경고 {result.omitted}개</p>
          )}
          {result.status === "CONFIRMED" && mode !== "finish" && (
            <button disabled={busy} onClick={() => void run(true)}>
              수정 후보 찾기
            </button>
          )}
        </div>
      )}
      {patches && (
        <div className="board-patches">
          <h4>{statuses[patches.status] ?? patches.status}</h4>
          <p>검사 후보 {patches.attempted}개</p>
          {patches.candidates.length > 0 && (
            <p>
              깊이 {patches.bounds.depth} · 최대 {patches.bounds.states}개 상태
              ·{" "}
              {patches.golden_total
                ? "사용자 보호 시나리오 " + patches.golden_total + "개 통과"
                : "사용자 보호 시나리오 미제공"}
            </p>
          )}
          {patches.candidates.length > 1 && (
            <p>
              서로 다른 수정이 같은 검사 조건을 만족합니다. 의도한 결과와
              일치하는 후보를 선택하세요.
            </p>
          )}
          {patches.candidates.map((p) => (
            <article className="board-finding" key={p.digest}>
              {p.edits.map((e) => (
                <p key={e.path.join(".")}>
                  <code>{e.path.join(".")}</code> · {JSON.stringify(e.before)} →{" "}
                  {JSON.stringify(e.after)}
                </p>
              ))}
              <p>
                {statuses[p.verification] ?? p.verification} · 진행 확인{" "}
                {p.progress_moves}수 ·{" "}
                {mode === "reference"
                  ? "기준 행동 판정"
                  : "보존을 확인한 허용 전이"}{" "}
                {p.protected_steps} · 재탐색 상태 {p.visited}
              </p>
              {p.protected_steps === 0 && (
                <p>이 범위에서 비교 가능한 정상 전이를 확인하지 못했습니다.</p>
              )}
              <button disabled={busy} onClick={() => onApply(p.source)}>
                편집기에 수정 적용
              </button>
            </article>
          ))}
        </div>
      )}
    </details>
  );
}
