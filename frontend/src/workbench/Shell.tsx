import {
  debugReducer,
  debugView,
  initialDebugSelection,
} from "./debugger/selection";
import { PanelSeparator } from "./PanelSeparator";
import {
  useEffect,
  useMemo,
  useRef,
  useReducer,
  useState,
  type CSSProperties,
  type ReactNode,
} from "react";
import { Icon, type IconName } from "../components/UI";
import {
  WorkbenchContext,
  type DocumentTab,
  type Slot,
  type WorkspaceSeed,
} from "./context";
import "./shell.css";

const tabs: [DocumentTab, string, IconName][] = [
  ["editor", "규칙 편집", "studio"],
  ["contracts", "설계 계약", "verify"],
  ["graph", "규칙 그래프", "graph"],
  ["tools", "추가 도구", "layers"],
];
export default function Shell({
  children,
  project,
  revisionId,
  seed,
  home,
  intentDirty,
}: {
  children: ReactNode;
  project: string;
  revisionId?: string;
  seed?: WorkspaceSeed;
  home: () => void;
  intentDirty: (value: boolean) => void;
}) {
  const [slots, setSlots] = useState<Partial<Record<Slot, HTMLElement | null>>>(
    {},
  );
  const refs = useMemo(
    () =>
      Object.fromEntries(
        (
          [
            "files",
            "run",
            "explorer",
            "contracts",
            "graph",
            "tools",
            "inspector",
            "debug",
            "validation",
            "status",
          ] as Slot[]
        ).map((name) => [
          name,
          (node: HTMLDivElement | null) =>
            setSlots((old) =>
              old[name] === node ? old : { ...old, [name]: node },
            ),
        ]),
      ) as Record<Slot, (node: HTMLDivElement | null) => void>,
    [],
  );
  const [tab, setTab] = useState<DocumentTab>("editor");
  const [selection, dispatchDebug] = useReducer(
    debugReducer,
    initialDebugSelection,
  );
  const view = useMemo(() => debugView(selection), [selection]);
  const [explore, setExplore] = useState(() => window.innerWidth >= 1050);
  const [inspect, setInspect] = useState(() => window.innerWidth >= 800);
  const [debug, setDebug] = useState(false);
  const [focus, setFocus] = useState<"editor" | "debug" | null>(null);
  const [viewport, setViewport] = useState({
    width: window.innerWidth,
    height: window.innerHeight,
  });
  const [sizes, setSizes] = useState<{
    left?: number;
    right?: number;
    bottom?: number;
  }>({});
  const narrow = viewport.width < 800;
  const shell = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onResize = () =>
      setViewport({ width: window.innerWidth, height: window.innerHeight });
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  const leftMax = Math.max(176, Math.min(380, viewport.width * 0.24));
  const rightMax = Math.max(248, Math.min(600, viewport.width * 0.38));
  const bottomMax = Math.max(132, viewport.height - 220);
  const left = Math.min(sizes.left ?? 204, leftMax),
    right = Math.min(
      sizes.right ?? Math.max(290, viewport.width * 0.24),
      rightMax,
    ),
    bottom = Math.min(
      sizes.bottom ?? Math.round((viewport.height - 74) * 0.36),
      bottomMax,
    );
  const showExplore = explore && !focus,
    showInspect = inspect && !focus,
    showDebug = (debug && focus !== "editor") || focus === "debug";
  function toggleSide(side: "explore" | "inspect") {
    setFocus(null);
    if (side === "explore") {
      setExplore(!showExplore);
      if (narrow) setInspect(false);
    } else {
      setInspect(!showInspect);
      if (narrow) setExplore(false);
    }
  }
  useEffect(() => {
    if (!narrow || (!showExplore && !showInspect)) return;
    const panel = shell.current?.querySelector<HTMLElement>(
      showInspect ? ".rb-inspector" : ".rb-explorer",
    );
    const trigger =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const controls = () =>
      Array.from(
        panel?.querySelectorAll<HTMLElement>(
          "button:not(:disabled), input:not(:disabled), select:not(:disabled), summary, [tabindex='0']",
        ) ?? [],
      ).filter((el) => el.getClientRects().length);
    controls()[0]?.focus();
    function handle(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setInspect(false);
        setExplore(false);
        trigger?.focus();
      }
      if (e.key === "Tab") {
        const items = controls(),
          first = items[0],
          last = items.at(-1);
        if (
          first &&
          last &&
          ((e.shiftKey && document.activeElement === first) ||
            (!e.shiftKey && document.activeElement === last))
        ) {
          e.preventDefault();
          (e.shiftKey ? last : first).focus();
        }
      }
    }
    document.addEventListener("keydown", handle);
    return () => document.removeEventListener("keydown", handle);
  }, [narrow, showExplore, showInspect]);
  return (
    <WorkbenchContext.Provider
      value={{
        slots,
        tab,
        setTab: (next) => {
          setTab(next);
          setFocus(null);
          if (narrow) {
            setInspect(false);
            setExplore(false);
          }
        },
        seed,
        selectedPath: view.selectedPath,
        selectPath: (path) => dispatchDebug({ type: "explore", path }),
        debug: selection,
        view,
        dispatchDebug,
        intentDirty,
        showDebug: () => {
          setDebug(true);
          setFocus(null);
        },
        showInspector: () => {
          setInspect(true);
          setFocus(null);
          if (narrow) setExplore(false);
        },
      }}
    >
      <div
        className="rb-shell"
        ref={shell}
        style={
          {
            "--explorer-size": left + "px",
            "--inspector-size": right + "px",
            "--debug-size": bottom + "px",
          } as CSSProperties
        }
        data-explore={showExplore}
        data-inspect={showInspect}
        data-debug={showDebug}
        data-focus={focus}
      >
        <header className="rb-toolbar">
          <button className="rb-brand" onClick={home}>
            <img src={new URL("../brand.svg", import.meta.url).href} alt="" />
            RuleBreak
          </button>
          <span className="rb-project" title={project}>
            {project}
          </span>
          <span className="rb-revision" title={revisionId}>
            {revisionId ? "판본 " + revisionId.slice(0, 8) : "첫 저장 전"}
          </span>
          <div className="rb-files" ref={refs.files} />
          <div className="rb-run" ref={refs.run} />
        </header>
        <nav className="rb-activity" aria-label="작업 패널">
          <button title="시작 화면" aria-label="시작 화면" onClick={home}>
            <Icon name="dashboard" />
          </button>
          {(
            [
              [
                "규칙 탐색기",
                "folder",
                showExplore,
                () => toggleSide("explore"),
              ],
              [
                "분석 검사기",
                "verify",
                showInspect,
                () => toggleSide("inspect"),
              ],
              [
                "반례 디버거",
                "replay",
                showDebug,
                () => {
                  setDebug(!showDebug);
                  setFocus(null);
                },
              ],
            ] as const
          ).map(([label, icon, shown, toggle]) => (
            <button
              key={label}
              title={label}
              aria-label={label}
              aria-pressed={shown}
              onClick={toggle}
            >
              <Icon name={icon} />
            </button>
          ))}
        </nav>
        <aside
          className="rb-explorer rb-region"
          aria-label="규칙 탐색기"
          hidden={!showExplore}
        >
          <h2>
            규칙 탐색기
            {narrow && (
              <button onClick={() => toggleSide("explore")}>닫기</button>
            )}
          </h2>
          <div className="rb-scroll" ref={refs.explorer} />
          {!narrow && (
            <PanelSeparator
              label="탐색기 너비"
              axis="x"
              min={156}
              max={Math.floor(leftMax)}
              value={Math.round(left)}
              change={(n) => setSizes((p) => ({ ...p, left: n }))}
            />
          )}
        </aside>
        <main className="rb-center" id="workspace-content" tabIndex={-1}>
          <nav className="rb-tabs" aria-label="편집 문서">
            {tabs.map(([id, label, icon]) => (
              <button
                key={id}
                aria-pressed={tab === id}
                onClick={() => {
                  setTab(id);
                  if (focus === "debug") setFocus(null);
                }}
              >
                <Icon size={14} name={icon} />
                {label}
              </button>
            ))}
            <button
              className="rb-expand"
              aria-label="편집기 집중 모드"
              title="편집기 집중 모드"
              aria-pressed={focus === "editor"}
              onClick={() => setFocus(focus === "editor" ? null : "editor")}
            >
              <Icon name="expand" size={14} />
            </button>
          </nav>
          <div className="rb-document">
            <div hidden={tab !== "editor"}>{children}</div>
            {(["contracts", "graph", "tools"] as const).map((id) => (
              <div key={id} hidden={tab !== id} ref={refs[id]} />
            ))}
          </div>
          <section
            className="rb-debug rb-region"
            aria-label="반례 디버거"
            hidden={!showDebug}
          >
            <h2>
              <Icon name="replay" size={15} />
              반례 디버거
              <button
                className="rb-expand"
                aria-label="반례 재생 집중 모드"
                title="반례 재생 집중 모드"
                aria-pressed={focus === "debug"}
                onClick={() => setFocus(focus === "debug" ? null : "debug")}
              >
                <Icon name="expand" size={14} />
              </button>
            </h2>
            <div className="rb-scroll" ref={refs.debug} />
            {!focus && (
              <PanelSeparator
                label="디버거 높이"
                axis="y"
                reverse
                min={120}
                max={bottomMax}
                value={Math.round(bottom)}
                change={(n) => setSizes((p) => ({ ...p, bottom: n }))}
              />
            )}
          </section>
        </main>
        <aside
          className="rb-inspector rb-region"
          aria-label="분석 검사기"
          hidden={!showInspect}
        >
          <h2>
            <Icon name="layers" size={15} />
            분석 검사기
            {narrow && (
              <button onClick={() => toggleSide("inspect")}>닫기</button>
            )}
          </h2>
          <div className="rb-scroll" ref={refs.inspector} />
          {!narrow && (
            <PanelSeparator
              label="분석 검사기 너비"
              axis="x"
              reverse
              min={230}
              max={Math.floor(rightMax)}
              value={Math.round(right)}
              change={(n) => setSizes((p) => ({ ...p, right: n }))}
            />
          )}
        </aside>
        <footer className="rb-status">
          <span>로컬 워크스페이스</span>
          <div ref={refs.validation} />
          <div ref={refs.status} />
        </footer>
      </div>
    </WorkbenchContext.Provider>
  );
}
