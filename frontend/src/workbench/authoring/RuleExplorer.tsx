import { useEffect, useMemo, useState } from "react";
import type { RuleModel, Validation } from "../../api/client";
import { Icon, type IconName } from "../../components/UI";

type Path = (string | number)[];
interface Entry {
  name: string;
  path: Path;
  children?: Entry[];
}
interface Group {
  title: string;
  icon: IconName;
  entries: Entry[];
}

function structure(model: RuleModel): Group[] {
  return [
    {
      title: "상태 변수",
      icon: "box",
      entries: Object.entries(model.state).map(([name, field]) => ({
        name,
        path: ["state", name],
        children: [
          {
            name: "초기값 · " + String(field.initial),
            path: ["state", name, "initial"],
          },
        ],
      })),
    },
    {
      title: "행동 규칙",
      icon: "branch",
      entries: model.actions.map((action, index) => ({
        name: action.id,
        path: ["actions", index, "id"],
        children: [
          { name: "실행 조건", path: ["actions", index, "guard"] },
          ...action.effects.map((effect, i) => ({
            name:
              "효과 " +
              (i + 1) +
              " · " +
              ("set" in effect
                ? effect.set
                : "add_reward" in effect
                  ? "보상"
                  : effect.add_contribution),
            path: ["actions", index, "effects", i],
          })),
        ],
      })),
    },
    {
      title: "모델 검증 조건",
      icon: "verify",
      entries: (model.obligations ?? []).map((prop, i) => ({
        name: prop.id,
        path: ["obligations", i],
      })),
    },
    {
      title: "불변식",
      icon: "verify",
      entries: (model.invariants ?? []).map((value, i) => ({
        name: String(value),
        path: ["invariants", i],
      })),
    },
    {
      title: "종료 조건",
      icon: "layers",
      entries: [
        { name: "terminal", path: ["terminal"] },
        { name: "endpoint", path: ["endpoint"] },
      ],
    },
  ];
}

export function RuleExplorer({
  model,
  validation,
  selected,
  open,
}: {
  model: RuleModel | null;
  validation: Validation | null;
  selected: Path | null;
  open: (path: Path, span?: Validation["spans"][number]) => void;
}) {
  const [query, setQuery] = useState("");
  const [groups, setGroups] = useState<string[]>(["행동 규칙"]);
  const [expanded, setExpanded] = useState<string[]>([]);
  const sections = useMemo(() => (model ? structure(model) : []), [model]);
  const spans = useMemo(
    () =>
      new Map(
        validation?.spans.map((span) => [JSON.stringify(span.path), span]),
      ),
    [validation],
  );
  const selectedKey = JSON.stringify(selected);
  useEffect(() => {
    const current = JSON.parse(selectedKey) as Path | null;
    if (!current) return;
    const matchesPath = (entry: Entry) => {
      const path =
        entry.path[0] === "actions" && entry.path[2] === "id"
          ? entry.path.slice(0, 2)
          : entry.path;
      return path.every((part, i) => current[i] === part);
    };
    const group = sections.find((item) => item.entries.some(matchesPath));
    const entry = group?.entries.find(matchesPath);
    if (group)
      setGroups((old) =>
        old.includes(group.title) ? old : [...old, group.title],
      );
    if (entry?.children && current.length > 2 && current[2] !== "id") {
      const key = JSON.stringify(entry.path);
      setExpanded((old) => (old.includes(key) ? old : [...old, key]));
    }
    // Reopen only when the selection changes; manual collapse remains available.
  }, [selectedKey, sections]);
  const term = query.trim().toLowerCase();
  const matches = (entry: Entry) => entry.name.toLowerCase().includes(term);
  function row(entry: Entry, icon: IconName, nested = false) {
    const key = JSON.stringify(entry.path);
    const action =
      entry.path[0] === "actions" &&
      entry.path.length === 3 &&
      entry.path[2] === "id";
    const ownPath = action ? entry.path.slice(0, 2) : entry.path;
    const active =
      selected && ownPath.every((piece, i) => selected[i] === piece);
    const children = entry.children?.filter(
      (child) => matches(entry) || matches(child),
    );
    const visible = term ? true : expanded.includes(key);
    return (
      <li key={key}>
        <div className={"rb-tree-row" + (active ? " selected" : "")}>
          {children?.length ? (
            <button
              className="rb-tree-twist"
              aria-label={entry.name + " 세부 항목"}
              aria-expanded={visible}
              onClick={() =>
                setExpanded((prev) =>
                  prev.includes(key)
                    ? prev.filter((s) => s !== key)
                    : [...prev, key],
                )
              }
            >
              {visible ? "▾" : "▸"}
            </button>
          ) : null}
          <button
            className={"rb-tree-item" + (nested ? " nested" : "")}
            aria-current={active ? "location" : undefined}
            title={entry.name}
            disabled={!validation}
            onClick={() => open(entry.path, spans.get(key))}
          >
            <Icon name={icon} size={13} />
            <span>{entry.name}</span>
          </button>
        </div>
        {visible && children && (
          <ul className="rb-tree-children">
            {children.map((child) => row(child, "studio", true))}
          </ul>
        )}
      </li>
    );
  }
  return (
    <div className="rb-tree">
      <label className="rb-tree-search">
        <Icon name="hunter" size={13} />
        <input
          aria-label="규칙 탐색기 검색"
          type="search"
          placeholder="이름 검색"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </label>
      {!model ? (
        <p className="rb-tree-empty">
          현재 원문을 검증하면 규칙 목록이 열립니다.
        </p>
      ) : (
        <>
          <div className="rb-tree-root">
            <Icon name="folder" size={15} />
            <strong title={model.id}>{model.id}</strong>
            {!validation && <small>마지막 정상 모델</small>}
          </div>
          {sections.map((group) => {
            const entries = group.entries.filter(
              (entry) => matches(entry) || entry.children?.some(matches),
            );
            if (term && !entries.length) return null;
            const visible = !!term || groups.includes(group.title);
            return (
              <section key={group.title}>
                <button
                  className="rb-tree-group"
                  aria-expanded={visible}
                  onClick={() =>
                    setGroups((prev) =>
                      prev.includes(group.title)
                        ? prev.filter((title) => title !== group.title)
                        : [...prev, group.title],
                    )
                  }
                >
                  <span>{visible ? "▾" : "▸"}</span>
                  {group.title}
                  <small>{entries.length}</small>
                </button>
                {visible && (
                  <ul aria-label={group.title}>
                    {entries.map((entry) => row(entry, group.icon))}
                  </ul>
                )}
                {visible && entries.length === 0 && (
                  <small className="rb-tree-empty">등록한 항목 없음</small>
                )}
              </section>
            );
          })}
          {term &&
            !sections.some((group) =>
              group.entries.some(
                (entry) => matches(entry) || entry.children?.some(matches),
              ),
            ) && <p className="rb-tree-empty">일치하는 항목이 없습니다.</p>}
        </>
      )}
    </div>
  );
}
