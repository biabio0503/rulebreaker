import { useEffect, useMemo, useRef, useState } from "react";
import type { RuleModel, Schemas } from "../../api/client";
import { Badge, ErrorBox, Icon } from "../UI";
import { downloadText } from "../../download";
import { kinds, type Property } from "../../screens/PropertyEditor";
import { criteria, type Criterion } from "../../screens/VerificationCriteria";
import { buildRules, traceDependencies } from "./dependencies";
import {
  findings,
  frameSummary,
  detailFor,
  observation,
  stepsFor,
  unknownValue,
  value,
  type Evidence,
  type Jump,
  type StepEvidence,
  type Witness,
} from "./evidence";
import { labels, severity, impactReason } from "./labels";
import { packet } from "./packet";
import { CauseDetails } from "./CauseDetails";
import { explainFinding } from "./findingExplainer";
import { FindingComparison } from "./FindingComparison";
import { ContractCoverage } from "./ContractCoverage";
import { markdown } from "./report";
import { RuleGraph, sourceLookup } from "./RuleGraph";
import { SourceLinks, TracePlayer } from "./TracePlayer";
import { useWorkbench } from "../../workbench/context";
import "./explanation.css";

interface Props {
  evidence: Evidence;
  model: RuleModel;
  jump: Jump;
  sourceLinked?: boolean;
  openContract?: (id: string) => void;
  graphAvailable?: boolean;
  editorBase?: string;
  replay: (index: number, w: Witness) => Promise<boolean>;
  loadSteps?: (w: Witness) => Promise<StepEvidence[] | undefined>;
  goldens?: Schemas["Golden"][];
  analyzeCause?: (
    w: Witness,
    signal: AbortSignal,
  ) => Promise<Schemas["CauseAnalysis"]>;
}
export function AnalysisResults({
  evidence,
  model,
  jump,
  editorBase,
  sourceLinked = false,
  openContract,
  graphAvailable = false,
  replay,
  loadSteps,
  goldens = [],
  analyzeCause,
}: Props) {
  const workspace = useWorkbench();
  const [tab, setTab] = useState<"findings" | "causes" | "coverage" | "scope">(
    "findings",
  );
  const a = evidence.analysis,
    all = useMemo(() => findings(evidence), [evidence]);
  const [classicIndex, setIndex] = useState(0);
  const debugRun = workspace?.debug.run;
  const index =
    debugRun?.packet.analysis === a && workspace
      ? workspace.debug.index
      : classicIndex;
  const [replayEpoch, setReplayEpoch] = useState(0);
  const [extra, setExtra] = useState<Record<number, StepEvidence[]>>({});
  const w = all[index],
    impact = a.impacts[index];
  const graph = useMemo(
    () => buildRules(model, evidence.input.contract.properties),
    [model, evidence.input.contract.properties],
  );
  const lookup = useMemo(
    () => sourceLookup(evidence.input.source),
    [evidence.input.source],
  );
  const e = useMemo<Evidence>(
    () =>
      Object.keys(extra).length
        ? {
            ...evidence,
            finding_details: all.map((_, i) => {
              const original = detailFor(evidence, i);
              return {
                ...original,
                finding_id: original?.finding_id ?? "F-" + (i + 1),
                evidence_sha256: a.evidence_hashes[i]!,
                ...(extra[i] ? { candidate_steps: extra[i] } : {}),
              };
            }),
          }
        : evidence,
    [extra, evidence, all, a.evidence_hashes],
  );
  const steps = stepsFor(e, index);
  const slice = useMemo(
    () => (w ? traceDependencies(graph, w, steps) : undefined),
    [graph, w, steps],
  );
  const [selected, setSelected] = useState("");
  const [allRules, setAllRules] = useState(false);
  const graphBox = useRef<HTMLDetailsElement>(null);
  function selectFinding(i: number) {
    causeRequest.current?.abort();
    setCausePending(false);
    if (workspace && debugRun?.packet.analysis === a)
      workspace.dispatchDebug({
        type: "finding",
        runId: debugRun.id,
        index: i,
      });
    else setIndex(i);
    setReplayEpoch((n) => n + 1);
    setSelected("");
    setAllRules(false);
    setError(null);
  }
  function goRule(id: string) {
    setSelected(id);
    if (slice && !slice.rules.has(id)) setAllRules(true);
    if (graphBox.current) {
      graphBox.current.open = true;
      graphBox.current.scrollIntoView({ block: "nearest" });
    }
  }
  const title = (w: Witness) =>
    (criteria[w.kind as Criterion]?.label ??
      kinds[w.kind as Property["kind"]] ??
      w.kind) +
    " · " +
    w.property_id;
  const executed = new Set<string>();
  steps?.forEach((s, i) => {
    if (s.execution?.guard != null && w?.moves?.[i])
      executed.add("action:" + w.moves[i].action);
    for (const event of s.execution?.effects ?? [])
      if (event.fired) executed.add(event.rule_id);
  });
  const [proof, setProof] = useState<Record<number, boolean>>({});
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>();
  async function inspect(fn: () => Promise<void>) {
    setPending(true);
    setError(null);
    try {
      await fn();
    } catch (reason) {
      setError(reason);
    } finally {
      setPending(false);
    }
  }
  const [causeResults, setCauseResults] = useState<
    Record<string, Schemas["CauseAnalysis"]>
  >({});
  const causeRequest = useRef<AbortController | null>(null);
  const [causePending, setCausePending] = useState(false);
  useEffect(() => () => causeRequest.current?.abort(), []);
  const evidenceHash = a.evidence_hashes[index];
  const cause = evidenceHash ? causeResults[evidenceHash] : undefined;
  async function inspectCause() {
    if (!analyzeCause || !w || !evidenceHash) return;
    causeRequest.current?.abort();
    const controller = new AbortController();
    causeRequest.current = controller;
    setError(null);
    setCausePending(true);
    try {
      const result = await analyzeCause(w, controller.signal);
      if (!controller.signal.aborted) {
        setCauseResults((previous) => ({
          ...previous,
          [evidenceHash]: result,
        }));
      }
    } catch (err) {
      if (!controller.signal.aborted) setError(err);
    } finally {
      if (causeRequest.current === controller && !controller.signal.aborted)
        setCausePending(false);
    }
  }
  const observed = w && observation(w, detailFor(e, index));
  const explanations = useMemo(
    () => all.map((_, i) => explainFinding(e, model, i)!),
    [all, e, model],
  );
  const explanation = explanations[index];
  const exports = (
    <div className="action-row">
      <button
        onClick={() =>
          downloadText(
            model.id + "-verification.json",
            JSON.stringify(
              {
                format: "rulebreak.semantic-report.v1",
                editor_base_revision_id: editorBase ?? null,
                source: e.input.source,
                contract: e.input.contract,
                analysis: a,
              },
              null,
              2,
            ),
            "application/json",
          )
        }
      >
        검증 보고서 내보내기
      </button>
      <button
        onClick={() =>
          downloadText(
            model.id + "-verification.md",
            markdown(e, model, causeResults),
            "text/markdown;charset=utf-8",
          )
        }
      >
        Markdown 보고서 내보내기
      </button>
      <button
        disabled={pending}
        onClick={() =>
          void inspect(async () => {
            const data = await packet(e);
            downloadText(
              model.id + "-analysis.json",
              JSON.stringify(data, null, 2),
              "application/json",
            );
          })
        }
      >
        공통 결과 JSON 내보내기
      </button>
    </div>
  );
  const scope = (
    <details>
      <summary>분석 조건과 탐색 한도</summary>
      <p>
        {labels[a.mode] ?? a.mode} · 깊이 {a.bounds.depth}수 · 상태{" "}
        {a.bounds.states}개 · 전이 {a.bounds.transitions}회 · {a.bounds.seconds}
        초
      </p>
      <p>
        분석 규칙 실행 해시 <code>{a.candidate_hash}</code>
      </p>
      <pre>{JSON.stringify(e.input.contract, null, 2)}</pre>
      <pre>
        {JSON.stringify(
          {
            ...(a.mode === "rules"
              ? { invariants: model.invariants ?? [] }
              : {}),
            obligations: model.obligations ?? [],
          },
          null,
          2,
        )}
      </pre>
      {!a.contract_coverage && <h5>조건별 검사 횟수</h5>}
      {!a.contract_coverage &&
        Object.entries(a.coverage).map(([id, count]) => (
          <p key={id}>
            {id} · {count}회
          </p>
        ))}
    </details>
  );
  const symmetryDetails = (
    <>
      {a.symmetry && (
        <details>
          <summary>
            행동 대칭성 · 추정 속성 {a.symmetry.candidates.length}개
          </summary>
          <p>
            {a.symmetry.complete ? "대칭성 검사 완료" : "대칭성 검사 일부 완료"}{" "}
            · {labels[a.symmetry.reason] ?? a.symmetry.reason}
          </p>
          {a.symmetry.contract_status && (
            <p>
              계약 단독 판정 ·{" "}
              {labels[a.symmetry.contract_status] ?? a.symmetry.contract_status}
            </p>
          )}
          {a.symmetry.candidates.map((p) => (
            <p key={p.id}>
              {p.action} ·{" "}
              {p.kind === "permission" ? "허용 조건" : "실행 후 조건"}{" "}
              <code>{String(p.expect)}</code> · 검사{" "}
              {a.symmetry?.observations[p.id] ?? 0}회
            </p>
          ))}
        </details>
      )}
    </>
  );
  const causes = w && (
    <>
      <h5>원인 후보</h5>
      <SourceLinks items={w.causes ?? []} jump={jump} />
      {analyzeCause && evidenceHash && (
        <div>
          {!cause && (
            <button disabled={causePending} onClick={() => void inspectCause()}>
              {causePending ? "원인 검산 중…" : "원인 규칙 검산"}
            </button>
          )}
          {cause && (
            <>
              <CauseDetails
                result={cause}
                jump={jump}
                goldensCount={goldens.length}
              />
              <button
                onClick={() =>
                  downloadText(
                    model.id + "-causes.json",
                    JSON.stringify(
                      {
                        format: "rulebreak.cause-analysis.v1",
                        input: { ...e.input, goldens },
                        candidate_hash: a.candidate_hash,
                        evidence_sha256: evidenceHash,
                        witness: w,
                        analysis: cause,
                      },
                      null,
                      2,
                    ),
                    "application/json",
                  )
                }
              >
                원인 검산 JSON 내보내기
              </button>
            </>
          )}
        </div>
      )}
    </>
  );
  const trace = w && (
    <TracePlayer
      model={model}
      key={
        String(evidenceHash) +
        ":" +
        index +
        ":" +
        sourceLinked +
        ":" +
        replayEpoch
      }
      e={e}
      index={index}
      w={w}
      jump={jump}
      selectRule={goRule}
    />
  );
  const replayCommands = w && (
    <>
      <div className="action-row">
        <button
          disabled={pending || !a.evidence_hashes[index]}
          onClick={() =>
            void inspect(async () => {
              setProof((old) => {
                const next = { ...old };
                delete next[index];
                return next;
              });
              const match = await replay(index, w);
              setProof((old) => ({ ...old, [index]: match }));
            })
          }
        >
          행동열 다시 재생
        </button>
        {loadSteps && !steps && !!w.moves?.length && w.moves.length <= 128 && (
          <button
            disabled={pending}
            onClick={() =>
              void inspect(async () => {
                const detail = await loadSteps(w);
                if (!detail)
                  throw new Error(
                    "시뮬레이터 결과와 이 반례의 기록이 일치하지 않습니다.",
                  );
                setExtra((old) => ({ ...old, [index]: detail }));
              })
            }
          >
            수별 실행 근거 불러오기
          </button>
        )}
      </div>
      {proof[index] === true ? (
        <p role="status">규칙에서 반례 재생 확인</p>
      ) : proof[index] === false ? (
        <p role="alert">현재 규칙에서 반례 기록과 다른 결과가 나왔습니다.</p>
      ) : (
        <p>이 행동열의 실행 기록 · 재검증 전</p>
      )}
    </>
  );
  if (workspace) {
    const counts = { CONFIRMED: 0, POTENTIAL_RISK: 0, NEEDS_INTENT: 0 };
    for (const item of all) counts[item.certainty]++;
    const property = e.input.contract.properties?.find(
      (p) => p.id === w?.property_id,
    );
    const actionPath = explanation?.actionPath;
    const actionLocation = actionPath && lookup(actionPath);
    const obligationIndex =
      model.obligations?.findIndex((item) => item.id === w?.property_id) ?? -1;
    const obligationPath = ["obligations", obligationIndex];
    const obligationLocation = obligationIndex >= 0 && lookup(obligationPath);
    const stepList = explanation && w && (
      <ol className="rb-finding-steps">
        {explanation.steps.map((step) => (
          <li key={step.number}>
            {step.actorLabel} · {step.actionLabel} ·{" "}
            {step.frame
              ? step.frame.allowed
                ? "허용"
                : "거부"
              : "실행 결과 확인 불가"}
            {step.firstViolation &&
              (w.certainty === "CONFIRMED" ? " · 최초 위반" : " · 최초 차이")}
          </li>
        ))}
      </ol>
    );
    const debugActions = w && (
      <div className="rb-debug-actions">
        {actionPath && actionLocation && (
          <button
            onClick={() =>
              jump(actionLocation.line, actionLocation.col, actionPath)
            }
          >
            관련 규칙 열기
          </button>
        )}
        {obligationLocation && (
          <button
            onClick={() =>
              jump(
                obligationLocation.line,
                obligationLocation.col,
                obligationPath,
              )
            }
          >
            관련 모델 계약 열기
          </button>
        )}
        {sourceLinked && (actionPath || workspace.view.scope.length > 0) && (
          <button
            disabled={!graphAvailable}
            title={
              graphAvailable
                ? undefined
                : "현재 분석한 원문을 버전으로 저장해야 합니다."
            }
            onClick={() => {
              selectFinding(index);
              workspace.setTab("graph");
            }}
          >
            의존성 그래프에서 확인
          </button>
        )}
        <button
          onClick={() => {
            selectFinding(index);
            workspace.showDebug();
          }}
        >
          선택한 결함으로 돌아가기
        </button>
        {property && openContract && (
          <button onClick={() => openContract(property.id)}>
            관련 설계 계약 열기
          </button>
        )}
        {w.moves?.length || w.first_violation_step === 0 ? (
          <button
            onClick={() => {
              workspace.showDebug();
              requestAnimationFrame(() => {
                const region = workspace.slots.debug?.parentElement;
                region?.setAttribute("tabindex", "-1");
                region?.focus();
              });
            }}
          >
            반례 타임라인 열기 · {w.moves?.length ?? 0}수
          </button>
        ) : null}
      </div>
    );
    return (
      <section className="rb-result ex-results" aria-label="분석 결과">
        <header className="rb-run-header">
          <div className="rb-extent">
            <Icon
              name={a.search_extent === "exhaustive" ? "check" : "layers"}
              size={14}
            />
            <h3>{labels[a.status] ?? a.status}</h3> ·{" "}
            {labels[a.search_extent] ?? a.search_extent}
          </div>
          <div className="rb-run-facts">
            <strong className={counts.CONFIRMED ? "rb-bad" : ""}>
              확정 결함 {counts.CONFIRMED}
            </strong>
            <span>
              잠재 위험 <b>{counts.POTENTIAL_RISK}</b>
            </span>
            {counts.NEEDS_INTENT > 0 && (
              <span>의도 확인 {counts.NEEDS_INTENT}</span>
            )}
          </div>
          <details>
            <summary>
              탐색 통계 · <span>{labels[a.reason] ?? a.reason}</span>
            </summary>
            <p>
              {labels[a.status] ?? a.status} · 방문 상태 {a.states}개 · 행동
              검사 {a.transitions}회
            </p>
          </details>
        </header>
        <nav className="rb-inspect-tabs" aria-label="분석 근거">
          {(
            [
              ["findings", "발견"],
              ["causes", "원인 후보"],
              ["coverage", "커버리지"],
              ["scope", "범위"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              aria-pressed={tab === id}
              onClick={() => setTab(id)}
            >
              {label}
            </button>
          ))}
        </nav>
        {tab === "findings" && (
          <>
            {all.map((item, i) => {
              const itemExplanation = explanations[i]!;
              return (
                <button
                  className="rb-finding-row"
                  key={a.evidence_hashes[i] ?? i}
                  data-certainty={item.certainty}
                  aria-pressed={i === index}
                  disabled={pending}
                  onClick={() => selectFinding(i)}
                >
                  <span>
                    {labels[item.certainty]} · {item.property_id}
                  </span>
                  <strong>{itemExplanation.title}</strong>
                  <span>
                    {itemExplanation.action &&
                      "관련 행동 " + itemExplanation.action + " · "}
                    {itemExplanation.firstViolation == null
                      ? "최초 시점 확인 불가"
                      : itemExplanation.firstViolation === 0
                        ? "초기 상태"
                        : itemExplanation.firstViolation + "번째 행동에서 관측"}
                  </span>
                </button>
              );
            })}
            {w && observed && explanation ? (
              <section
                className="rb-observations"
                aria-label="선택한 발견 상세"
              >
                {all.length > 1 && <h4>{explanation.title}</h4>}
                <p>{explanation.summary}</p>
                {explanation.firstViolation != null &&
                  explanation.firstViolation !== explanation.steps.length && (
                    <p>다음 비교는 반례의 마지막 상태에서 기록한 값입니다.</p>
                  )}
                <FindingComparison
                  model={model}
                  witness={w}
                  outcome={explanation.outcome}
                />
                <h4>재현 절차</h4>
                {explanation.steps.length ? (
                  explanation.steps.length > 6 ? (
                    <details>
                      <summary>
                        전체 행동 순서 · {explanation.steps.length}수
                      </summary>
                      {stepList}
                    </details>
                  ) : (
                    stepList
                  )
                ) : (
                  <p>기록된 행동열이 없습니다.</p>
                )}
                {debugActions}
                {replayCommands}
                <h4>
                  {w.certainty === "CONFIRMED" ? "위반 조건" : "검토할 조건"}
                </h4>
                <p>
                  <code>{w.property_id}</code>
                </p>
                {w.condition && (
                  <>
                    {w.condition.when != null && w.condition.when !== true && (
                      <p>
                        적용 조건 <code>{String(w.condition.when)}</code>
                      </p>
                    )}
                    <code className="rb-expression">
                      {String(w.condition.expect)}
                    </code>
                  </>
                )}
                <h4>수정 방향</h4>
                <p>{explanation.instruction}</p>
                <details>
                  <summary>원인 후보와 검산</summary>
                  {causes}
                </details>
                <details>
                  <summary>분석 근거와 원문</summary>
                  {w.source && <p>규칙·계약 원문 · {w.source}</p>}
                  {explanation.actionDescription && (
                    <p>행동 설명 · {explanation.actionDescription}</p>
                  )}
                  <p>{observed.text}</p>
                  <p>
                    기대 판정 {value(w.expected)} · 관측 판정 {value(w.actual)}
                  </p>
                  {frameSummary(w) && <p>{frameSummary(w)}</p>}
                  <ol>
                    {explanation.steps.map((s) => (
                      <li key={s.number}>
                        {s.move.actor} · {s.move.action}
                      </li>
                    ))}
                  </ol>
                  {explanation.changes.map((c) => (
                    <p key={JSON.stringify([c.actor, c.name])}>
                      {c.related ? "관측 근거" : "함께 변경"} · {c.actor} /{" "}
                      {c.name} · {value(c.before)} → {value(c.after)}
                    </p>
                  ))}
                  <SourceLinks items={w.locations} jump={jump} />
                  <pre>
                    {JSON.stringify(
                      { condition: w.condition, observed: w.observed },
                      null,
                      2,
                    )}
                  </pre>
                </details>
                {explanation.limitations.map((item) => (
                  <p key={item} className="rb-analysis-notice">
                    {item}
                  </p>
                ))}
              </section>
            ) : (
              <p>
                기록된 발견이 없습니다. 탐색 범위와 계약 적용 여부를 확인하세요.
              </p>
            )}
          </>
        )}
        {tab === "causes" && (
          <>
            {causes ?? <p>원인 후보를 조사할 반례가 없습니다.</p>}
            {w && (
              <p>
                원인 후보는 이 증인에서 조사할 규칙 위치입니다. 검산에는 이
                실행의 보호 수순 {goldens.length}개를 사용합니다.
              </p>
            )}
          </>
        )}
        {tab === "coverage" &&
          (a.contract_coverage ? (
            <ContractCoverage report={a.contract_coverage} />
          ) : (
            <p>이 응답에는 계약 커버리지 자료가 없습니다.</p>
          ))}
        {tab === "scope" && (
          <>
            {scope}
            {symmetryDetails}
            <details>
              <summary>실행 결과 내보내기</summary>
              {exports}
            </details>
          </>
        )}
        {error != null && <ErrorBox error={error} />}
        {trace}
      </section>
    );
  }
  return (
    <section className="ex-results" aria-label="분석 결과">
      <div className="ex-summary">
        <Badge
          tone={
            a.status === "CONFIRMED"
              ? "bad"
              : a.status === "PROVEN"
                ? "good"
                : "warn"
          }
        >
          {labels[a.status] ?? a.status}
        </Badge>
        <strong>발견 항목 {all.length}개</strong>
      </div>
      <p>
        상태 {a.states}개 · 행동 검사 {a.transitions}회 ·{" "}
        {labels[a.reason] ?? a.reason}
      </p>
      <p>검증 범위 · {labels[a.search_extent] ?? a.search_extent}</p>
      {symmetryDetails}
      {a.contract_coverage && <ContractCoverage report={a.contract_coverage} />}
      {scope}
      {exports}
      {error != null && <ErrorBox error={error} />}
      {!all.length && e.candidate?.initial && (
        <details>
          <summary>분석 규칙의 초기 상태</summary>
          <pre>{JSON.stringify(e.candidate.initial, null, 2)}</pre>
        </details>
      )}
      {all.length > 1 && (
        <table className="board-observed">
          <caption>발견 항목 선택</caption>
          <thead>
            <tr>
              <th>검증 조건</th>
              <th>관측 주체</th>
              <th>원인 조사 위치</th>
            </tr>
          </thead>
          <tbody>
            {all.map((item, i) => (
              <tr key={i}>
                <td>
                  <button
                    disabled={pending}
                    aria-pressed={i === index}
                    onClick={() => selectFinding(i)}
                  >
                    {i + 1}. {title(item)}
                  </button>
                </td>
                <td>{item.actor}</td>
                <td>
                  <SourceLinks
                    items={item.causes ?? []}
                    jump={(...args) => {
                      selectFinding(i);
                      jump(...args);
                    }}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {w && observed && (
        <article className="board-finding" key={index}>
          <h4>{title(w)}</h4>
          <Badge tone={w.certainty === "CONFIRMED" ? "bad" : "warn"}>
            {labels[w.certainty] ?? w.certainty}
          </Badge>
          <p>
            영향도{" "}
            {impact
              ? (severity[impact.severity] ?? impact.severity)
              : unknownValue}{" "}
            ·{" "}
            {impact
              ? (impactReason[impact.reason] ?? impact.reason)
              : unknownValue}
          </p>
          <h5>이 반례에서 관측한 발생 조건</h5>
          <p>{observed.text}</p>
          {frameSummary(w) && <p>{frameSummary(w)}</p>}
          <p>
            검증 조건 <code>{w.property_id}</code> ·{" "}
            {labels[w.basis] ?? w.basis} · {w.source}
          </p>
          {(w.kind === "deadlock" || w.certificate) && (
            <p>
              기대 <code>{value(w.expected)}</code> · 관측{" "}
              <code>{value(w.actual)}</code> · 관측 주체 {w.actor}
            </p>
          )}
          <details>
            <summary>검증 조건과 관측값</summary>
            {w.condition && <pre>{JSON.stringify(w.condition, null, 2)}</pre>}
            <pre>{value(w.observed)}</pre>
          </details>
          {w.certificate && (
            <p>
              그래프 증명 · 상태 {w.certificate.members}개 · 간선{" "}
              {w.certificate.edges}개 · digest{" "}
              <code>{w.certificate.digest}</code>
            </p>
          )}
          {causes}
          <details>
            <summary>조건과 관련된 위치</summary>
            <SourceLinks items={w.locations} jump={jump} />
          </details>
          {trace}
          {replayCommands}
        </article>
      )}
      <details ref={graphBox}>
        <summary>규칙 의존성 살펴보기</summary>
        <RuleGraph
          key={index}
          graph={graph}
          slice={slice}
          all={allRules}
          setAll={setAllRules}
          selected={selected}
          select={setSelected}
          executed={executed}
          lookup={lookup}
          jump={jump}
        />
      </details>
    </section>
  );
}
