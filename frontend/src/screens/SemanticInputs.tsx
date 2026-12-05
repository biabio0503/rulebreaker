import { useEffect, useRef, useState } from "react";
import { readYamlFile } from "../readYaml";
import { stringify } from "yaml";
import { one, type Schemas } from "../api/client";
import { ApiError } from "../api/transport";
import { ErrorBox } from "../components/UI";

type IntentFile = Schemas["IntentFile"];

export function intentYaml(
  properties: IntentFile["properties"],
  ruleChecks: boolean,
) {
  return stringify(
    { properties, ...(ruleChecks ? { include_rule_checks: true } : {}) },
    { version: "1.1", aliasDuplicateObjects: false },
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
  const fileInput = useRef<HTMLInputElement>(null);
  const editEpoch = useRef(0);
  async function importFile(file?: File) {
    if (!file) return;
    const version = ++editEpoch.current;
    try {
      const text = await readYamlFile(file);
      if (version !== editEpoch.current) return;
      setDraft(text);
      setError(undefined);
    } catch (err) {
      if (version === editEpoch.current) setError(err);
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
      const result = await one(
        "IntentFile",
        "/semantic/intent-file",
        { source, intent_source: draft },
        ctl.signal,
      );
      if (!ctl.signal.aborted) apply(result);
    } catch (err) {
      if (!ctl.signal.aborted) setError(err);
      if (
        !ctl.signal.aborted &&
        err instanceof ApiError &&
        err.line &&
        panel.current
      ) {
        const offset = draft
          .split("\n")
          .slice(0, err.line - 1)
          .reduce((n, s) => n + s.length + 1, 0);
        panel.current.focus();
        panel.current.setSelectionRange(
          offset,
          draft.indexOf("\n", offset) < 0
            ? draft.length
            : draft.indexOf("\n", offset),
        );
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
          onChange={(e) => {
            editEpoch.current++;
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
      {error != null && <ErrorBox error={error} />}
      {error instanceof ApiError && (
        <p>
          {error.path.join(".")} · {error.line}행
        </p>
      )}
      <div className="action-row">
        <button
          disabled={busy || !ready || !draft.trim()}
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
