import { useCallback, useEffect, useState } from "react";
import {
  api,
  type Example,
  type Project,
  type Revision,
  type Schemas,
} from "./api/client";
import { ErrorBox, Icon, type IconName } from "./components/UI";
import Dashboard from "./screens/Dashboard";
import Studio from "./screens/Studio";

import { pages, type Page } from "./workspace";
function locationState() {
  const [project = "", view = "dashboard"] = location.hash
    .replace(/^#\/?/, "")
    .split("/");
  return {
    project,
    page: pages.find((p) => p[0] === view)?.[0] ?? ("dashboard" as Page),
  };
}
const livePages: Page[] = ["dashboard", "studio"];
export default function App() {
  const [route, setRoute] = useState(locationState),
    [projects, setProjects] = useState<Project[]>([]),
    [examples, setExamples] = useState<Example[]>([]),
    [revision, setRevision] = useState<Revision | null>(null),
    [runs, setRuns] = useState<Schemas["JobSummary"][]>([]),
    [error, setError] = useState<unknown>(null),
    [connected, setConnected] = useState(false),
    [busy, setBusy] = useState(false),
    [loading, setLoading] = useState(false),
    [attempt, setAttempt] = useState(0),
    [dirty, setDirty] = useState(false);
  const project = projects.find((p) => p.id === route.project) ?? null;
  useEffect(() => {
    const handler = () => setRoute(locationState());
    window.addEventListener("hashchange", handler);
    return () => window.removeEventListener("hashchange", handler);
  }, []);
  useEffect(() => {
    const ctl = new AbortController();
    Promise.all([api.projects(ctl.signal), api.examples(ctl.signal)])
      .then(([p, e]) => {
        setProjects(p);
        setExamples(e);
        setConnected(true);
        setError(null);
      })
      .catch((e) => {
        if (!ctl.signal.aborted) {
          setConnected(false);
          setError(e);
        }
      });
    return () => ctl.abort();
  }, [attempt]);
  const navigate = useCallback(
    (page: Page, key = route.project) => {
      if (dirty && !window.confirm("저장하지 않은 편집을 닫을까요?")) return;
      setDirty(false);
      setError(null);
      location.hash = "/" + key + "/" + page;
    },
    [dirty, route.project],
  );
  useEffect(() => {
    const ctl = new AbortController();
    setRevision(null);
    setRuns([]);
    setDirty(false);
    if (!project) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([
      project.head_id
        ? api.revision(project.head_id, ctl.signal)
        : Promise.resolve(null),
      api.runs(project.id, ctl.signal),
    ])
      .then(([r, history]) => {
        if (!ctl.signal.aborted) {
          setRevision(r);
          setRuns(history);
        }
      })
      .catch((e) => {
        if (!ctl.signal.aborted) setError(e);
      })
      .finally(() => {
        if (!ctl.signal.aborted) setLoading(false);
      });
    return () => ctl.abort();
  }, [project?.id, project?.head_id, attempt]);
  const create = async (body: Schemas["Create"]) => {
    setBusy(true);
    setError(null);
    try {
      const result = await api.create(body);
      setProjects((p) => [result, ...p]);
      navigate("studio", result.id);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };
  const saved = (r: Revision) => {
    setDirty(false);
    setRevision(r);
    setProjects((p) =>
      p.map((v) => (v.id === r.project_id ? { ...v, head_id: r.id } : v)),
    );
  };
  const page =
    project && livePages.includes(route.page) ? route.page : "dashboard";
  const title = pages.find((p) => p[0] === page)?.[1];
  return (
    <div className="app">
      <aside className="sidebar">
        <a
          className="brand"
          href="#//dashboard"
          aria-label="RuleBreak 워크스페이스"
        >
          <span className="brand-mark">
            R<span>/</span>
          </span>
          RuleBreak
        </a>
        <div className="project-select">
          <Icon name="folder" />
          <select
            aria-label="활성 프로젝트"
            value={project?.id || ""}
            onChange={(e) =>
              navigate(e.target.value ? "studio" : "dashboard", e.target.value)
            }
          >
            <option value="">프로젝트 선택</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>
        <nav aria-label="주 탐색">
          {pages.map(([id, label, group], i) => (
            <div key={id}>
              {pages[i - 1]?.[2] !== group && (
                <h2 className="nav-group">{group}</h2>
              )}
              <button
                aria-label={label}
                aria-current={page === id ? "page" : undefined}
                className={"nav-item " + (page === id ? "active" : "")}
                disabled={
                  !livePages.includes(id) || (!project && id !== "dashboard")
                }
                onClick={() => navigate(id)}
              >
                <Icon name={id as IconName} />
                {label}
              </button>
            </div>
          ))}
        </nav>
        <div className="local-foot">
          <Icon name="server" size={16} />
          로컬 워크스페이스
        </div>
      </aside>
      <div className="body">
        <header className="topbar">
          <span>
            <Icon name="folder" size={15} />
            {project?.name || "워크스페이스"}
            <i>/</i>
            <strong>{title}</strong>
          </span>
          <span className={"connection " + (connected ? "online" : "")}>
            <b />
            {connected ? "API 연결됨" : "연결 확인 중"}
          </span>
        </header>
        {error !== null && (
          <div className="global-error">
            <ErrorBox error={error} />
            <button onClick={() => setAttempt((a) => a + 1)}>다시 시도</button>
          </div>
        )}
        {loading ? (
          <main className="canvas" aria-busy="true">
            저장된 규칙을 불러오는 중…
          </main>
        ) : project?.head_id && !revision && page !== "dashboard" ? (
          <main className="canvas">
            <p>저장된 버전을 불러오지 못했습니다.</p>
            <button onClick={() => setAttempt((a) => a + 1)}>
              버전 다시 불러오기
            </button>
          </main>
        ) : page === "studio" && project ? (
          <Studio
            key={project.id + ":" + (revision?.id || "new")}
            project={project}
            revision={revision}
            onSave={saved}
            onDirty={setDirty}
          />
        ) : (
          <Dashboard
            projects={projects}
            examples={examples}
            selected={project}
            revision={revision}
            runs={runs}
            busy={busy}
            create={create}
            open={(key) => navigate("studio", key)}
          />
        )}
      </div>
    </div>
  );
}
