import { createPortal } from "react-dom";
import { ApiError } from "../api/transport";
import {
  RuleProblem,
  DraftNumber,
  mayLeaveDraft,
  usePendingInput,
} from "./formDrafts";
import type { ItemPath } from "../formYaml";
import { useEffect, useLayoutEffect, useId, useRef, useState } from "react";
import type { RuleModel, Schemas } from "../api/client";

import RuleExpression, { expressionSymbols } from "./RuleExpression";
import { initialProperty, PropertyEditor } from "./PropertyEditor";
import { GameSetup, PlayerSetup, Outcomes } from "./GameSetup";
import TurnRules from "./TurnRules";
import AdvancedRules from "./AdvancedRules";
import { ActionLimit, PlayerTarget, TargetBindings } from "./ActionRules";
import { sameDomain } from "./FormulaTerms";

type Field = RuleModel["state"][string];
type Effect = Schemas["Action"]["effects"][number];
type Value = string | number | boolean;
function Line({
  label,
  value,
  onChange,
  numeric = false,
}: {
  label: string;
  value: Value;
  onChange: (s: string) => void;
  numeric?: boolean;
}) {
  if (numeric)
    return (
      <DraftNumber
        label={label}
        value={Number(value)}
        onChange={(n) => onChange(String(n))}
      />
    );
  return (
    <label className="field">
      <span>{label}</span>
      <input
        type="text"
        value={String(value)}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}
function Words({
  label,
  values,
  onChange,
}: {
  label: string;
  values: string[];
  onChange: (v: string[]) => void;
}) {
  const [text, setText] = useState(values.join(", "));
  // Keep separators during typing and reflect undo, re-import or another editor's edit.
  const displayed = text
    .split(",")
    .map((v) => v.trim())
    .filter(Boolean);
  const consistent = JSON.stringify(displayed) === JSON.stringify(values);
  if (!consistent) setText(values.join(", "));
  return (
    <Line
      label={label}
      value={consistent ? text : values.join(", ")}
      onChange={(s) => {
        setText(s);
        onChange(
          s
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean),
        );
      }}
    />
  );
}
function EnumEditor({
  name,
  domain,
  onChange,
}: {
  name: string;
  domain: Schemas["EnumField"];
  onChange: (next: Schemas["EnumField"]) => void;
}) {
  return (
    <>
      <Words
        label={name + " 가능한 값"}
        values={domain.values}
        onChange={(values) => {
          const labels = Object.fromEntries(
            Object.entries(domain.labels || {}).filter(([key]) =>
              values.includes(key),
            ),
          );
          onChange({ ...domain, values, labels });
        }}
      />
      <Line
        label={name + " 초기값"}
        value={domain.initial}
        onChange={(initial) => onChange({ ...domain, initial })}
      />
      <details>
        <summary>{name} 표시 이름</summary>
        {domain.values.map((key) => (
          <Line
            key={key}
            label={name + " · " + key + " 표시 이름"}
            value={
              domain.labels && Object.hasOwn(domain.labels, key)
                ? (domain.labels[key] ?? "")
                : ""
            }
            onChange={(label) => {
              const labels = { ...domain.labels, [key]: label };
              if (!label) delete labels[key];
              onChange({ ...domain, labels });
            }}
          />
        ))}
      </details>
    </>
  );
}
function Domain({
  name,
  range,
  onChange,
}: {
  name: string;
  range: Schemas["Range"];
  onChange: (v: Schemas["Range"]) => void;
}) {
  return (
    <div className="form-row">
      {(["initial", "min", "max"] as const).map((k, i) => (
        <Line
          key={k}
          label={name + " " + ["초기값", "최소", "최대"][i]}
          value={range[k]}
          numeric
          onChange={(v) => onChange({ ...range, [k]: Number(v) })}
        />
      ))}
    </div>
  );
}
function NameAdd({
  title,
  exists,
  add,
}: {
  title: string;
  exists: (v: string) => boolean;
  add: (v: string) => void;
}) {
  const [name, set] = useState("");
  usePendingInput(
    name ? title + " 이름을 추가하거나 입력을 지워 주세요." : null,
  );
  return (
    <div className="add-field">
      <input
        aria-label={title + " 이름"}
        placeholder="새 식별자"
        value={name}
        onChange={(e) => set(e.target.value)}
      />
      <button
        disabled={
          !/^[A-Za-z_][A-Za-z0-9_]{0,63}$/.test(name) ||
          exists(name) ||
          name.startsWith("__")
        }
        onClick={() => {
          add(name);
          set("");
        }}
      >
        {title} 추가
      </button>
    </div>
  );
}
function copyId(name: string, existing: string[]) {
  const stem = name.slice(0, 55) + "_copy";
  let candidate = stem;
  for (let n = 2; existing.includes(candidate); n++) candidate = stem + n;
  return candidate;
}
function newField(type: Field["type"], scope: Field["scope"] = "actor"): Field {
  if (type === "bool") return { type, scope, initial: false };
  if (type === "int") return { type, scope, initial: 0, min: 0, max: 100 };
  return { type, scope, initial: "idle", values: ["idle", "ready"] };
}
function effectValue(ef: Effect) {
  return "add_reward" in ef ? ef.add_reward : ef.value;
}
function effectDomain(ef: Effect, model: RuleModel) {
  return ("set" in ef && model.state[ef.set]) || { type: "int" as const };
}
function nextEffect(
  kind: string,
  model: RuleModel,
  previous?: Effect,
  target?: string,
): Effect {
  const condition = previous?.if ?? true;
  const key = target ?? Object.keys(model.state)[0] ?? "";
  const domain = model.state[key];
  const resultDomain =
    kind === "set" && domain ? domain : { type: "int" as const };
  const value =
    previous && sameDomain(effectDomain(previous, model), resultDomain)
      ? effectValue(previous)
      : kind === "set" && domain
        ? domain.type === "enum"
          ? JSON.stringify(domain.initial)
          : domain.initial
        : 0;
  if (kind === "set") return { if: condition, set: key, value };
  if (kind === "add_contribution")
    return {
      if: condition,
      add_contribution: Object.keys(model.contribution)[0]!,
      value,
    };
  return { if: condition, add_reward: value };
}
export default function RuleForm({
  model,
  onChange,
  focusPath,
  pendingHint,
  issue,
}: {
  model: RuleModel;
  focusPath?: (string | number)[] | null;
  pendingHint?: string;
  issue?: ApiError | null;
  onChange: (v: RuleModel, removed?: ItemPath) => void;
}) {
  const tabs: Record<string, string> = {
    state: "상태·기여",
    contribution: "상태·기여",
    setup: "초기 배치",
    actions: "행동·효과",
    terminal: "제약",
    normal_actions: "제약",
    context: "제약",
    endpoint: "제약",
    invariants: "제약",
    outcomes: "승패·종료",
    obligations: "검증 조건",
    normal_paths: "고급",
  };
  const [tab, setTab] = useState(tabs[String(focusPath?.[0])] ?? "기본");
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!focusPath || !root.current) return;
    for (let n = focusPath.length; n > 0; n--) {
      const exact = JSON.stringify(focusPath.slice(0, n));
      const group = Array.from(
        root.current.querySelectorAll<HTMLElement>("[data-model-path]"),
      ).find((el) => el.dataset.modelPath === exact);
      if (!group) continue;
      const input = group.querySelector<HTMLElement>(
        "input,select,textarea,button",
      );
      input?.focus({ preventScroll: true });
      group.scrollIntoView({ block: "nearest" });
      break;
    }
  }, [focusPath]);
  const [fieldType, setFieldType] = useState<Field["type"] | "owner">("bool");
  const [owner, setOwner] = useState("");
  const [fieldScope, setFieldScope] = useState<Field["scope"]>("actor");
  const [active, setActive] = useState(
    focusPath?.[0] === "actions" && typeof focusPath[1] === "number"
      ? focusPath[1]
      : 0,
  );
  const [issueGroup, setIssueGroup] = useState<HTMLElement | null>(null);
  const issueId = useId();
  useLayoutEffect(() => {
    const nodes = Array.from(
      root.current?.querySelectorAll<HTMLElement>("[data-model-path]") ?? [],
    );
    let group: HTMLElement | undefined;
    if (issue) {
      for (let n = issue.path.length; n > 0 && !group; n--) {
        group = nodes.find(
          (el) =>
            el.dataset.modelPath === JSON.stringify(issue.path.slice(0, n)),
        );
      }
    }
    setIssueGroup(group ?? null);
    if (!group || !issue) return;
    const controls = group.querySelectorAll<HTMLElement>(
      "input, textarea, select",
    );
    const input = controls.length === 1 ? controls[0] : null;
    input?.setAttribute("aria-invalid", "true");
    input?.setAttribute("aria-describedby", issueId);
    return () => {
      input?.removeAttribute("aria-invalid");
      input?.removeAttribute("aria-describedby");
    };
  }, [issue, issueId, tab, active, model]);
  const problem = issue ? (
    <div id={issueId}>
      <RuleProblem error={issue} />
    </div>
  ) : null;
  const edit = (fn: (m: RuleModel) => void, removed?: ItemPath) => {
    const draft = structuredClone(model);
    fn(draft);
    onChange(draft, removed);
  };
  const action = model.actions[active],
    names = Object.keys(model.state),
    ledger = Object.keys(model.contribution);
  const symbols = expressionSymbols(model);
  const actionSymbols = expressionSymbols(model, action?.params);
  const actionEdit = (fn: (a: Schemas["Action"]) => void, removed?: ItemPath) =>
    edit((m) => {
      const entry = m.actions[active];
      if (entry) fn(entry);
    }, removed);
  return (
    <div className="rule-form" ref={root}>
      <div className="form-tabs">
        {[
          "기본",
          "상태·기여",
          "초기 배치",
          "턴·라운드",
          "행동·효과",
          "제약",
          "승패·종료",
          "검증 조건",
          "고급",
        ].map((t) => (
          <button
            className={t === tab ? "chosen" : ""}
            key={t}
            onClick={() => {
              if (t !== tab && mayLeaveDraft(pendingHint)) setTab(t);
            }}
          >
            {t}
          </button>
        ))}
      </div>
      {problem && (issueGroup ? createPortal(problem, issueGroup) : problem)}
      {tab === "기본" && (
        <>
          <div data-model-path='["id"]'>
            <Line
              label="규칙 ID"
              value={model.id}
              onChange={(s) =>
                edit((m) => {
                  m.id = s;
                })
              }
            />
          </div>
          <div data-model-path='["actors"]'>
            <Words
              label="참여자 ID (쉼표 구분)"
              values={model.actors}
              onChange={(v) =>
                edit((m) => {
                  m.actors = v;
                })
              }
            />
          </div>
          <GameSetup model={model} onChange={onChange} />
          <h3>보상 범위</h3>
          <Domain
            name="보상"
            range={model.reward}
            onChange={(v) =>
              edit((m) => {
                m.reward = v;
              })
            }
          />
        </>
      )}
      {tab === "턴·라운드" && <TurnRules model={model} onChange={onChange} />}
      {tab === "초기 배치" && <PlayerSetup model={model} onChange={onChange} />}
      {tab === "승패·종료" && <Outcomes model={model} onChange={onChange} />}
      {tab === "상태·기여" && (
        <>
          <h3>상태 변수</h3>
          {Object.entries(model.state).map(([key, v]) => (
            <fieldset
              data-model-path={JSON.stringify(["state", key])}
              key={key}
            >
              <legend>{key}</legend>
              <div className="form-row">
                <label className="field">
                  타입
                  <select
                    value={v.type}
                    onChange={(e) =>
                      edit((m) => {
                        m.state[key] = newField(
                          e.target.value as Field["type"],
                          v.scope,
                        );
                      })
                    }
                  >
                    <option>bool</option>
                    <option>int</option>
                    <option>enum</option>
                  </select>
                </label>
                <label className="field">
                  적용 범위
                  <select
                    value={v.scope}
                    onChange={(e) =>
                      edit((m) => {
                        m.state[key] = {
                          ...v,
                          scope:
                            e.target.value === "shared" ? "shared" : "actor",
                        };
                      })
                    }
                  >
                    <option value="actor">참여자별</option>
                    <option value="shared">전체 공유</option>
                  </select>
                </label>
              </div>
              {v.type === "bool" ? (
                <label className="check">
                  <input
                    type="checkbox"
                    checked={v.initial}
                    onChange={(e) =>
                      edit((m) => {
                        m.state[key] = { ...v, initial: e.target.checked };
                      })
                    }
                  />
                  초기값 true
                </label>
              ) : v.type === "int" ? (
                <Domain
                  name={key}
                  range={v}
                  onChange={(r) =>
                    edit((m) => {
                      m.state[key] = { ...v, ...r };
                    })
                  }
                />
              ) : (
                <EnumEditor
                  name={key}
                  domain={v}
                  onChange={(domain) =>
                    edit((m) => {
                      m.state[key] = { ...v, ...domain };
                    })
                  }
                />
              )}
              <button
                onClick={() =>
                  edit((m) => {
                    m.state[copyId(key, Object.keys(m.state))] =
                      structuredClone(v);
                  })
                }
              >
                {key} 복제
              </button>
              <button
                className="text-btn"
                onClick={() =>
                  edit((m) => {
                    delete m.state[key];
                  })
                }
              >
                {key} 제거
              </button>
            </fieldset>
          ))}
          <div className="form-row">
            <label>
              새 상태 타입
              <select
                value={fieldType}
                onChange={(e) =>
                  setFieldType(e.target.value as typeof fieldType)
                }
              >
                <option value="bool">bool</option>
                <option value="int">int</option>
                <option value="enum">enum</option>
                <option value="owner">객체 소유자</option>
              </select>
            </label>
            <label>
              새 상태 적용 범위
              <select
                disabled={fieldType === "owner"}
                value={fieldType === "owner" ? "shared" : fieldScope}
                onChange={(e) =>
                  setFieldScope(e.target.value as Field["scope"])
                }
              >
                <option value="actor">참여자별</option>
                <option value="shared">전체 공유</option>
              </select>
            </label>
          </div>
          {fieldType === "owner" && (
            <label>
              초기 소유자
              <select
                value={
                  model.actors.includes(owner) ? owner : (model.actors[0] ?? "")
                }
                onChange={(e) => setOwner(e.target.value)}
              >
                {model.actors.map((a) => (
                  <option key={a}>{a}</option>
                ))}
              </select>
            </label>
          )}
          <NameAdd
            title="상태"
            exists={(s) => Object.hasOwn(model.state, s)}
            add={(s) =>
              edit((m) => {
                m.state[s] =
                  fieldType === "owner"
                    ? {
                        type: "enum",
                        scope: "shared",
                        values: [...m.actors],
                        initial: m.actors.includes(owner)
                          ? owner
                          : (m.actors[0] ?? ""),
                      }
                    : newField(fieldType, fieldScope);
              })
            }
          />
          <h3>기여 원장</h3>
          {Object.entries(model.contribution).map(([key, val]) => (
            <fieldset
              data-model-path={JSON.stringify(["contribution", key])}
              key={key}
            >
              <legend>{key}</legend>
              <Domain
                name={key}
                range={val}
                onChange={(r) =>
                  edit((m) => {
                    m.contribution[key] = r;
                  })
                }
              />
              <button
                className="text-btn"
                onClick={() =>
                  edit((m) => {
                    delete m.contribution[key];
                  })
                }
              >
                {key} 제거
              </button>
            </fieldset>
          ))}
          <NameAdd
            title="기여"
            exists={(s) => Object.hasOwn(model.contribution, s)}
            add={(s) =>
              edit((m) => {
                m.contribution[s] = { initial: 0, min: 0, max: 100 };
              })
            }
          />
        </>
      )}
      {tab === "행동·효과" && (
        <>
          <label className="field">
            행동 선택
            <select
              value={active}
              onChange={(e) => {
                if (mayLeaveDraft(pendingHint))
                  setActive(Number(e.target.value));
              }}
            >
              {model.actions.map((a, i) => (
                <option key={i} value={i}>
                  {a.id}
                </option>
              ))}
            </select>
          </label>
          {action && (
            <div
              key={active}
              data-model-path={JSON.stringify(["actions", active])}
            >
              <div className="form-row">
                <Line
                  label="행동 ID"
                  value={action.id}
                  onChange={(s) =>
                    actionEdit((a) => {
                      a.id = s;
                    })
                  }
                />
                <RuleExpression
                  symbols={actionSymbols}
                  label="실행 조건 (guard)"
                  value={action.guard}
                  onChange={(s) =>
                    actionEdit((a) => {
                      a.guard = s;
                    })
                  }
                />
              </div>
              <Line
                label="행동 설명"
                value={action.description ?? ""}
                onChange={(description) =>
                  actionEdit((a) => {
                    a.description = description || null;
                  })
                }
              />
              <Words
                label="허용 참여자 (비우면 전체)"
                values={action.actors || []}
                onChange={(v) =>
                  actionEdit((a) => {
                    a.actors = v.length ? v : null;
                  })
                }
              />
              <TargetBindings
                action={action}
                update={(bindings) =>
                  actionEdit((a) => {
                    if (bindings === undefined) delete a.target_bindings;
                    else a.target_bindings = bindings;
                  })
                }
              />
              <PlayerTarget model={model} index={active} onChange={onChange} />
              <h3>행동 매개변수</h3>
              {Object.entries(action.params || {}).map(([key, field]) => {
                const update = (
                  domain:
                    | Schemas["BoolField"]
                    | Schemas["IntField"]
                    | Schemas["EnumField"],
                ) =>
                  actionEdit((a) => {
                    a.params = { ...a.params, [key]: domain };
                  });
                return (
                  <fieldset
                    data-model-path={JSON.stringify([
                      "actions",
                      active,
                      "params",
                      key,
                    ])}
                    key={key}
                  >
                    <legend>{key}</legend>
                    <label className="field">
                      {key} 타입
                      <select
                        value={field.type}
                        onChange={(e) => {
                          const t = e.target.value;
                          update(
                            t === "int"
                              ? { type: "int", initial: 0, min: 0, max: 10 }
                              : t === "enum"
                                ? {
                                    type: "enum",
                                    values: ["idle", "ready"],
                                    initial: "idle",
                                  }
                                : { type: "bool", initial: false },
                          );
                        }}
                      >
                        <option>bool</option>
                        <option>int</option>
                        <option>enum</option>
                      </select>
                    </label>
                    {field.type === "int" ? (
                      <Domain
                        name={key}
                        range={field}
                        onChange={(r) => update({ ...field, ...r })}
                      />
                    ) : field.type === "enum" ? (
                      <EnumEditor name={key} domain={field} onChange={update} />
                    ) : (
                      <label className="check">
                        <input
                          type="checkbox"
                          checked={field.initial}
                          onChange={(e) =>
                            update({ ...field, initial: e.target.checked })
                          }
                        />
                        {key} 초기값 true
                      </label>
                    )}
                    <button
                      onClick={() =>
                        actionEdit((a) => {
                          if (a.params) delete a.params[key];
                          if (a.target_bindings)
                            a.target_bindings = Object.fromEntries(
                              Object.entries(a.target_bindings).filter(
                                ([, param]) => param !== key,
                              ),
                            );
                        })
                      }
                    >
                      매개변수 제거
                    </button>
                  </fieldset>
                );
              })}
              <NameAdd
                title="매개변수"
                exists={(s) => Object.hasOwn(action.params || {}, s)}
                add={(s) =>
                  actionEdit((a) => {
                    a.params = {
                      ...a.params,
                      [s]: { type: "bool", initial: false },
                    };
                  })
                }
              />
              <ActionLimit model={model} index={active} onChange={onChange} />
              <h3>효과</h3>
              {action.effects.map((ef, j) => {
                const kind =
                  "set" in ef
                    ? "set"
                    : "add_reward" in ef
                      ? "add_reward"
                      : "add_contribution";
                const update = (val: Effect) =>
                  actionEdit((a) => {
                    a.effects[j] = val;
                  });
                return (
                  <fieldset
                    data-model-path={JSON.stringify([
                      "actions",
                      active,
                      "effects",
                      j,
                    ])}
                    key={j}
                  >
                    <legend>효과 {j + 1}</legend>
                    <label className="field">
                      효과 종류
                      <select
                        value={kind}
                        onChange={(e) =>
                          update(nextEffect(e.target.value, model, ef))
                        }
                      >
                        <option value="set" disabled={!names.length}>
                          상태 설정
                        </option>
                        <option value="add_reward">보상 가산</option>
                        <option value="add_contribution">기여 기록</option>
                      </select>
                    </label>
                    <RuleExpression
                      symbols={actionSymbols}
                      label="적용 조건 (if)"
                      value={ef.if}
                      onChange={(s) => update({ ...ef, if: s })}
                    />
                    {"set" in ef && (
                      <label className="field">
                        설정할 상태
                        <select
                          value={ef.set}
                          onChange={(e) =>
                            update(nextEffect("set", model, ef, e.target.value))
                          }
                        >
                          {names.map((k) => (
                            <option key={k}>{k}</option>
                          ))}
                        </select>
                      </label>
                    )}
                    {"add_contribution" in ef && (
                      <label className="field">
                        기여 항목
                        <select
                          value={ef.add_contribution}
                          onChange={(e) =>
                            update({ ...ef, add_contribution: e.target.value })
                          }
                        >
                          {ledger.map((k) => (
                            <option key={k}>{k}</option>
                          ))}
                        </select>
                      </label>
                    )}
                    <RuleExpression
                      symbols={actionSymbols}
                      domain={
                        "set" in ef
                          ? (model.state[ef.set] ?? { type: "int" })
                          : { type: "int" }
                      }
                      label={"효과 " + (j + 1) + " 값"}
                      value={"add_reward" in ef ? ef.add_reward : ef.value}
                      onChange={(s) =>
                        update(
                          "add_reward" in ef
                            ? { ...ef, add_reward: s }
                            : { ...ef, value: s },
                        )
                      }
                    />
                    <button
                      className="text-btn"
                      onClick={() =>
                        actionEdit(
                          (a) => {
                            a.effects.splice(j, 1);
                          },
                          ["actions", active, "effects", j],
                        )
                      }
                    >
                      효과 제거
                    </button>
                  </fieldset>
                );
              })}
              <div className="action-row">
                <button
                  onClick={() =>
                    actionEdit((a) => {
                      a.effects.push(nextEffect("add_reward", model));
                    })
                  }
                >
                  효과 추가
                </button>
                <button
                  onClick={() => {
                    if (!mayLeaveDraft(pendingHint)) return;
                    edit(
                      (m) => {
                        m.actions.splice(active, 1);
                      },
                      ["actions", active],
                    );
                    setActive(0);
                  }}
                >
                  행동 제거
                </button>
                <button
                  onClick={() => {
                    if (!mayLeaveDraft(pendingHint)) return;
                    edit((m) => {
                      m.actions.push({
                        ...structuredClone(action),
                        id: copyId(
                          action.id,
                          m.actions.map((a) => a.id),
                        ),
                      });
                    });
                    setActive(model.actions.length);
                  }}
                >
                  행동 복제
                </button>
              </div>
            </div>
          )}
          <NameAdd
            title="행동"
            exists={(s) => model.actions.some((a) => a.id === s)}
            add={(s) => {
              edit((m) => {
                m.actions.push({ id: s, guard: true, effects: [] });
              });
              setActive(model.actions.length);
            }}
          />
        </>
      )}
      {tab === "검증 조건" && (
        <>
          <p>
            게임 규칙이 지켜야 할 조건을 정의하세요. 규칙 검증 V2에서 이 조건을
            위반하는 행동 순서를 찾습니다.
          </p>
          {(model.obligations ?? []).map((p, i) => (
            <fieldset
              data-model-path={JSON.stringify(["obligations", i])}
              key={i}
            >
              <legend>{p.id}</legend>
              <Line
                label="검증 조건 ID"
                value={p.id}
                onChange={(id) =>
                  edit((m) => {
                    m.obligations![i] = { ...p, id };
                  })
                }
              />
              <PropertyEditor
                p={p}
                model={model}
                update={(v) =>
                  edit((m) => {
                    m.obligations![i] = v;
                  })
                }
              />
              <button
                onClick={() =>
                  edit(
                    (m) => {
                      m.obligations!.splice(i, 1);
                    },
                    ["obligations", i],
                  )
                }
              >
                검증 조건 제거
              </button>
            </fieldset>
          ))}
          <button
            disabled={(model.obligations?.length ?? 0) >= 64}
            onClick={() =>
              edit((m) => {
                const list = m.obligations ?? [];
                let index = 1;
                while (list.some((p) => p.id === "rule_" + index)) index++;
                m.obligations = [...list, initialProperty("rule_" + index)];
              })
            }
          >
            검증 조건 추가
          </button>
        </>
      )}
      {tab === "고급" && <AdvancedRules model={model} onChange={onChange} />}
      {tab === "제약" && (
        <>
          <Words
            label="정상 행동 ID"
            values={model.normal_actions}
            onChange={(v) =>
              edit((m) => {
                m.normal_actions = v;
              })
            }
          />
          <Words
            label="비교할 최종 상태 필드"
            values={model.context || []}
            onChange={(v) =>
              edit((m) => {
                m.context = v;
              })
            }
          />
          <RuleExpression
            symbols={symbols}
            label="비교 종점"
            value={model.endpoint}
            onChange={(s) =>
              edit((m) => {
                m.endpoint = s;
              })
            }
          />
          <RuleExpression
            symbols={symbols}
            label="행동 종료 조건"
            value={model.terminal}
            onChange={(s) =>
              edit((m) => {
                m.terminal = s;
              })
            }
          />
          <h3>상태 불변식</h3>
          {model.invariants?.map((value, i) => (
            <fieldset
              data-model-path={JSON.stringify(["invariants", i])}
              key={i}
            >
              <legend>불변식 {i + 1}</legend>
              <RuleExpression
                label={"항상 성립할 식 " + (i + 1)}
                value={value}
                symbols={symbols}
                onChange={(next) =>
                  edit((m) => {
                    m.invariants![i] = next;
                  })
                }
              />
              <button
                onClick={() =>
                  edit(
                    (m) => {
                      m.invariants!.splice(i, 1);
                    },
                    ["invariants", i],
                  )
                }
              >
                불변식 제거
              </button>
            </fieldset>
          ))}
          <button
            onClick={() =>
              edit((m) => {
                m.invariants = [...(m.invariants ?? []), true];
              })
            }
          >
            불변식 추가
          </button>
        </>
      )}
    </div>
  );
}
