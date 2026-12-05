import { useCallback, useState } from "react";
import type { RuleModel } from "../api/client";
import { DraftRegistration, usePendingInput } from "./formDrafts";
import RuleExpression, { expressionSymbols } from "./RuleExpression";

type Expression = string | number | boolean;

function combinedGuard(original: Expression | undefined, more: string) {
  return original == null || original === true
    ? more
    : "(" + String(original) + ") and (" + more + ")";
}

export function PlayerTarget({ model, index, onChange }: Props) {
  const action = model.actions[index]!;
  const [name, setName] = useState("target");
  const [otherOnly, setOtherOnly] = useState(false);
  const [accepted, setAccepted] = useState({ name, otherOnly });
  usePendingInput(
    name !== accepted.name || otherOnly !== accepted.otherOnly
      ? "행동·효과에서 플레이어 대상을 추가하거나 입력을 취소해 주세요."
      : null,
  );
  const symbols = expressionSymbols(model, action.params);
  const shadowed =
    Object.hasOwn(model.state, "active_player") ||
    Object.hasOwn(model.contribution, "active_player") ||
    Object.hasOwn(action.params ?? {}, "active_player");
  const available =
    /^[A-Za-z_][A-Za-z0-9_]{0,63}$/.test(name) &&
    !name.startsWith("__") &&
    !Object.hasOwn(action.target_bindings ?? {}, name) &&
    Object.keys(action.target_bindings ?? {}).length < 16 &&
    !Object.hasOwn(symbols, name) &&
    !["and", "or", "not", "true", "false", "True", "False", "None"].includes(
      name,
    ) &&
    Object.keys(action.params ?? {}).length < 4 &&
    model.actors.length > 0 &&
    (!otherOnly || (!shadowed && model.actors.length > 1));
  function add() {
    if (!available) return;
    const updated = structuredClone(model);
    const chosen = updated.actions[index]!;
    chosen.params = {
      ...chosen.params,
      [name]: {
        type: "enum",
        initial: model.actors[0]!,
        values: [...model.actors],
      },
    };
    chosen.target_bindings = { ...chosen.target_bindings, [name]: name };
    if (otherOnly)
      chosen.guard = combinedGuard(chosen.guard, name + " != active_player");
    onChange(updated);
    setAccepted({ name, otherOnly });
  }
  return (
    <fieldset>
      <legend>플레이어 대상</legend>
      <p>선택한 참여자를 같은 이름의 대상 역할과 매개변수로 추가합니다.</p>
      <label>
        대상 플레이어 식별자
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>
        <input
          type="checkbox"
          checked={otherOnly}
          onChange={(e) => setOtherOnly(e.target.checked)}
        />
        다른 플레이어만 대상으로 허용
      </label>
      {otherOnly && shadowed && (
        <p>
          active_player 이름을 사용하는 변수가 있어 자신 제외 조건을 생성할 수
          없습니다.
        </p>
      )}
      <button disabled={!available} onClick={add}>
        플레이어 대상 추가
      </button>
    </fieldset>
  );
}

type Props = {
  model: RuleModel;
  index: number;
  onChange: (model: RuleModel) => void;
};

