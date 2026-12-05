import { ContractReviewPanel } from "./ContractReviewPanel";
import { downloadText } from "../download";
import { useEffect, useRef, useState } from "react";
import { api, one, type RuleModel, type Schemas } from "../api/client";
import { ErrorBox } from "../components/UI";
import { intentYaml, IntentFileEditor } from "./SemanticInputs";
import "./board.css";

import { initialProperty as initial, PropertyEditor } from "./PropertyEditor";
import { LivenessAnalysis } from "./LivenessAnalysis";
import { ResourceAnalysis } from "./ResourceAnalysis";
import { AnalysisResults } from "../components/explanation/AnalysisResults";
import { simulationSteps } from "../components/explanation/evidence";
import { useResource } from "./ReviewCommon";

type Mode = Schemas["SemanticRequest"]["mode"];
type AdoptionStep = {
  receipt: Schemas["ContractAdoption"];
  context: string;
  previousMode: Mode;
  previousProperties: Schemas["SemanticProperty"][];
  previousRuleChecks: boolean;
};
export default function SemanticPanel({
  source,
  model,
  goldens,
  revisionId,
  onJump,
}: {
  source: string;
  model: RuleModel | null;
  goldens: Schemas["Golden"][];
  revisionId?: string;
  onJump: (line: number, column?: number, path?: (string | number)[]) => void;
}) {
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  const [mode, setMode] = useState<Mode>("rules"),
    [props, setProps] = useState([initial("property_1")]),
    [editingIntent, setEditingIntent] = useState(false),
    [symmetry, setSymmetry] = useState(false),
    [independent, setIndependent] = useState(false),
    [depth, setDepth] = useState("24"),
    [states, setStates] = useState("12000"),
    [transitions, setTransitions] = useState("100000"),
    [seconds, setSeconds] = useState("3"),
    [busy, setBusy] = useState(false);
  const [ruleChecks, setRuleChecks] = useState(false);
  const [adoptions, setAdoptions] = useState<AdoptionStep[]>([]);
  const last = adoptions.at(-1);
  const [error, setError] = useState<unknown>();
  const [result, setResult] = useState<{
    key: string;
    packet: Schemas["AnalysisPacket"];
  } | null>(null);
  const bounds = {
    depth: Number(depth),
    states: Number(states),
    transitions: Number(transitions),
    seconds: Number(seconds),
  };
  const boundsValid =
    depth.trim() !== "" &&
    Number.isInteger(bounds.depth) &&
    bounds.depth >= 0 &&
    bounds.depth <= 256 &&
    Number.isInteger(bounds.states) &&
    bounds.states >= 1 &&
    bounds.states <= 200000 &&
    Number.isInteger(bounds.transitions) &&
    bounds.transitions >= 1 &&
    bounds.transitions <= 1000000 &&
    Number.isFinite(bounds.seconds) &&
    bounds.seconds > 0 &&
    bounds.seconds <= 60;
  const body = {
    source,
    contract: {
      mode,
      bounds,
      ...(mode === "intent" && ruleChecks ? { include_rule_checks: true } : {}),
      ...(symmetry ? { symmetry_inference: true } : {}),
      ...(independent ? { independent_invariant_causes: true } : {}),
      properties: mode === "intent" ? props : [],
    },
  };
  const context = JSON.stringify([source, bounds, symmetry, independent]);
  const canUndo =
    last &&
    !editingIntent &&
    last.context === context &&
    mode === "intent" &&
    ruleChecks === Boolean(last.receipt.contract.include_rule_checks) &&
    JSON.stringify(props) === JSON.stringify(last.receipt.contract.properties);
  const key = JSON.stringify(body),
    packet = model && result?.key === key ? result.packet : null,
    data = packet?.analysis;
  const saved = useResource(data && revisionId ? revisionId : null, (signal) =>
    api.revision(revisionId!, signal),
  );
  const verifiedRevision =
    saved.data &&
    saved.data.source === source &&
    saved.data.sha256 === data?.candidate_hash
      ? saved.data
      : undefined;
  async function run() {
    const ctl = new AbortController();
    active.current = ctl;
    setBusy(true);
    setError(null);
    try {
      setResult(null);
      const packet = await api.analysisResult(body, ctl.signal);
      if (!ctl.signal.aborted) setResult({ key, packet });
    } catch (e) {
      if (!ctl.signal.aborted) setError(e);
    } finally {
      active.current = null;
      setBusy(false);
    }
  }
  return (
    <details className="section board-panel">
      <summary>규칙 검증 V2</summary>
      <fieldset disabled={busy}>
        <div className="board-controls">
          <label>
            검증에 사용할 근거
            <select
              value={mode}
              disabled={editingIntent}
              onChange={(e) => setMode(e.target.value as Mode)}
            >
              <option value="rules">입력 규칙</option>
              <option value="intent">설계 의도</option>
            </select>
          </label>
          <label>
            최대 행동 수
            <input
              type="number"
              min={0}
              max={256}
              value={depth}
              onChange={(e) => setDepth(e.target.value)}
            />
          </label>
        </div>
        <details className="search-settings">
          <summary>탐색 자원 한도</summary>
          <div className="board-controls">
            <label>
              최대 상태 수
              <input
                type="number"
                step="1"
                min="1"
                max="200000"
                value={states}
                onChange={(e) => setStates(e.target.value)}
              />
            </label>
            <label>
              최대 전이 수
              <input
                type="number"
                step="1"
                min="1"
                max="1000000"
                value={transitions}
                onChange={(e) => setTransitions(e.target.value)}
              />
            </label>
            <label>
              탐색 시간 (초)
              <input
                type="number"
                step="any"
                min="0"
                max="60"
                value={seconds}
                onChange={(e) => setSeconds(e.target.value)}
              />
            </label>
          </div>
        </details>
        <label>
          <input
            type="checkbox"
            checked={independent}
            onChange={(e) => setIndependent(e.target.checked)}
          />
          독립 불변식 원인까지 탐색
        </label>
        <label>
          <input
            type="checkbox"
            checked={symmetry}
            onChange={(e) => setSymmetry(e.target.checked)}
          />
          유사 행동의 가드·효과 차이 검사
        </label>
        {!boundsValid && (
          <p role="status">
            깊이는 0~256, 상태는 1~200,000개, 전이는 1~1,000,000회, 시간은 0초
            초과 60초 이하로 입력하세요.
          </p>
        )}
        {mode === "intent" && (
          <div className="action-row">
            <button
              disabled={editingIntent}
              onClick={() => setEditingIntent(true)}
            >
              설계 의도 YAML 편집
            </button>
            <button
              disabled={editingIntent}
              onClick={() =>
                downloadText(
                  "design-intent.yaml",
                  intentYaml(props, ruleChecks),
                  "application/yaml",
                )
              }
            >
              설계 의도 내보내기
            </button>
          </div>
        )}
        {mode === "intent" && editingIntent && (
          <IntentFileEditor
            source={source}
            properties={props}
            ruleChecks={ruleChecks}
            ready={Boolean(model)}
            apply={(next) => {
              setProps(next.properties);
              setRuleChecks(Boolean(next.include_rule_checks));
              setEditingIntent(false);
            }}
            close={() => setEditingIntent(false)}
          />
        )}
        {mode === "intent" && !editingIntent && (
          <>
            {props.map((p, i) => (
              <div key={p.id}>
                <PropertyEditor
                  p={p}
                  model={model}
                  update={(next) =>
                    setProps(props.map((old, j) => (j === i ? next : old)))
                  }
                />
                {props.length > 1 && (
                  <button
                    onClick={() => setProps(props.filter((_, j) => j !== i))}
                  >
                    속성 제거
                  </button>
                )}
              </div>
            ))}
            <button
              onClick={() => {
                let n = 1;
                while (props.some((p) => p.id === "property_" + n)) n++;
                setProps([...props, initial("property_" + n)]);
              }}
            >
              검사 속성 추가
            </button>
          </>
        )}
        {model && boundsValid && !editingIntent && (
          <ContractReviewPanel
            key={key}
            body={body}
            apply={(accepted) => {
              setAdoptions((prior) => [
                ...prior,
                {
                  receipt: accepted,
                  context,
                  previousMode: mode,
                  previousProperties: props,
                  previousRuleChecks: ruleChecks,
                },
              ]);
              setProps(accepted.contract.properties ?? []);
              setRuleChecks(Boolean(accepted.contract.include_rule_checks));
              setMode("intent");
            }}
          />
        )}
        {last && (
          <div className="action-row">
            <span>최근 채택 · {last.receipt.original_property}</span>
            <button
              disabled={!canUndo}
              onClick={() => {
                if (!canUndo) return;
                setMode(last.previousMode);
                setProps(last.previousProperties);
                setRuleChecks(last.previousRuleChecks);
                setAdoptions((prior) => prior.slice(0, -1));
              }}
            >
              최근 계약 채택 취소
            </button>
            <button
              onClick={() =>
                downloadText(
                  "contract-adoption.json",
                  JSON.stringify(last.receipt, null, 2),
                  "application/json",
                )
              }
            >
              채택 이력 내보내기
            </button>
          </div>
        )}
        <button
          className="primary"
          disabled={
            !model ||
            (mode === "intent" && editingIntent) ||
            !boundsValid ||
            (mode === "intent" &&
              props.some(
                (p) =>
                  !p.source.trim() ||
                  p.expect === "" ||
                  (p.kind.startsWith("resource_") && !p.fields?.length) ||
                  (["permission", "action_limit", "transition"].includes(
                    p.kind,
                  ) &&
                    !p.action),
              ))
          }
          onClick={() => void run()}
        >
          현재 규칙 검사
        </button>
      </fieldset>
      {model && boundsValid && !editingIntent && (
        <LivenessAnalysis key={key} body={body} />
      )}
      <ResourceAnalysis
        analysis={data}
        key={JSON.stringify([source, bounds])}
        source={source}
        bounds={bounds}
        ready={Boolean(model) && boundsValid}
      />
      {busy && (
        <div>
          <p role="status">검사 중…</p>
          <button onClick={() => active.current?.abort()}>
            검사 응답 대기 취소
          </button>
        </div>
      )}
      {error != null && <ErrorBox error={error} />}
      {packet && data && model && (
        <AnalysisResults
          key={JSON.stringify([key, goldens])}
          model={model}
          goldens={goldens}
          analyzeCause={(w, signal) =>
            one(
              "CauseAnalysis",
              "/semantic/causes",
              {
                ...packet.input,
                candidate_hash: data.candidate_hash,
                witness: w,
                goldens,
              },
              signal,
            )
          }
          jump={onJump}
          editorBase={revisionId}
          evidence={{
            ...packet,
            candidate: {
              ...packet.candidate,
              revision_id: verifiedRevision?.id,
            },
          }}
          replay={async (index, w) =>
            (
              await one("SemanticReplay", "/semantic/replay", {
                ...packet.input,
                receipt: {
                  sha256: data.evidence_hashes[index],
                  kind: w.kind,
                  actor: w.actor,
                  property_id: w.property_id,
                  moves: w.moves ?? [],
                },
                candidate_hash: data.candidate_hash,
              })
            ).matched
          }
          loadSteps={
            verifiedRevision
              ? async (w) =>
                  simulationSteps(
                    await one("Simulation", "/simulate", {
                      revision_id: verifiedRevision.id,
                      moves: w.moves,
                    }),
                    data.candidate_hash,
                    w,
                  )
              : undefined
          }
        />
      )}
    </details>
  );
}
