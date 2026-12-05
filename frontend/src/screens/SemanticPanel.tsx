import { ContractReviewPanel } from "./ContractReviewPanel";
import { downloadText } from "../download";
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import {
  api,
  one,
  type Revision,
  type RuleModel,
  type Schemas,
} from "../api/client";
import { DraftRegistration, mayLeaveDraft } from "./formDrafts";
import { Icon, ErrorBox } from "../components/UI";
import { IntentExport, IntentFileEditor } from "./SemanticInputs";
import "./board.css";
import {
  WorkspaceSlot,
  useWorkbench,
  type Execution,
} from "../workbench/context";
import { stableKey } from "../workbench/analysis/compare";
import {
  ExecutionComparison,
  SourceDiff,
} from "../workbench/analysis/ExecutionComparison";
import { labels } from "../components/explanation/labels";
import { findings } from "../components/explanation/evidence";
import "../workbench/analysis/analysis.css";

import { initialProperty as initial, PropertyEditor } from "./PropertyEditor";
import { LivenessAnalysis } from "./LivenessAnalysis";
import { ResourceAnalysis } from "./ResourceAnalysis";
import { AnalysisResults } from "../components/explanation/AnalysisResults";
import { simulationSteps } from "../components/explanation/evidence";

type Mode = Schemas["SemanticRequest"]["mode"];
type RunRecord = Execution & {
  request: Schemas["SemanticInput"];
  revisionId?: string;
  verifiedRevisionId?: string;
};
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
  revision,
  onJump,
}: {
  source: string;
  model: RuleModel | null;
  goldens: Schemas["Golden"][];
  revision: Revision | null;
  onJump: (line: number, column?: number, path?: (string | number)[]) => void;
}) {
  const workspace = useWorkbench();
  const seed = workspace?.seed?.contract;
  const active = useRef<AbortController | null>(null);
  const serial = useRef(0);
  useEffect(() => () => active.current?.abort(), []);
  const [mode, setMode] = useState<Mode>(seed?.mode ?? "rules"),
    [props, setProps] = useState(() =>
      seed?.properties?.length ? seed.properties : [initial("property_1")],
    ),
    [editingIntent, setEditingIntent] = useState(false),
    [symmetry, setSymmetry] = useState(seed?.symmetry_inference ?? false),
    [independent, setIndependent] = useState(
      seed?.independent_invariant_causes ?? false,
    ),
    [depth, setDepth] = useState(String(seed?.bounds?.depth ?? 24)),
    [states, setStates] = useState(String(seed?.bounds?.states ?? 12000)),
    [transitions, setTransitions] = useState(
      String(seed?.bounds?.transitions ?? 100000),
    ),
    [seconds, setSeconds] = useState(String(seed?.bounds?.seconds ?? 3)),
    [busy, setBusy] = useState(false);
  const [ruleChecks, setRuleChecks] = useState(
    seed?.include_rule_checks ?? false,
  );
  const [adoptions, setAdoptions] = useState<AdoptionStep[]>([]);
  const last = adoptions.at(-1);
  const [error, setError] = useState<unknown>();
  const [runs, setRuns] = useState<RunRecord[]>([]);
  const [previous, setPrevious] = useState(false);
  const [compare, setCompare] = useState(false);
  const [cancelled, setCancelled] = useState(false);
  const [historyLine, setHistoryLine] = useState<number | null>(null);
  const sourceDialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (historyLine === null) return;
    const dialog = sourceDialog.current;
    if (dialog && !dialog.open) dialog.showModal();
    dialog?.querySelector("mark")?.scrollIntoView({ block: "center" });
  }, [historyLine]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const pending = Object.values(drafts)[0];
  const registerDraft = useCallback((id: string, message: string | null) => {
    setDrafts((previous) => {
      const next = { ...previous };
      if (message) next[id] = message;
      else delete next[id];
      return next;
    });
  }, []);
  const intentKey = JSON.stringify([props, ruleChecks]);
  const [exportedIntent, setExportedIntent] = useState(intentKey);
  const setIntentDirty = workspace?.intentDirty;
  useEffect(() => {
    setIntentDirty?.(
      Boolean(pending) || editingIntent || exportedIntent !== intentKey,
    );
  }, [setIntentDirty, editingIntent, exportedIntent, intentKey, pending]);
  const [propertyIndex, setPropertyIndex] = useState(0);

  const latest = runs[0];
  const result = previous && runs[1] ? runs[1] : latest;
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
    !pending &&
    !editingIntent &&
    last.context === context &&
    mode === "intent" &&
    ruleChecks === Boolean(last.receipt.contract.include_rule_checks) &&
    JSON.stringify(props) === JSON.stringify(last.receipt.contract.properties);
  const key = stableKey(body);
  const sameRevision =
    !result?.verifiedRevisionId || result.verifiedRevisionId === revision?.id;
  const current = Boolean(
    model && result?.key === key && !editingIntent && !pending && sameRevision,
  );
  const dispatchDebug = workspace?.dispatchDebug;
  useLayoutEffect(() => {
    dispatchDebug?.({ type: "run", run: result ?? null, linked: current });
  }, [result, current, dispatchDebug]);
  const linkedFinding =
    current &&
    workspace?.debug.mode === "follow" &&
    workspace.debug.run === result
      ? workspace.view.witness
      : undefined;
  const matchedProperty = linkedFinding
    ? props.findIndex((p) => p.id === linkedFinding.property_id)
    : -1;
  const selectedProperty =
    matchedProperty >= 0
      ? matchedProperty
      : Math.min(propertyIndex, props.length - 1);
  const packet =
    result && (workspace || (current && !busy)) ? result.packet : null;
  const data = packet?.analysis;
  const incompleteIntent =
    mode === "intent" &&
    (Boolean(pending) ||
      !props.length ||
      props.some(
        (p) =>
          !p.id.trim() ||
          !p.source.trim() ||
          (typeof p.expect === "string" && !p.expect.trim()) ||
          (p.kind.startsWith("resource_") && !p.fields?.length) ||
          (["permission", "action_limit", "transition"].includes(p.kind) &&
            !p.action),
      ) ||
      new Set(props.map((p) => p.id)).size !== props.length);
  const reason = !model
    ? "현재 규칙의 모델 검증이 필요합니다."
    : !boundsValid
      ? "탐색 한도를 확인하세요."
      : editingIntent
        ? "작성 중인 의도 YAML을 검증하고 반영하세요."
        : pending
          ? pending
          : incompleteIntent
            ? "계약 ID, 근거 문장, 검사할 행동과 식을 확인하세요."
            : "";
  function stop() {
    active.current?.abort();
    active.current = null;
    setBusy(false);
    setCancelled(true);
  }
  // Release the browser's wait as soon as the submitted editing context changes.
  // The server may still finish that request; only the live controller can publish.
  const validated = Boolean(model);
  useEffect(() => {
    if (active.current) stop();
    setError(null);
  }, [key, validated, editingIntent, pending]);
  async function run(contract: Schemas["SemanticRequest"] = body.contract) {
    if (active.current || !model || editingIntent || incompleteIntent) return;
    const ctl = new AbortController();
    const id = ++serial.current;
    const request = structuredClone({ source, contract });
    const snapshotModel = model;
    const snapshotGoldens = structuredClone(goldens);
    active.current = ctl;
    setBusy(true);
    setCancelled(false);
    setError(null);
    workspace?.showInspector();
    try {
      const received = await api.analysisResult(request, ctl.signal);
      if (active.current === ctl && !ctl.signal.aborted) {
        const next: RunRecord = {
          id,
          key: stableKey(request),
          model: snapshotModel,
          goldens: snapshotGoldens,
          request,
          revisionId: revision?.id,
          verifiedRevisionId:
            revision &&
            revision.source === received.input.source &&
            revision.sha256 === received.analysis.candidate_hash
              ? revision.id
              : undefined,
          packet: received,
        };
        setRuns((old) => [next, ...old.slice(0, 1)]);
        setCompare(Boolean(workspace && latest));
        setPrevious(false);
        if (findings(received).length) workspace?.showDebug();
      }
    } catch (cause) {
      if (active.current === ctl && !ctl.signal.aborted) setError(cause);
    } finally {
      if (active.current === ctl) {
        active.current = null;
        setBusy(false);
      }
    }
  }
  function openProperty(i: number) {
    if (selectedProperty !== i && !mayLeaveDraft(pending)) return;
    setPropertyIndex(i);
    workspace?.selectPath(["intent", "properties", i]);
    workspace?.setTab("contracts");
  }
  const settings = (
    <fieldset disabled={busy} className="rb-analysis-settings">
      <div className="board-controls">
        <label>
          검증에 사용할 근거
          <select
            value={mode}
            disabled={editingIntent || Boolean(pending)}
            onChange={(e) => setMode(e.target.value as Mode)}
          >
            <option value="rules">
              {workspace ? "기본 규칙 분석" : "입력 규칙"}
            </option>
            <option value="intent">
              {workspace ? "설계 의도 검증" : "설계 의도"}
            </option>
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
    </fieldset>
  );
  const intentEditor = (
    <fieldset disabled={busy} className="rb-intent-editor">
      {workspace && mode === "rules" && (
        <p>
          기본 규칙 분석은 모델 자체에 적힌 조건을 검사합니다. 별도 계약을
          작성하려면 설계 의도 검증을 선택하세요.
        </p>
      )}
      {mode === "intent" && (
        <div className="action-row">
          <button
            disabled={editingIntent || Boolean(pending)}
            onClick={() => setEditingIntent(true)}
          >
            설계 의도 YAML 편집
          </button>
          <IntentExport
            key={JSON.stringify([
              source,
              intentKey,
              editingIntent,
              Boolean(model),
              Boolean(pending),
            ])}
            source={source}
            properties={props}
            ruleChecks={ruleChecks}
            disabled={editingIntent || !model || incompleteIntent}
            onExport={() => setExportedIntent(intentKey)}
          />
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
        <DraftRegistration.Provider value={registerDraft}>
          {pending && <p role="status">{pending}</p>}
          {workspace && (
            <div className="rb-contract-list" aria-label="계약 목록">
              {props.map((p, i) => (
                <button
                  key={i}
                  aria-pressed={i === selectedProperty}
                  onClick={() => openProperty(i)}
                >
                  {p.id || "이름 없는 계약"}
                </button>
              ))}
            </div>
          )}
          {props.map(
            (p, i) =>
              (!workspace || selectedProperty === i) && (
                <div key={i} onFocusCapture={() => setPropertyIndex(i)}>
                  {workspace && (
                    <label>
                      계약 ID
                      <input
                        value={p.id}
                        onChange={(event) =>
                          setProps(
                            props.map((old, j) =>
                              i === j ? { ...p, id: event.target.value } : old,
                            ),
                          )
                        }
                      />
                    </label>
                  )}
                  <PropertyEditor
                    p={p}
                    model={model}
                    update={(next) =>
                      setProps(props.map((old, j) => (j === i ? next : old)))
                    }
                  />
                  {props.length > 1 && (
                    <button
                      onClick={() => {
                        if (mayLeaveDraft(pending))
                          setProps(props.filter((_, j) => j !== i));
                      }}
                    >
                      속성 제거
                    </button>
                  )}
                </div>
              ),
          )}
          <button
            disabled={props.length >= 64 || Boolean(pending)}
            onClick={() => {
              let n = 1;
              while (props.some((p) => p.id === "property_" + n)) n++;
              setProps([...props, initial("property_" + n)]);
              setPropertyIndex(props.length);
            }}
          >
            검사 속성 추가
          </button>
        </DraftRegistration.Provider>
      )}
      {model && boundsValid && !editingIntent && !incompleteIntent && (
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
    </fieldset>
  );
  const runButton = (
    <button
      className="primary"
      disabled={busy || Boolean(reason)}
      title={reason || undefined}
      onClick={() => void run()}
    >
      {workspace && <Icon name="simulator" size={13} />}
      {workspace ? "분석 실행" : "현재 규칙 검사"}
    </button>
  );
  const extraTools = (
    <>
      {model && boundsValid && !editingIntent && !incompleteIntent && (
        <LivenessAnalysis key={key} body={body} />
      )}
      <ResourceAnalysis
        analysis={current ? data : undefined}
        key={JSON.stringify([source, bounds])}
        source={source}
        bounds={bounds}
        ready={Boolean(model) && boundsValid}
      />
    </>
  );
  const requestStatus = busy
    ? "분석 중"
    : error != null
      ? "분석 실패"
      : cancelled
        ? "응답 대기 취소"
        : null;
  const messages = (
    <>
      {busy && (
        <div role="status" className="rb-analysis-message">
          분석 응답 대기 중… <button onClick={stop}>검사 응답 대기 취소</button>
        </div>
      )}
      {cancelled && !busy && (
        <p role="status">이전 요청의 응답 대기를 종료했습니다.</p>
      )}
      {error != null && <ErrorBox error={error} />}
    </>
  );
  const evidence = (
    <>
      {packet && data && result && (
        <AnalysisResults
          key={JSON.stringify([result.id, workspace ? null : goldens])}
          model={result.model}
          goldens={workspace ? result.goldens : goldens}
          sourceLinked={Boolean(workspace && current)}
          openContract={
            workspace && current
              ? (id) => {
                  const i = props.findIndex((p) => p.id === id);
                  if (i >= 0) openProperty(i);
                }
              : undefined
          }
          analyzeCause={(w, signal) =>
            one(
              "CauseAnalysis",
              "/semantic/causes",
              {
                ...packet.input,
                candidate_hash: data.candidate_hash,
                witness: w,
                goldens: workspace ? result.goldens : goldens,
              },
              signal,
            )
          }
          jump={(line, column, path) => {
            if (workspace && !current) {
              setHistoryLine(line);
            } else {
              workspace?.setTab("editor");
              onJump(line, column, path);
            }
          }}
          editorBase={result.revisionId}
          graphAvailable={Boolean(
            current && revision && revision.source === result.request.source,
          )}
          evidence={{
            ...packet,
            candidate: {
              ...packet.candidate,
              revision_id: result.verifiedRevisionId,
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
            result.verifiedRevisionId
              ? async (w) =>
                  simulationSteps(
                    await one("Simulation", "/simulate", {
                      revision_id: result.verifiedRevisionId,
                      moves: w.moves,
                    }),
                    data.candidate_hash,
                    w,
                  )
              : undefined
          }
        />
      )}
    </>
  );
  if (!workspace)
    return (
      <details className="section board-panel">
        <summary>규칙 검증 V2</summary>
        {settings}
        {intentEditor}
        {runButton}
        {extraTools}
        {messages}
        {evidence}
      </details>
    );
  return (
    <>
      <WorkspaceSlot name="run">
        <button
          onClick={() => workspace.setTab("contracts")}
          title="계약 및 분석 설정"
        >
          {mode === "rules" ? "기본 규칙 분석" : "설계 의도 검증"}
        </button>
        {runButton}
      </WorkspaceSlot>
      <WorkspaceSlot name="contracts">
        <section className="rb-contracts board-panel">
          <h2>설계 계약</h2>
          {settings}
          {intentEditor}
          {extraTools}
        </section>
      </WorkspaceSlot>
      {mode === "intent" && (
        <WorkspaceSlot name="explorer">
          <details className="rb-intent-tree" open>
            <summary>독립 설계 계약 · {props.length}</summary>
            {props.map((p, i) => (
              <button
                key={i}
                onClick={() => openProperty(i)}
                aria-pressed={
                  (workspace.tab === "contracts" || matchedProperty >= 0) &&
                  selectedProperty === i
                }
              >
                <Icon name="verify" size={13} />
                {p.id || "이름 없는 계약"}
              </button>
            ))}
          </details>
        </WorkspaceSlot>
      )}
      <WorkspaceSlot name="status">
        <span>
          {mode === "rules" ? "A · 기본 규칙" : "B · 설계 의도"} ·{" "}
          {requestStatus ??
            (result
              ? current
                ? labels[result.packet.analysis.search_extent]
                : "이전 입력의 결과"
              : "분석 전")}
        </span>
      </WorkspaceSlot>
      <WorkspaceSlot name="inspector">
        <div className="rb-analysis-inspector">
          {messages}
          {reason && <p className="rb-analysis-notice">{reason}</p>}
          {!result && !requestStatus && (
            <section className="rb-pending">
              <Icon name="verify" size={24} />
              <h3>분석 전</h3>
              <p>
                {mode === "rules"
                  ? "모델에 선언한 조건과 행동을 검사합니다."
                  : "현재 모델과 독립 설계 계약을 함께 검사합니다."}
              </p>
              <button onClick={() => workspace.setTab("contracts")}>
                계약 및 탐색 한도 보기
              </button>
            </section>
          )}
          {result && (
            <>
              <div className="rb-records">
                <strong>실행 #{result.id}</strong>
                {runs.length > 1 && (
                  <button onClick={() => setPrevious(!previous)}>
                    {previous ? "최근 실행" : "이전 실행"} 열기
                  </button>
                )}
                {runs.length > 1 && (
                  <button
                    aria-pressed={compare}
                    onClick={() => setCompare(!compare)}
                  >
                    실행 비교
                  </button>
                )}
              </div>
              {!current && (
                <section className="rb-analysis-notice">
                  <strong>이전 입력의 결과</strong>
                  <p>
                    {result.request.source !== source
                      ? "모델 원문 변경"
                      : !sameRevision
                        ? "저장 판본 변경"
                        : !model
                          ? "모델 검증 대기"
                          : editingIntent
                            ? "의도 YAML 편집 중"
                            : (pending ?? "계약 또는 탐색 설정 변경")}
                  </p>
                  <SourceDiff before={result.request.source} after={source} />
                </section>
              )}
              {(previous || !current) && (
                <button
                  disabled={!model || busy || editingIntent || incompleteIntent}
                  onClick={() => void run(result.request.contract)}
                >
                  동일 조건 재검증
                </button>
              )}
              {compare && runs[1] && latest && (
                <ExecutionComparison before={runs[1]} after={latest} />
              )}
              {evidence}
              {historyLine !== null && (
                <dialog
                  className="rb-historical-source"
                  ref={sourceDialog}
                  onClose={() => setHistoryLine(null)}
                  aria-label="분석 당시 원문"
                >
                  <header>
                    <h3>
                      실행 #{result.id} 당시 원문 · L{historyLine}
                    </h3>
                    <button onClick={() => sourceDialog.current?.close()}>
                      닫기
                    </button>
                  </header>
                  <pre>
                    {result.packet.input.source
                      .split(/\r\n|[\r\n\u0085\u2028\u2029]/u)
                      .map((line, i) =>
                        i + 1 === historyLine ? (
                          <mark key={i} className="selected">
                            {i + 1} · {line}
                            {"\n"}
                          </mark>
                        ) : (
                          String(i + 1) + " · " + line + "\n"
                        ),
                      )}
                  </pre>
                </dialog>
              )}
            </>
          )}
        </div>
      </WorkspaceSlot>
      {(!packet || findings(packet).length === 0) && (
        <WorkspaceSlot name="debug">
          <div className="rb-debug-empty">
            <Icon name="replay" size={18} />
            {packet
              ? "이 실행에 재생할 반례가 없습니다."
              : "분석에서 반례를 찾으면 행동 순서와 상태 변화가 여기에 표시됩니다."}
          </div>
        </WorkspaceSlot>
      )}
    </>
  );
}
