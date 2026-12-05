import { useMemo, useState } from "react";
import {
  rows,
  stateEntries,
  value,
  type Frame,
  type Views,
  type Witness,
} from "../../components/explanation/evidence";

export function changeText(before: unknown, after: unknown) {
  if (before === undefined) return "추가";
  if (after === undefined) return "제거";
  if (before === after) return "유지";
  if (typeof before === "number" && typeof after === "number")
    return (after > before ? "+" : "") + String(after - before);
  return "변경";
}

export function StateInspector({
  initial,
  frame,
  atStart,
  witness,
  showObserved,
}: {
  initial?: Views | null;
  frame?: Frame;
  atStart: boolean;
  witness: Witness;
  showObserved: boolean;
}) {
  const [changedOnly, setChangedOnly] = useState(true);
  const [limit, setLimit] = useState(80);
  const [actor, setActor] = useState("");
  const data = useMemo(
    () =>
      atStart
        ? Object.entries(initial ?? {}).flatMap(([actor, view]) =>
            Object.entries(stateEntries(view)).map(([name, after]) => ({
              actor,
              name,
              after,
              before: undefined,
              changed: false,
            })),
          )
        : frame
          ? rows(frame)
          : [],
    [atStart, frame, initial],
  );
  const actors = [...new Set(data.map((row) => row.actor))];
  const actorFilter = actors.includes(actor) ? actor : "";
  const visible = data.filter(
    (row) =>
      (!actorFilter || row.actor === actorFilter) &&
      (atStart || !changedOnly || row.changed),
  );
  return (
    <section className="rb-state" aria-label="상태 검사기">
      <div className="rb-state-head">
        <h3>{atStart ? "초기 상태" : "상태 변화"}</h3>
        {actors.length > 1 && (
          <label>
            주체{" "}
            <select
              value={actorFilter}
              onChange={(ev) => {
                setActor(ev.target.value);
                setLimit(80);
              }}
            >
              <option value="">전체</option>
              {actors.map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
            </select>
          </label>
        )}
        {!atStart && (
          <label>
            <input
              type="checkbox"
              checked={changedOnly}
              onChange={(ev) => {
                setChangedOnly(ev.target.checked);
                setLimit(80);
              }}
            />
            변경된 변수만
          </label>
        )}
      </div>
      {!data.length ? (
        <p>
          {atStart
            ? "기록된 초기 상태가 없습니다."
            : "이 단계의 전후 상태를 확인할 수 없습니다."}
        </p>
      ) : !visible.length ? (
        <p>
          이 수에서 변경된 변수가 없습니다. 전체 값을 보려면 필터를 해제하세요.
        </p>
      ) : (
        <>
          <table
            aria-label={atStart ? "초기 변수 값" : "이전 상태와 이후 상태"}
          >
            <thead>
              <tr>
                {actors.length > 1 && <th scope="col">주체</th>}
                <th scope="col">변수</th>
                {!atStart && <th scope="col">이전</th>}
                <th scope="col">{atStart ? "초기값" : "이후"}</th>
                {!atStart && <th scope="col">변화</th>}
              </tr>
            </thead>
            <tbody>
              {visible.slice(0, limit).map((row) => {
                const field = row.name.startsWith("state.")
                  ? row.name.slice(6)
                  : undefined;
                const bindings = witness.observed;
                const linked =
                  showObserved &&
                  row.actor === witness.actor &&
                  field !== undefined &&
                  bindings &&
                  ((row.before !== undefined &&
                    Object.hasOwn(bindings, "pre_" + field) &&
                    bindings["pre_" + field] === row.before) ||
                    (row.after !== undefined &&
                      Object.hasOwn(bindings, "post_" + field) &&
                      bindings["post_" + field] === row.after));
                return (
                  <tr
                    key={JSON.stringify([row.actor, row.name])}
                    data-observed={Boolean(linked)}
                    data-change={row.changed}
                  >
                    {actors.length > 1 && <td>{row.actor}</td>}
                    <th scope="row">{field ?? row.name}</th>
                    {!atStart && (
                      <td>
                        {row.before === undefined ? "—" : value(row.before)}
                      </td>
                    )}
                    <td>{row.after === undefined ? "—" : value(row.after)}</td>
                    {!atStart && (
                      <td>
                        {changeText(row.before, row.after)}
                        {linked && <span> · 관측 근거</span>}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
          {visible.length > limit && (
            <button onClick={() => setLimit((n) => n + 80)}>
              변수 더 보기 · {limit} / {visible.length}
            </button>
          )}
        </>
      )}
    </section>
  );
}