export function TargetBindings({
  action,
  update,
}: {
  action: RuleModel["actions"][number];
  update: (bindings: Record<string, string> | undefined) => void;
}) {
  const [role, setRole] = useState("");
  const names = Object.keys(action.params ?? {});
  const [param, setParam] = useState("");
  const [acceptedParam, setAcceptedParam] = useState("");
  const selected = names.includes(param) ? param : names[0];
  const bindings = action.target_bindings;
  usePendingInput(
    bindings != null &&
      (role !== "" ||
        selected !== (names.includes(acceptedParam) ? acceptedParam : names[0]))
      ? "행동·효과에서 대상 역할을 추가하거나 입력을 취소해 주세요."
      : null,
  );
  return (
    <fieldset>
      <legend>행동의 대상 역할</legend>
      <label>
        <input
          type="checkbox"
          checked={bindings != null}
          onChange={(e) => {
            update(e.target.checked ? {} : undefined);
            setRole("");
            setParam("");
            setAcceptedParam("");
          }}
        />
        대상 역할 명시
      </label>
      {bindings != null && (
        <>
          {Object.keys(bindings).length === 0 && <p>대상 없음</p>}
          {Object.entries(bindings).map(([name, id]) => (
            <div className="form-row" key={name}>
              <label>
                {name} 역할의 매개변수
                <select
                  value={id}
                  onChange={(e) =>
                    update({ ...bindings, [name]: e.target.value })
                  }
                >
                  {names.map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <button
                onClick={() => {
                  const next = { ...bindings };
                  delete next[name];
                  update(next);
                }}
              >
                {name} 역할 제거
              </button>
            </div>
          ))}
          <div className="form-row">
            <label>
              추가할 역할 이름
              <input value={role} onChange={(e) => setRole(e.target.value)} />
            </label>
            <label>
              연결할 매개변수
              <select
                value={selected ?? ""}
                onChange={(e) => setParam(e.target.value)}
              >
                {names.map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
            <button
              disabled={
                !selected ||
                !/^[A-Za-z_][A-Za-z0-9_]{0,63}$/.test(role) ||
                Object.hasOwn(bindings, role) ||
                Object.keys(bindings).length >= 16
              }
              onClick={() => {
                if (selected) {
                  update({ ...bindings, [role]: selected });
                  setRole("");
                  setAcceptedParam(selected);
                }
              }}
            >
              대상 역할 추가
            </button>
          </div>
        </>
      )}
    </fieldset>
  );
}

export function ActionLimit({ model, index, onChange }: Props) {
  const action = model.actions[index]!;
  const [scope, setScope] = useState<"actor" | "shared">("actor");
  const [limit, setLimit] = useState("1");
  const [reset, setReset] = useState("");
  const [exempt, setExempt] = useState<Expression>(false);
  const [created, setCreated] = useState("");
  const applied = !!created && Object.hasOwn(model.state, created);
  const settings = JSON.stringify([scope, limit, reset, exempt]);
  const [accepted, setAccepted] = useState(settings);
  const [pendingCondition, setPendingCondition] = useState<string | null>(null);
  // The exception builder has its own apply step before the limit can be generated.
  const registerCondition = useCallback(
    (_id: string, message: string | null) => {
      setPendingCondition(message);
    },
    [],
  );
  usePendingInput(
    pendingCondition ??
      (settings !== accepted
        ? "행동·효과에서 횟수 제한을 추가하거나 입력을 취소해 주세요."
        : null),
  );
  const reserved = new Set([
    ...Object.keys(model.state),
    ...Object.keys(model.contribution),
    ...model.actions.flatMap((a) => Object.keys(a.params ?? {})),
  ]);
  const capacity = Number(limit);
  const resetAction = model.actions.find((a) => a.id === reset);
  const available =
    limit.trim() !== "" &&
    Number.isInteger(capacity) &&
    capacity >= 1 &&
    capacity <= 2147483647 &&
    Object.keys(model.state).length < 64 &&
    action.effects.length < 64 &&
    (!reset ||
      (!!resetAction &&
        resetAction.id !== action.id &&
        resetAction.effects.length < 64)) &&
    !!String(exempt).trim() &&
    !applied &&
    !pendingCondition;
  function add() {
    if (!available) return;
    const stem = "count_" + action.id.slice(0, 48);
    let counter = stem;
    for (let i = 2; reserved.has(counter); i++) counter = stem + "_" + i;
    const edited = structuredClone(model);
    edited.state[counter] = {
      type: "int",
      scope,
      initial: 0,
      min: 0,
      max: capacity,
    };
    const rule = edited.actions[index]!;
    const hasException = exempt !== false && exempt !== "false";
    const countGuard = counter + " < " + capacity;
    rule.guard = combinedGuard(
      rule.guard,
      hasException
        ? "(" + String(exempt) + ") or (" + countGuard + ")"
        : countGuard,
    );
    rule.effects.push({
      set: counter,
      value: counter + " + 1",
      if: hasException ? "not (" + String(exempt) + ")" : true,
    });
    if (reset)
      edited.actions
        .find((a) => a.id === reset)!
        .effects.push({ set: counter, value: 0, if: true });
    onChange(edited);
    setCreated(counter);
    setAccepted(settings);
  }
  return (
    <details className="source-compare">
      <summary>행동 횟수 제한</summary>
      <p>
        허용된 행동을 세는 상태 변수와 실행 조건을 추가합니다. 면제된 행동은
        횟수를 소모하지 않습니다.
      </p>
      <fieldset disabled={applied} style={{ display: "contents" }}>
        <div className="form-row">
          <label>
            횟수 기준
            <select
              value={scope}
              onChange={(e) => setScope(e.target.value as typeof scope)}
            >
              <option value="actor">참여자별</option>
              <option value="shared">전체 공유</option>
            </select>
          </label>
          <label>
            허용 횟수
            <input
              type="number"
              min="1"
              max="2147483647"
              value={limit}
              onChange={(e) => setLimit(e.target.value)}
            />
          </label>
          <label>
            다시 사용할 수 있게 하는 행동
            <select value={reset} onChange={(e) => setReset(e.target.value)}>
              <option value="">없음</option>
              {model.actions
                .filter((a) => a.id !== action.id)
                .map((a) => (
                  <option key={a.id}>{a.id}</option>
                ))}
            </select>
          </label>
        </div>
        {scope === "actor" && reset && (
          <p>초기화 행동을 실행한 참여자의 횟수를 되돌립니다.</p>
        )}
        <DraftRegistration.Provider value={registerCondition}>
          <RuleExpression
            label="횟수 제한을 면제할 때"
            value={exempt}
            symbols={expressionSymbols(model, action.params)}
            onChange={setExempt}
          />
        </DraftRegistration.Provider>
        <button disabled={!available} onClick={add}>
          실행 규칙에 횟수 제한 추가
        </button>
      </fieldset>
      {applied && (
        <p>
          횟수 변수 <code>{created}</code>와 연결된 조건·효과를 추가했습니다.
        </p>
      )}
    </details>
  );
}
