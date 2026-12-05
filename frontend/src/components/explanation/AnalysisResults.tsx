import { useEffect, useMemo, useRef, useState } from "react";
import type { RuleModel, Schemas } from "../../api/client";
import { Badge, ErrorBox } from "../UI";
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
import { ContractCoverage } from "./ContractCoverage";
import { markdown } from "./report";
import { RuleGraph, sourceLookup } from "./RuleGraph";
import { SourceLinks, TracePlayer } from "./TracePlayer";
import "./explanation.css";

interface Props {
  evidence: Evidence;
  model: RuleModel;
  jump: Jump;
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
  replay,
  loadSteps,
  goldens = [],
  analyzeCause,
}: Props) {
  const a = evidence.analysis,
    all = findings(evidence);
  const [index, setIndex] = useState(0);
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
  const e: Evidence = Object.keys(extra).length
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
    : evidence;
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
    setIndex(i);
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
      {a.contract_coverage && <ContractCoverage report={a.contract_coverage} />}
      <details>
        <summary>분석 조건과 탐색 한도</summary>
        <p>
          {labels[a.mode] ?? a.mode} · 깊이 {a.bounds.depth}수 · 상태{" "}
          {a.bounds.states}개 · 전이 {a.bounds.transitions}회 ·{" "}
          {a.bounds.seconds}초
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
          <h5>원인 후보</h5>
          <SourceLinks items={w.causes ?? []} jump={jump} />
          {analyzeCause && evidenceHash && (
            <div>
              {!cause && (
                <button
                  disabled={causePending}
                  onClick={() => void inspectCause()}
                >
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
          <details>
            <summary>조건과 관련된 위치</summary>
            <SourceLinks items={w.locations} jump={jump} />
          </details>
          <TracePlayer
            model={model}
            key={index}
            e={e}
            index={index}
            w={w}
            jump={jump}
            selectRule={goRule}
          />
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
            {loadSteps &&
              !steps &&
              !!w.moves?.length &&
              w.moves.length <= 128 && (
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
            <p role="alert">
              현재 규칙에서 반례 기록과 다른 결과가 나왔습니다.
            </p>
          ) : (
            <p>이 행동열의 실행 기록 · 재검증 전</p>
          )}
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
