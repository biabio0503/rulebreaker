import { useState } from "react";
import type { RuleModel, Schemas } from "../api/client";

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
  return (
    <label className="field">
      <span>{label}</span>
      <input
        type={numeric ? "number" : "text"}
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
  return (
    <Line
      label={label}
      value={text}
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
function newField(type: Field["type"], scope: Field["scope"] = "actor"): Field {
  if (type === "bool") return { type, scope, initial: false };
  if (type === "int") return { type, scope, initial: 0, min: 0, max: 100 };
  return { type, scope, initial: "idle", values: ["idle", "ready"] };
}
function nextEffect(kind: string, names: string[], ledger: string[]): Effect {
  if (kind === "set")
    return { if: true, set: names[0] || "state", value: true };
  if (kind === "add_contribution")
    return {
      if: true,
      add_contribution: ledger[0] || "contribution",
      value: 1,
    };
  return { if: true, add_reward: 0 };
}
export default function RuleForm({
  model,
  onChange,
}: {
  model: RuleModel;
  onChange: (v: RuleModel) => void;
}) {
  const [tab, setTab] = useState("기본");
  const [active, setActive] = useState(0);
  const edit = (fn: (m: RuleModel) => void) => {
    const draft = structuredClone(model);
    fn(draft);
    onChange(draft);
  };
  const action = model.actions[active],
    names = Object.keys(model.state),
    ledger = Object.keys(model.contribution);
  const actionEdit = (fn: (a: Schemas["Action"]) => void) =>
    edit((m) => {
      const entry = m.actions[active];
      if (entry) fn(entry);
    });
  return (
    <div className="rule-form">
      <div className="form-tabs">
        {["기본", "상태·기여", "행동·효과", "제약"].map((t) => (
          <button
            className={t === tab ? "chosen" : ""}
            key={t}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </div>
      {tab === "기본" && (
        <>
          <Line
            label="규칙 ID"
            value={model.id}
            onChange={(s) =>
              edit((m) => {
                m.id = s;
              })
            }
          />
          <Words
            label="참여자 ID (쉼표 구분)"
            values={model.actors}
            onChange={(v) =>
              edit((m) => {
                m.actors = v;
              })
            }
          />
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
      {tab === "상태·기여" && (
        <>
          <h3>상태 변수</h3>
          {Object.entries(model.state).map(([key, v]) => (
            <fieldset key={key}>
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
          <NameAdd
            title="상태"
            exists={(s) => Object.hasOwn(model.state, s)}
            add={(s) =>
              edit((m) => {
                m.state[s] = newField("bool");
              })
            }
          />
          <h3>기여 원장</h3>
          {Object.entries(model.contribution).map(([key, val]) => (
            <fieldset key={key}>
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
              onChange={(e) => setActive(Number(e.target.value))}
            >
              {model.actions.map((a, i) => (
                <option key={i} value={i}>
                  {a.id}
                </option>
              ))}
            </select>
          </label>
          {action && (
            <div key={active}>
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
                <Line
                  label="실행 조건 (guard)"
                  value={action.guard}
                  onChange={(s) =>
                    actionEdit((a) => {
                      a.guard = s;
                    })
                  }
                />
              </div>
              <Words
                label="허용 참여자 (비우면 전체)"
                values={action.actors || []}
                onChange={(v) =>
                  actionEdit((a) => {
                    a.actors = v.length ? v : null;
                  })
                }
              />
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
                  <fieldset key={key}>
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
                  <fieldset key={j}>
                    <legend>효과 {j + 1}</legend>
                    <label className="field">
                      효과 종류
                      <select
                        value={kind}
                        onChange={(e) =>
                          update(nextEffect(e.target.value, names, ledger))
                        }
                      >
                        <option value="set">상태 설정</option>
                        <option value="add_reward">보상 가산</option>
                        <option value="add_contribution">기여 기록</option>
                      </select>
                    </label>
                    <Line
                      label="적용 조건 (if)"
                      value={ef.if}
                      onChange={(s) => update({ ...ef, if: s })}
                    />
                    {"set" in ef && (
                      <Line
                        label="설정할 상태"
                        value={ef.set}
                        onChange={(s) => update({ ...ef, set: s })}
                      />
                    )}
                    {"add_contribution" in ef && (
                      <Line
                        label="기여 항목"
                        value={ef.add_contribution}
                        onChange={(s) => update({ ...ef, add_contribution: s })}
                      />
                    )}
                    <Line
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
                        actionEdit((a) => {
                          a.effects.splice(j, 1);
                        })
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
                      a.effects.push(nextEffect("add_reward", names, ledger));
                    })
                  }
                >
                  효과 추가
                </button>
                <button
                  onClick={() => {
                    edit((m) => {
                      m.actions.splice(active, 1);
                    });
                    setActive(0);
                  }}
                >
                  행동 제거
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
          <Line
            label="비교 종점"
            value={model.endpoint}
            onChange={(s) =>
              edit((m) => {
                m.endpoint = s;
              })
            }
          />
          <Line
            label="행동 종료 조건"
            value={model.terminal}
            onChange={(s) =>
              edit((m) => {
                m.terminal = s;
              })
            }
          />
          <label className="field">
            불변식 (한 줄에 하나)
            <textarea
              rows={4}
              defaultValue={(model.invariants || []).join("\n")}
              onChange={(e) =>
                edit((m) => {
                  m.invariants = e.target.value.split("\n").filter(Boolean);
                })
              }
            />
          </label>
        </>
      )}
    </div>
  );
}
