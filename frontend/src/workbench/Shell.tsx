import { useMemo, useState, type ReactNode } from "react";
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
  seed,
  home,
  intentDirty,
}: {
  children: ReactNode;
  project: string;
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
  const [selectedPath, selectPath] = useState<(string | number)[] | null>(null);
  const [explore, setExplore] = useState(() => window.innerWidth >= 1050);
  const [inspect, setInspect] = useState(() => window.innerWidth >= 800);
  const [debug, setDebug] = useState(true);
  return (
    <WorkbenchContext.Provider
      value={{
        slots,
        tab,
        setTab,
        seed,
        selectedPath,
        selectPath,
        intentDirty,
        showDebug: () => setDebug(true),
        showInspector: () => setInspect(true),
      }}
    >
      <div
        className="rb-shell"
        data-explore={explore}
        data-inspect={inspect}
        data-debug={debug}
      >
        <header className="rb-toolbar">
          <button className="rb-brand" onClick={home}>
            <img src={new URL("../brand.svg", import.meta.url).href} alt="" />
            RuleBreak
          </button>
          <span className="rb-project">{project}</span>
          <div className="rb-files" ref={refs.files} />
          <div className="rb-run" ref={refs.run} />
        </header>
        <nav className="rb-activity" aria-label="작업 패널">
          <button title="시작 화면" aria-label="시작 화면" onClick={home}>
            <Icon name="dashboard" />
          </button>
          {(
            [
              ["규칙 탐색기", "folder", explore, setExplore],
              ["분석 검사기", "verify", inspect, setInspect],
              ["반례 디버거", "replay", debug, setDebug],
            ] as const
          ).map(([label, icon, shown, toggle]) => (
            <button
              key={label}
              title={label}
              aria-label={label}
              aria-pressed={shown}
              onClick={() => toggle(!shown)}
            >
              <Icon name={icon} />
            </button>
          ))}
        </nav>
        <aside
          className="rb-explorer rb-region"
          aria-label="규칙 탐색기"
          hidden={!explore}
        >
          <h2>규칙 탐색기</h2>
          <div className="rb-scroll" ref={refs.explorer} />
        </aside>
        <main className="rb-center" id="workspace-content" tabIndex={-1}>
          <nav className="rb-tabs" aria-label="편집 문서">
            {tabs.map(([id, label, icon]) => (
              <button
                key={id}
                aria-pressed={tab === id}
                onClick={() => setTab(id)}
              >
                <Icon size={14} name={icon} />
                {label}
              </button>
            ))}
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
            hidden={!debug}
          >
            <h2>
              <Icon name="replay" size={15} />
              반례 디버거
            </h2>
            <div className="rb-scroll" ref={refs.debug} />
          </section>
        </main>
        <aside
          className="rb-inspector rb-region"
          aria-label="분석 검사기"
          hidden={!inspect}
        >
          <h2>
            <Icon name="layers" size={15} />
            분석 검사기
          </h2>
          <div className="rb-scroll" ref={refs.inspector} />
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
