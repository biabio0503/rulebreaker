import { useMemo, useRef, useState } from "react";
import type { RuleModel } from "../../api/client";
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
  referenceContext,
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
import { markdown } from "./report";
import { RuleGraph, sourceLookup } from "./RuleGraph";
import { SourceLinks, TracePlayer } from "./TracePlayer";
import { StateObservations } from "./StateObservations";
import "./explanation.css";

interface Props {
  evidence: Evidence;
  model: RuleModel;
  jump: Jump;
  referenceJump?: Jump;
  editorBase?: string;
  replay: (index: number, w: Witness) => Promise<boolean>;
  loadSteps?: (w: Witness) => Promise<StepEvidence[] | undefined>;
}
export function AnalysisResults({
  evidence,
  model,
  jump,
  referenceJump,
  editorBase,
  replay,
  loadSteps,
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
  const steps = stepsFor(e, index, "candidate");
  const slice = useMemo(
    () => (w ? traceDependencies(graph, w, steps) : undefined),
    [graph, w, steps],
  );
  const [selected, setSelected] = useState("");
  const [allRules, setAllRules] = useState(false);
  const graphBox = useRef<HTMLDetailsElement>(null);
  function selectFinding(i: number) {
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
  const observed = w && observation(w, detailFor(e, index));
  const context = referenceContext(e, index);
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
        {a.reference_hash && (
          <p>
            기준 규칙 실행 해시 <code>{a.reference_hash}</code>
          </p>
        )}
        <pre>{JSON.stringify(e.input.contract, null, 2)}</pre>
        {a.mode !== "reference" && (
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
        )}
        <h5>조건별 검사 횟수</h5>
        {Object.entries(a.coverage).map(([id, count]) => (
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
                  reference: e.input.reference,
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
              markdown(e, model),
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
      <StateObservations evidence={e} />
      {!!Object.keys(a.dependent_observations ?? {}).length && (
        <details>
          <summary>같은 상태 차이에서 파생된 관측</summary>
          {Object.entries(a.dependent_observations ?? {}).map(
            ([id, inputs]) => (
              <p key={id}>
                {id} · {inputs.join(", ")}을 기준값으로 함께 복원하면 이 차이가
                해소됩니다.
              </p>
            ),
          )}
        </details>
      )}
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
                    referenceJump={
                      referenceJump &&
                      ((...args) => {
                        selectFinding(i);
                        referenceJump(...args);
                      })
                    }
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
          {context && <p>{context}</p>}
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
            {a.mode === "reference" && (
              <pre>
                {JSON.stringify(
                  e.input.contract.reference_policy ?? {},
                  null,
                  2,
                )}
              </pre>
            )}
            <pre>{value(w.observed)}</pre>
          </details>
          {w.certificate && (
            <p>
              그래프 증명 · 상태 {w.certificate.members}개 · 간선{" "}
              {w.certificate.edges}개 · digest{" "}
              <code>{w.certificate.digest}</code>
            </p>
          )}
          {w.counterfactual_causes?.length ? (
            <>
              <h5>종점 차이를 해소한 규칙</h5>
              <p>
                각 묶음의 규칙을 기준 판본 값으로 함께 바꾸고 같은 행동열을
                재생했을 때 종점의 관측값이 일치했습니다.
              </p>
              <ol>
                {w.counterfactual_causes.map((group, i) => (
                  <li key={i}>
                    <SourceLinks
                      items={group}
                      jump={jump}
                      referenceJump={referenceJump}
                    />
                  </li>
                ))}
              </ol>
            </>
          ) : (
            <>
              <h5>원인 후보</h5>
              <SourceLinks
                items={w.causes ?? []}
                jump={jump}
                referenceJump={referenceJump}
              />
            </>
          )}
          <details>
            <summary>조건과 관련된 위치</summary>
            <SourceLinks
              items={w.locations}
              jump={jump}
              referenceJump={referenceJump}
            />
          </details>
          <TracePlayer
            model={model}
            key={index}
            e={e}
            index={index}
            w={w}
            jump={jump}
            referenceJump={referenceJump}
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
