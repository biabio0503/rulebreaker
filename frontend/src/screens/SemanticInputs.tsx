import { useEffect, useRef, useState } from "react";
import { readYamlFile } from "../readYaml";
import { stringify } from "yaml";
import { api, one, type Schemas } from "../api/client";
import { ApiError } from "../api/transport";
import { ErrorBox } from "../components/UI";

type Properties = Schemas["IntentFile"]["properties"];

export function intentYaml(properties: Properties) {
  return stringify(
    { properties },
    { version: "1.1", aliasDuplicateObjects: false },
  );
}
export function IntentFileEditor({
  source,
  properties,
  ready,
  apply,
  close,
}: {
  source: string;
  properties: Properties;
  ready: boolean;
  apply: (props: Properties) => void;
  close: () => void;
}) {
  const [draft, setDraft] = useState(() => intentYaml(properties));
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
      if (!ctl.signal.aborted) apply(result.properties);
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

export function ReferenceVersion({
  projectId,
  revisionId,
  onChoose,
  currentSource,
}: {
  projectId?: string;
  revisionId?: string;
  onChoose: (source: string, previous: string) => void;
  currentSource: string;
}) {
  const [versions, setVersions] = useState<Schemas["RevisionSummary"][]>([]);
  const [error, setError] = useState<unknown>();
  const [loading, setLoading] = useState(false);
  const [choice, setChoice] = useState("");
  const active = useRef<AbortController | null>(null);
  useEffect(() => {
    const ctl = new AbortController();
    setLoading(false);
    setError(undefined);
    if (projectId)
      void api
        .history(projectId, ctl.signal)
        .then((rows) => {
          if (!ctl.signal.aborted) setVersions(rows);
        })
        .catch((err) => {
          if (!ctl.signal.aborted) setError(err);
        });
    return () => {
      ctl.abort();
      active.current?.abort();
    };
  }, [projectId, revisionId]);
  if (!versions.length) return error ? <ErrorBox error={error} /> : null;
  async function load() {
    const previous = currentSource;
    const ctl = new AbortController();
    active.current = ctl;
    setLoading(true);
    setError(undefined);
    try {
      const version = await api.revision(choice, ctl.signal);
      if (!ctl.signal.aborted) onChoose(version.source, previous);
    } catch (err) {
      if (!ctl.signal.aborted) setError(err);
    } finally {
      if (!ctl.signal.aborted) setLoading(false);
    }
  }
  return (
    <div className="board-controls">
      <label>
        저장된 기준 버전
        <select
          value={choice}
          disabled={loading}
          onChange={(e) => setChoice(e.target.value)}
        >
          <option value="">버전 선택</option>
          {versions.map((v) => (
            <option key={v.id} value={v.id}>
              {v.created_at} · {v.sha256.slice(0, 8)}
              {v.id === revisionId ? " · 현재 버전" : ""}
            </option>
          ))}
        </select>
      </label>
      <button disabled={loading || !choice} onClick={() => void load()}>
        기준 버전 불러오기
      </button>
      {error != null && <ErrorBox error={error} />}
    </div>
  );
}
