import { downloadText } from "../download";
import { yamlSelection } from "../readYaml";
import { useEffect, useRef, useState } from "react";
import { api, decode, one, type RuleModel, type Schemas } from "../api/client";
import { ErrorBox } from "../components/UI";
import {
  intentYaml,
  IntentFileEditor,
  ReferenceVersion,
} from "./SemanticInputs";
import "./board.css";

import { initialProperty as initial, PropertyEditor } from "./PropertyEditor";
import { AnalysisResults } from "../components/explanation/AnalysisResults";
import { simulationSteps } from "../components/explanation/evidence";
import { useResource } from "./ReviewCommon";

type Mode = Schemas["SemanticRequest"]["mode"];
const split = (s: string) =>
  s
    .split(",")
    .map((v) => v.trim())
    .filter(Boolean);
export default function SemanticPanel({
  source,
  model,
  projectId,
  revisionId,
  onJump,
}: {
  source: string;
  model: RuleModel | null;
  projectId?: string;
  revisionId?: string;
  onJump: (line: number, column?: number, path?: (string | number)[]) => void;
}) {
  const referenceEditor = useRef<HTMLTextAreaElement>(null);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  const [mode, setMode] = useState<Mode>("rules"),
    [props, setProps] = useState([initial("property_1")]),
    [editingIntent, setEditingIntent] = useState(false),
    [ref, setRef] = useState(""),
    [required, setRequired] = useState(""),
    [allowed, setAllowed] = useState(""),
    [observationMode, setObservationMode] =
      useState<
        NonNullable<Schemas["SemanticRequest"]["state_observation_mode"]>
      >("focused"),
    [independent, setIndependent] = useState(false),
    [mapping, setMapping] = useState(""),
    [depth, setDepth] = useState("24"),
    [states, setStates] = useState("12000"),
    [transitions, setTransitions] = useState("100000"),
    [seconds, setSeconds] = useState("3"),
    [busy, setBusy] = useState(false);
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
  let alignment: Schemas["Alignment"] | undefined;
  let invalidMapping = false;
  if (mode === "reference" && mapping.trim()) {
    try {
      alignment = decode("Alignment", JSON.parse(mapping));
    } catch {
      invalidMapping = true;
    }
  }
  const body = {
    source,
    reference: mode === "reference" ? ref : null,
    contract: {
      mode,
      bounds,
      ...(mode !== "reference" && independent
        ? { independent_invariant_causes: true }
        : {}),
      ...(alignment ? { alignment } : {}),
      ...(mode === "reference"
        ? { state_observation_mode: observationMode }
        : {}),
      properties: mode === "intent" ? props : [],
      reference_policy:
        mode === "reference"
          ? { required: split(required), allowed: split(allowed) }
          : {},
    },
  };
  const key = JSON.stringify(body),
    packet =
      model && !invalidMapping && result?.key === key ? result.packet : null,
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
              <option value="reference">정상 기준과 판본 정책</option>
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
        {mode !== "reference" && (
          <label>
            <input
              type="checkbox"
              checked={independent}
              onChange={(e) => setIndependent(e.target.checked)}
            />
            독립 불변식 원인까지 탐색
          </label>
        )}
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
                  intentYaml(props),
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
            ready={Boolean(model)}
            apply={(next) => {
              setProps(next);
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
        {mode === "reference" && (
          <>
            <details>
              <summary>판본 간 식별자 대응</summary>
              <label>
                기준 이름과 현재 이름의 대응 (JSON)
                <textarea
                  rows={3}
                  value={mapping}
                  onChange={(e) => setMapping(e.target.value)}
                  placeholder={
                    '{"actors":{"north":"A"},"actions":{"take":"draw"},"fields":{"points":"score"}}'
                  }
                />
              </label>
              {invalidMapping && (
                <p role="alert">
                  actors, actions, fields에 기준 이름과 현재 이름을 문자열
                  쌍으로 입력하세요.
                </p>
              )}
            </details>
            <ReferenceVersion
              projectId={projectId}
              revisionId={revisionId}
              onChoose={(source, previous) =>
                setRef((current) => (current === previous ? source : current))
              }
              currentSource={ref}
            />
            <label>
              비교할 판본의 YAML
              <textarea
                ref={referenceEditor}
                rows={5}
                value={ref}
                onChange={(e) => setRef(e.target.value)}
              />
            </label>
            <p>
              일치가 필요한 항목을 지정하세요. 전체는 *로, 여러 항목은 쉼표로
              구분합니다. 정책이 비어 있으면 차이를 검토 대상으로 표시합니다.
            </p>
            <div className="board-controls">
              <label>
                일치 필수 항목
                <input
                  value={required}
                  placeholder="permission, terminal, state.turn"
                  onChange={(e) => setRequired(e.target.value)}
                />
              </label>
              <label>
                판본에서 허용한 차이
                <input
                  value={allowed}
                  placeholder="state.color"
                  onChange={(e) => setAllowed(e.target.value)}
                />
              </label>
            </div>
            <label>
              추가 상태 관찰
              <select
                value={observationMode}
                onChange={(e) =>
                  setObservationMode(e.target.value as typeof observationMode)
                }
              >
                <option value="focused">관련 상태 자동 관찰</option>
                <option value="all">전체 상태 관찰</option>
                <option value="off">끄기</option>
              </select>
            </label>
          </>
        )}
        <button
          className="primary"
          disabled={
            !model ||
            (mode === "intent" && editingIntent) ||
            !boundsValid ||
            invalidMapping ||
            (mode === "reference" && !ref.trim()) ||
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
          key={key}
          model={model}
          jump={onJump}
          editorBase={revisionId}
          evidence={{
            ...packet,
            candidate: {
              ...packet.candidate,
              revision_id: verifiedRevision?.id,
            },
          }}
          referenceJump={(line, col = 1) => {
            const box = referenceEditor.current;
            if (!box) return;
            const selection = yamlSelection(box.value, line, col);
            if (selection) {
              box.focus();
              box.setSelectionRange(...selection);
            }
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
                reference_hash: data.reference_hash,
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
