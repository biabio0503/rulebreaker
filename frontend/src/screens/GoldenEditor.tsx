import { useState } from "react";
import type { RuleModel, Schemas } from "../api/client";
import { Empty, Icon, Panel } from "../components/UI";
import { DomainInput } from "../components/DomainInput";
import type { Move } from "../workspace";

type Golden = Schemas["Golden"];
function makeMove(
  model: RuleModel,
  actor: string,
  actionId?: string,
): Move | null {
  const actions = model.actions.filter(
      (a) => !a.actors || a.actors.includes(actor),
    ),
    action = actions.find((a) => a.id === actionId) || actions[0];
  return action
    ? {
        actor,
        action: action.id,
        params: Object.fromEntries(
          Object.entries(action.params || {}).map(([k, v]) => [k, v.initial]),
        ),
      }
    : null;
}
export default function GoldenEditor({
  rows,
  model,
  disabled,
  onChange,
}: {
  rows: Golden[];
  model: RuleModel | null;
  disabled: boolean;
  onChange: (rows: Golden[]) => void;
}) {
  const [selected, setSelected] = useState<number | null>(null),
    [undo, setUndo] = useState<{ row: Golden; index: number } | null>(null);
  const selectedRow = selected === null ? null : rows[selected],
    first = model?.actors[0] || "",
    actor = selectedRow?.actor || first;
  const edit = (fn: (g: Golden) => void) => {
    if (selected === null) return;
    const next = structuredClone(rows);
    const g = next[selected];
    if (g) {
      fn(g);
      onChange(next);
    }
  };
  const add = () => {
    if (!model) return;
    let n = rows.length + 1;
    while (rows.some((g) => g.id === "scenario-" + n)) n++;
    const record: Golden = {
      id: "scenario-" + n,
      intent: "",
      actor: first,
      actions: [],
      expected: {
        allowed: [],
        reward: model.reward.initial,
        contribution: Object.fromEntries(
          Object.entries(model.contribution).map(([k, v]) => [k, v.initial]),
        ),
        state: {},
      },
    };
    onChange([...rows, record]);
    setSelected(rows.length);
  };
  const remove = () => {
    if (
      !selectedRow ||
      selected === null ||
      !window.confirm(
        "이 시나리오를 편집 목록에서 제거할까요? 새 버전을 저장해야 반영됩니다.",
      )
    )
      return;
    setUndo({ row: selectedRow, index: selected });
    onChange(rows.filter((_, i) => i !== selected));
    setSelected(null);
  };
  return (
    <Panel
      title="실행 시나리오"
      trail={
        <div className="action-row">
          <span className="count">{rows.length}</span>
          <button
            disabled={disabled || !model || rows.length >= 128}
            onClick={add}
          >
            시나리오 추가
          </button>
        </div>
      }
    >
      {rows.length ? (
        rows.map((g, i) => (
          <div className="scenario" key={i}>
            <Icon name="verify" size={15} />
            <div className="grow">
              <strong>{g.id || "ID 입력 필요"}</strong>
              <small>{g.intent || "시나리오의 목적을 입력하세요."}</small>
            </div>
            <button
              disabled={disabled || !model}
              onClick={() => setSelected(i === selected ? null : i)}
              aria-label={g.id + " 편집"}
            >
              {i === selected ? "닫기" : "편집"}
            </button>
          </div>
        ))
      ) : (
        <Empty title="실행 시나리오가 없습니다">
          시뮬레이터에서 재생할 행동과 기대 결과를 지정하세요.
        </Empty>
      )}
      {undo && (
        <button
          onClick={() => {
            const next = rows.slice();
            next.splice(undo.index, 0, undo.row);
            onChange(next);
            setUndo(null);
          }}
        >
          시나리오 제거 되돌리기
        </button>
      )}
      {model && selectedRow && (
        <fieldset className="golden-form" disabled={disabled}>
          <legend>설계자가 정한 기대 결과</legend>
          <div className="form-row">
            <label className="field">
              시나리오 ID
              <input
                value={selectedRow.id}
                maxLength={120}
                onChange={(e) =>
                  edit((g) => {
                    g.id = e.target.value;
                  })
                }
              />
            </label>
            <label className="field">
              기준 참여자
              <select
                value={actor}
                onChange={(e) =>
                  edit((g) => {
                    g.actor = e.target.value;
                  })
                }
              >
                {model.actors.map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
          </div>
          <label className="field">
            시나리오 목적
            <input
              value={selectedRow.intent}
              maxLength={120}
              onChange={(e) =>
                edit((g) => {
                  g.intent = e.target.value;
                })
              }
              placeholder="이 행동열로 어떤 결과를 확인하나요?"
            />
          </label>
          <h3>행동과 기대 허용 여부</h3>
          {selectedRow.actions.map((raw, i) => {
            const move =
                typeof raw === "string"
                  ? { actor, action: raw, params: {} }
                  : raw,
              domain = model.actions.find((a) => a.id === move.action);
            const replace = (m: Move | null) => {
              if (m)
                edit((g) => {
                  g.actions[i] = m;
                });
            };
            return (
              <div className="golden-step" key={i}>
                <div className="form-row">
                  <label className="field">
                    {i + 1}단계 참여자
                    <select
                      value={move.actor}
                      onChange={(e) => replace(makeMove(model, e.target.value))}
                    >
                      {model.actors.map((v) => (
                        <option key={v}>{v}</option>
                      ))}
                    </select>
                  </label>
                  <label className="field">
                    {i + 1}단계 행동
                    <select
                      value={move.action}
                      onChange={(e) =>
                        replace(makeMove(model, move.actor, e.target.value))
                      }
                    >
                      {model.actions
                        .filter(
                          (a) => !a.actors || a.actors.includes(move.actor),
                        )
                        .map((a) => (
                          <option key={a.id}>{a.id}</option>
                        ))}
                    </select>
                  </label>
                </div>
                {Object.entries(domain?.params || {}).map(([k, field]) => (
                  <DomainInput
                    key={k}
                    name={i + 1 + "단계 " + k}
                    domain={field}
                    value={move.params?.[k] ?? field.initial}
                    onChange={(v) =>
                      replace({ ...move, params: { ...move.params, [k]: v } })
                    }
                  />
                ))}
                <div className="action-row">
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={selectedRow.expected.allowed[i]}
                      onChange={(e) =>
                        edit((g) => {
                          g.expected.allowed[i] = e.target.checked;
                        })
                      }
                    />
                    {i + 1}단계 허용
                  </label>
                  <button
                    type="button"
                    onClick={() =>
                      edit((g) => {
                        g.actions.splice(i, 1);
                        g.expected.allowed.splice(i, 1);
                      })
                    }
                  >
                    단계 삭제
                  </button>
                </div>
              </div>
            );
          })}
          <button
            disabled={
              selectedRow.actions.length >= 128 || !makeMove(model, actor)
            }
            onClick={() =>
              edit((g) => {
                const m = makeMove(model, actor);
                if (m) {
                  g.actions.push(m);
                  g.expected.allowed.push(true);
                }
              })
            }
          >
            단계 추가
          </button>
          <div className="form-row">
            <label className="field">
              기대 보상
              <input
                type="number"
                value={selectedRow.expected.reward}
                onChange={(e) =>
                  edit((g) => {
                    g.expected.reward = Number(e.target.value);
                  })
                }
              />
            </label>
            {Object.entries(model.contribution).map(([k, range]) => (
              <label className="field" key={k}>
                {k} 기대 기여
                <input
                  type="number"
                  value={selectedRow.expected.contribution[k] ?? ""}
                  min={range.min}
                  max={range.max}
                  onChange={(e) =>
                    edit((g) => {
                      g.expected.contribution[k] = Number(e.target.value);
                    })
                  }
                />
              </label>
            ))}
          </div>
          <h3>기대하는 최종 상태</h3>
          <div className="form-row">
            <label className="field">
              기대 종료 상태
              <select
                value={
                  selectedRow.expected.terminal == null
                    ? ""
                    : String(selectedRow.expected.terminal)
                }
                onChange={(e) =>
                  edit((g) => {
                    g.expected.terminal =
                      e.target.value === ""
                        ? undefined
                        : e.target.value === "true";
                  })
                }
              >
                <option value="">검사 생략</option>
                <option value="true">종료</option>
                <option value="false">진행 중</option>
              </select>
            </label>
            <label className="field">
              참여자의 기대 승패
              <select
                value={selectedRow.expected.outcome ?? ""}
                onChange={(e) =>
                  edit((g) => {
                    g.expected.outcome = (e.target.value ||
                      undefined) as Golden["expected"]["outcome"];
                  })
                }
              >
                <option value="">검사 생략</option>
                <option value="undecided">미결정</option>
                <option value="win">승리</option>
                <option value="loss">패배</option>
                <option value="draw">무승부</option>
              </select>
            </label>
          </div>
          {Object.entries(model.state).map(([k, field]) => {
            const included = Object.hasOwn(selectedRow.expected.state || {}, k);
            return (
              <div className="action-row" key={k}>
                <label className="check">
                  <input
                    type="checkbox"
                    checked={included}
                    onChange={(e) =>
                      edit((g) => {
                        const next = { ...g.expected.state };
                        if (e.target.checked) next[k] = field.initial;
                        else delete next[k];
                        g.expected.state = next;
                      })
                    }
                  />
                  {k} 결과 확인
                </label>
                {included && (
                  <DomainInput
                    name={k + " 기대 상태"}
                    domain={field}
                    value={selectedRow.expected.state?.[k] ?? field.initial}
                    onChange={(v) =>
                      edit((g) => {
                        g.expected.state = { ...g.expected.state, [k]: v };
                      })
                    }
                  />
                )}
              </div>
            );
          })}
          <div className="action-row">
            <button onClick={() => setSelected(null)}>편집 닫기</button>
            <button onClick={remove}>시나리오 제거</button>
          </div>
        </fieldset>
      )}
    </Panel>
  );
}
