import { useEffect, useRef, useState } from "react";
import { readYamlFile, yamlSelection } from "../readYaml";
import { downloadText } from "../download";
import { stringify } from "yaml";
import { one, type Schemas } from "../api/client";
import { ApiError } from "../api/transport";
import { ErrorBox } from "../components/UI";

type IntentFile = Schemas["IntentFile"];

function intentYaml(properties: IntentFile["properties"], ruleChecks: boolean) {
  return stringify(
    { properties, ...(ruleChecks ? { include_rule_checks: true } : {}) },
    { version: "1.1", aliasDuplicateObjects: false },
  );
}
function validateIntent(source: string, yaml: string, signal: AbortSignal) {
  return one(
    "IntentFile",
    "/semantic/intent-file",
    { source, intent_source: yaml },
    signal,
  );
}

function IntentProblem({ error }: { error: unknown }) {
  if (!(error instanceof ApiError) || error.status >= 500 || !error.status)
    return <ErrorBox error={error} />;
  const [, index, field] = error.path;
  const property =
    error.path[0] === "properties" && typeof index === "number"
      ? `계약 ${index + 1}`
      : "설계 계약";
  const guidance: Record<string, string> = {
    source: "의 근거 문장을 1~1,000자로 입력해 주세요.",
    id: "의 ID를 확인해 주세요. 영문자 또는 밑줄로 시작하는 고유한 이름을 사용하세요.",
    expect:
      "의 성립해야 할 식을 확인해 주세요. 선언된 이름과 조건에 맞는 식을 입력하세요.",
    when: "의 적용 조건을 확인해 주세요. 선언된 이름을 사용해 참·거짓 식을 입력하세요.",
    action: "에서 검사할 행동을 확인해 주세요.",
    fields: "에서 합산할 자원 필드를 확인해 주세요.",
    within: "의 기한을 1~256수로 입력해 주세요.",
    limit: "의 최대 허용 횟수를 0~256으로 입력해 주세요.",
  };
  const summary =
    error.code === "YAML_SYNTAX"
      ? "설계 의도 YAML의 들여쓰기, 괄호와 따옴표를 확인해 주세요."
      : property +
        (guidance[String(field)] ?? "의 속성과 입력 형식을 확인해 주세요.");
  return (
    <div className="error-box" role="alert">
      {summary}{" "}
      {error.line &&
        `(${error.line}행${error.column ? ` ${error.column}열` : ""})`}
      <details>
        <summary>기술 상세</summary>
        <p>{error.message}</p>
        <code>{[error.code, ...error.path].join(" → ")}</code>
      </details>
    </div>
  );
}

export function IntentExport({
  source,
  properties,
  ruleChecks,
  disabled,
  onExport,
}: {
  source: string;
  properties: IntentFile["properties"];
  ruleChecks: boolean;
  disabled: boolean;
  onExport: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  async function saveFile() {
    if (disabled || active.current) return;
    const ctl = new AbortController();
    active.current = ctl;
    setBusy(true);
    setError(undefined);
    try {
      const yaml = intentYaml(properties, ruleChecks);
      await validateIntent(source, yaml, ctl.signal);
      if (ctl.signal.aborted) return;
      downloadText("design-intent.yaml", yaml, "application/yaml");
      onExport();
    } catch (problem) {
      if (!ctl.signal.aborted) setError(problem);
    } finally {
      if (!ctl.signal.aborted) {
        active.current = null;
        setBusy(false);
      }
    }
  }
  return (
    <>
      <button disabled={disabled || busy} onClick={() => void saveFile()}>
        설계 의도 내보내기
      </button>
      {error != null && <IntentProblem error={error} />}
    </>
  );
}

export function IntentFileEditor({
  source,
  properties,
  ruleChecks,
  ready,
  apply,
  close,
}: {
  source: string;
  properties: IntentFile["properties"];
  ruleChecks: boolean;
  ready: boolean;
  apply: (intent: IntentFile) => void;
  close: () => void;
}) {
  const [draft, setDraft] = useState(() => intentYaml(properties, ruleChecks));
  const [error, setError] = useState<unknown>();
  const [busy, setBusy] = useState(false);
  const [reading, setReading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const editEpoch = useRef(0);
  async function importFile(file?: File) {
    if (!file || busy) return;
    const version = ++editEpoch.current;
    setReading(true);
    try {
      const text = await readYamlFile(file);
      if (version !== editEpoch.current) return;
      setDraft(text);
      setError(undefined);
    } catch (err) {
      if (version === editEpoch.current) setError(err);
    } finally {
      if (version === editEpoch.current) setReading(false);
    }
  }
  const panel = useRef<HTMLTextAreaElement>(null);
  const active = useRef<AbortController | null>(null);
  useEffect(() => {
    setBusy(false);
    return () => active.current?.abort();
  }, [source, ready]);
  async function validate() {
    const ctl = new AbortController();
    active.current = ctl;
    setError(undefined);
    setBusy(true);
    try {
      const result = await validateIntent(source, draft, ctl.signal);
      if (!ctl.signal.aborted) apply(result);
    } catch (err) {
      if (!ctl.signal.aborted) setError(err);
      if (
        !ctl.signal.aborted &&
        err instanceof ApiError &&
        err.line &&
        panel.current
      ) {
        const selection = yamlSelection(draft, err.line, err.column ?? 1);
        panel.current.focus();
        if (selection) panel.current.setSelectionRange(...selection);
      }
    } finally {
      if (!ctl.signal.aborted) setBusy(false);
    }
  }
  return (
    <div className="board-property">
      <input
        hidden
        ref={fileInput}
        type="file"
        aria-label="독립 의도 파일"
        accept=".yaml,.yml,text/yaml,application/yaml"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          void importFile(file);
        }}
      />
      <button disabled={busy} onClick={() => fileInput.current?.click()}>
        설계 의도 파일 열기
      </button>
      <label>
        독립 설계 의도 YAML
        <textarea
          ref={panel}
          rows={10}
          value={draft}
          readOnly={busy}
          aria-invalid={
            (error instanceof ApiError &&
              (error.status === 400 || error.status === 422)) ||
            undefined
          }
          onChange={(e) => {
            editEpoch.current++;
            setReading(false);
            setDraft(e.target.value);
            setError(undefined);
          }}
        />
      </label>
      {!ready && (
        <p role="status">
          게임 규칙을 먼저 검증하면 이 의도를 확인할 수 있습니다.
        </p>
      )}
      {error != null && <IntentProblem error={error} />}
      <div className="action-row">
        <button
          disabled={busy || reading || !ready || !draft.trim()}
          onClick={() => void validate()}
        >
          의도 검증 및 반영
        </button>
        <button disabled={busy} onClick={close}>
          의도 편집 취소
        </button>
      </div>
    </div>
  );
}
