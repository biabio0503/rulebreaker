import { useEffect, useState } from "react";
import { api, type Project, type Schemas } from "../api/client";
import { ErrorBox, formatDate } from "./UI";

export function ClonePanel({
  project,
  busy,
  create,
}: {
  project: Project;
  busy: boolean;
  create: (body: Schemas["Create"]) => Promise<void>;
}) {
  const [history, setHistory] = useState<Schemas["RevisionSummary"][]>([]),
    [source, setSource] = useState(project.head_id || ""),
    [name, setName] = useState(project.name + " 복사본"),
    [error, setError] = useState<unknown>(null);
  useEffect(() => {
    const ctrl = new AbortController();
    api
      .history(project.id, ctrl.signal)
      .then(setHistory)
      .catch((e) => {
        if (!ctrl.signal.aborted) setError(e);
      });
    return () => ctrl.abort();
  }, [project.id, project.head_id]);
  return (
    <details className="clone">
      <summary>프로젝트 복제</summary>
      {error != null && <ErrorBox error={error} />}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (source && name.trim())
            void create({ name: name.trim(), clone_revision_id: source });
        }}
      >
        <label className="field">
          복제할 버전
          <select value={source} onChange={(e) => setSource(e.target.value)}>
            {history.map((r) => (
              <option key={r.id} value={r.id}>
                {r.sha256.slice(0, 8)} · {formatDate(r.created_at)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          복제본 이름
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            maxLength={120}
          />
        </label>
        <button disabled={busy || !source || !name.trim()}>
          선택한 버전 복제
        </button>
      </form>
    </details>
  );
}
