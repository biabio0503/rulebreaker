import { useCallback, useEffect, useRef, useState } from "react";
import {
  api,
  type Example,
  type Project,
  type Revision,
  type Schemas,
} from "./api/client";
import { ErrorBox, Icon, type IconName } from "./components/UI";
import Shell from "./workbench/Shell";
import { WorkspaceSlot, type WorkspaceSeed } from "./workbench/context";
import { Welcome } from "./workbench/onboarding/Welcome";
import Dashboard from "./screens/Dashboard";
import Studio from "./screens/Studio";

import Hunter from "./screens/Hunter";
import Replay from "./screens/Replay";
import ReportScreen from "./screens/ReportScreen";
import ReviewScreens from "./screens/ReviewScreens";
import Simulator from "./screens/Simulator";
import {
  emptySelection,
  pages,
  type Page,
  type ScreenProps,
} from "./workspace";
function locationState() {
  const [project = "", view = "welcome"] = location.hash
    .replace(/^#\/?/, "")
    .split("/");
  return {
    project,
    page:
      view === "workspace" || view === "welcome"
        ? (view as Page)
        : (pages.find((p) => p[0] === view.split("?")[0])?.[0] ??
          ("dashboard" as Page)),
  };
}
export default function App() {
  const [route, setRoute] = useState(locationState),
    [projects, setProjects] = useState<Project[]>([]),
    [examples, setExamples] = useState<Example[]>([]),
    [loadedRevision, setRevision] = useState<Revision | null>(null),
    [runs, setRuns] = useState<Schemas["JobSummary"][]>([]),
    [error, setError] = useState<unknown>(null),
    [connected, setConnected] = useState(false),
    [busy, setBusy] = useState(false),
    [loading, setLoading] = useState(false),
    [attempt, setAttempt] = useState(0),
    [dirty, setDirty] = useState(false);
  const [intentDirty, setIntentDirty] = useState(false);
  const seeds = useRef(new Map<string, WorkspaceSeed>());
  const [selection, setSelection] = useState(emptySelection),
    [sourceLine, setSourceLine] = useState<number | null>(null);
  const project = projects.find((p) => p.id === route.project) ?? null;
  const revision =
    project &&
    loadedRevision?.project_id === project.id &&
    loadedRevision.id === project.head_id
      ? loadedRevision
      : null;
  const loaded = useRef(project?.id);
  const studioSave = useRef<{
    revisionId: string;
    projectId: string;
    key: string;
  } | null>(null);
  const studioKey =
    studioSave.current &&
    studioSave.current.revisionId === revision?.id &&
    studioSave.current.projectId === project?.id
      ? studioSave.current.key
      : project?.id + ":" + (revision?.id || "new");
  const savedRevision = useRef<Revision | null>(null);
  const currentHash = useRef(location.hash);
  const content = useRef<HTMLDivElement>(null);
  const dirtyRef = useRef(dirty);
  dirtyRef.current = dirty || intentDirty;
  loaded.current = project?.id;
  useEffect(() => {
    const handler = () => {
      if (location.hash === currentHash.current) return;
      if (
        dirtyRef.current &&
        !window.confirm(
          "저장하지 않은 규칙 또는 내보내지 않은 설계 의도가 있습니다. 변경 내용을 닫을까요?",
        )
      ) {
        history.pushState(
          null,
          "",
          location.pathname + location.search + currentHash.current,
        );
        return;
      }
      currentHash.current = location.hash;
      setDirty(false);
      setIntentDirty(false);
      setRoute(locationState());
    };
    window.addEventListener("hashchange", handler);
    return () => window.removeEventListener("hashchange", handler);
  }, []);
  useEffect(() => {
    if (!dirty && !intentDirty) return;
    const protect = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", protect);
    return () => window.removeEventListener("beforeunload", protect);
  }, [dirty, intentDirty]);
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
      if (page === route.page && key === route.project) return;
      if (
        dirtyRef.current &&
        !window.confirm(
          "저장하지 않은 규칙 또는 내보내지 않은 설계 의도가 있습니다. 변경 내용을 닫을까요?",
        )
      )
        return;
      dirtyRef.current = false;
      setDirty(false);
      setError(null);
      setSourceLine(null);
      location.hash = "/" + key + "/" + page;
      currentHash.current = location.hash;
      setIntentDirty(false);
      setRoute(locationState());
    },
    [dirty, route.page, route.project],
  );
  useEffect(() => {
    const ctl = new AbortController();
    const known =
      project &&
      savedRevision.current?.project_id === project.id &&
      savedRevision.current.id === project.head_id
        ? savedRevision.current
        : null;
    setRevision(known);
    setRuns([]);
    setSelection(emptySelection);
    setDirty(false);
    if (!project) {
      setLoading(false);
      return;
    }
    setLoading(!known);
    Promise.all([
      known
        ? Promise.resolve(known)
        : project.head_id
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
  const createWorkspace = async (
    body: Schemas["Create"],
    seed?: WorkspaceSeed,
  ) => {
    const result = await api.create(body);
    if (seed) seeds.current.set(result.id, seed);
    setProjects((p) => [result, ...p]);
    navigate("workspace", result.id);
  };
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
    if (loaded.current === r.project_id) {
      savedRevision.current = r;
      dirtyRef.current = false;
      setDirty(false);
      setRevision(r);
    }
    setProjects((p) =>
      p.map((v) => (v.id === r.project_id ? { ...v, head_id: r.id } : v)),
    );
  };
  const page =
    project || route.page === "welcome" || route.page === "workspace"
      ? route.page
      : "dashboard";
  const projectId = project?.id;
  useEffect(() => {
    if (page !== "dashboard" || !projectId) return;
    const controller = new AbortController();
    api
      .runs(projectId, controller.signal)
      .then((rows) => {
        if (!controller.signal.aborted) setRuns(rows);
      })
      .catch((cause) => {
        if (!controller.signal.aborted) setError(cause);
      });
    return () => controller.abort();
  }, [page, projectId]);
  const refreshRuns = async () => {
    if (!project) return;
    const rows = await api.runs(project.id);
    if (loaded.current === project.id) setRuns(rows);
  };
  const screen: ScreenProps | null =
    revision && project
      ? {
          page,
          project,
          revision,
          runs,
          selection,
          setSelection,
          navigate,
          onSave: saved,
          refreshRuns,
          jumpToSource: (line) => {
            navigate("studio");
            setSourceLine(line);
          },
        }
      : null;
  const studio = project && (
    <Studio
      key={studioKey}
      project={project}
      revision={revision}
      onSave={(next) => {
        // A save acknowledged by this editor keeps its in-progress analysis inputs.
        // A restored revision, clone or another project still opens its own editor.
        if (
          next.project_id === project.id &&
          (page === "workspace" || next.parent_id === (revision?.id ?? null))
        ) {
          studioSave.current = {
            revisionId: next.id,
            projectId: next.project_id,
            key: studioKey,
          };
        }
        saved(next);
      }}
      onDirty={setDirty}
      sourceLine={sourceLine}
      onSimulate={() => navigate("simulator")}
    />
  );
  const skip = (
    <a
      className="skip-workspace"
      href="#workspace-content"
      onClick={(event) => {
        event.preventDefault();
        document.getElementById("workspace-content")?.focus();
      }}
    >
      작업 영역으로 이동
    </a>
  );
  if (page === "welcome")
    return (
      <>
        {skip}
        <Welcome
          projects={projects}
          examples={examples}
          connected={connected}
          error={error}
          retry={() => setAttempt((a) => a + 1)}
          create={createWorkspace}
          open={(id) => navigate("workspace", id)}
          library={() => navigate("dashboard", "")}
        />
      </>
    );
  if (page === "workspace") {
    if (!project || loading || (project.head_id && !revision))
      return (
        <main className="rb-loading" aria-live="polite">
          {error ? (
            <>
              <ErrorBox error={error} />
              <button onClick={() => setAttempt((a) => a + 1)}>
                다시 시도
              </button>
            </>
          ) : (
            <p>
              {connected && !project
                ? "프로젝트를 찾을 수 없습니다."
                : "프로젝트를 불러오는 중…"}
            </p>
          )}
          <button onClick={() => navigate("welcome", "")}>시작 화면</button>
        </main>
      );
    return (
      <>
        {skip}
        <Shell
          key={studioKey}
          project={project.name}
          revisionId={revision?.id}
          seed={seeds.current.get(project.id)}
          home={() => navigate("welcome", "")}
          intentDirty={setIntentDirty}
        >
          {studio}
          <WorkspaceSlot name="tools">
            <section className="rb-saved-tools">
              <h3>저장 판본 도구</h3>
              <p>저장된 버전에서 시뮬레이션, 보상 비교와 보고서를 엽니다.</p>
              {pages
                .filter(
                  ([id]) =>
                    id !== "dashboard" && id !== "studio" && id !== "graph",
                )
                .map(([id, label]) => (
                  <button
                    key={id}
                    disabled={!revision}
                    onClick={() => navigate(id)}
                  >
                    {label}
                  </button>
                ))}
              <button onClick={() => navigate("dashboard")}>
                프로젝트 관리
              </button>
            </section>
          </WorkspaceSlot>
        </Shell>
      </>
    );
  }
  const title = pages.find((p) => p[0] === page)?.[1];
  return (
    <div className="app">
      <a
        className="skip-workspace"
        href="#workspace-content"
        onClick={(event) => {
          event.preventDefault();
          content.current?.focus();
        }}
      >
        작업 영역으로 이동
      </a>
      <aside className="sidebar">
        <a
          className="brand"
          href="#//dashboard"
          onClick={(e) => {
            e.preventDefault();
            navigate("dashboard", "");
          }}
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
            disabled={busy}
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
                  busy ||
                  (!project && id !== "dashboard") ||
                  (!revision && id !== "dashboard" && id !== "studio")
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
      <div className="body" ref={content} id="workspace-content" tabIndex={-1}>
        <header className="topbar">
          <span>
            <Icon name="folder" size={15} />
            {project?.name || "워크스페이스"}
            <i>/</i>
            <strong>{title}</strong>
          </span>
          <button
            onClick={() =>
              navigate(project ? "workspace" : "welcome", project?.id ?? "")
            }
          >
            {project ? "규칙 디버거 열기" : "시작 화면"}
          </button>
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
          studio
        ) : screen && page === "simulator" ? (
          <Simulator {...screen} />
        ) : screen && page === "hunter" ? (
          <Hunter {...screen} />
        ) : screen && page === "replay" ? (
          <Replay {...screen} />
        ) : screen && page === "report" ? (
          <ReportScreen key={screen.project.id} {...screen} />
        ) : screen && ["graph", "history"].includes(page) ? (
          <ReviewScreens
            key={screen.project.id + screen.revision.id + page}
            {...screen}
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
