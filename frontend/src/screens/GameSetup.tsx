import { useRef, useState } from "react";
import { DraftNumber, usePendingInput } from "./formDrafts";
import type { ItemPath } from "../formYaml";
import type { RuleModel, Schemas } from "../api/client";
import { DomainInput } from "../components/DomainInput";
import RuleExpression, { expressionSymbols } from "./RuleExpression";

export function GameSetup({
  model,
  onChange,
}: {
  model: RuleModel;
  onChange: (v: RuleModel, removed?: ItemPath) => void;
}) {
  const game = model.game ?? {};
  const updateGame = (delta: Partial<Schemas["Game"]>, removed?: ItemPath) =>
    onChange({ ...model, game: { ...game, ...delta } }, removed);
  return (
    <>
      <label className="field">
        게임 이름
        <input
          value={game.name ?? ""}
          maxLength={120}
          onChange={(e) => updateGame({ name: e.target.value || null })}
        />
      </label>
      <label className="field">
        게임 설명
        <textarea
          value={game.description ?? ""}
          maxLength={2000}
          onChange={(e) => updateGame({ description: e.target.value || null })}
        />
      </label>
      <label className="field">
        규칙 버전
        <input
          value={game.version ?? ""}
          maxLength={120}
          onChange={(e) => updateGame({ version: e.target.value || null })}
        />
      </label>
      <ComponentNames
        values={game.components ?? []}
        onChange={(components, removed) => updateGame({ components }, removed)}
      />
      {model.actors.map((actor, i) => (
        <div key={i}>
          <label className="field">
            {actor} 역할
            <input
              maxLength={120}
              value={
                Object.hasOwn(game.roles ?? {}, actor) ? game.roles![actor] : ""
              }
              onChange={(e) => {
                const roles = { ...game.roles, [actor]: e.target.value };
                if (!e.target.value) delete roles[actor];
                updateGame({ roles });
              }}
            />
          </label>
        </div>
      ))}
    </>
  );
}

function ComponentNames({
  values,
  onChange,
}: {
  values: string[];
  onChange: (values: string[], removed?: ItemPath) => void;
}) {
  const [draft, setDraft] = useState<{ index: number; text: string } | null>(
    null,
  );
  const composing = useRef(false);
  const adding = draft?.index === values.length;
  usePendingInput(
    draft
      ? "구성 요소 이름을 입력한 뒤 Enter 또는 Tab으로 입력을 마쳐 주세요."
      : null,
  );

  function finish() {
    if (!draft) return;
    const { index, text } = draft;
    const value = text.trim() ? text : "";
    setDraft(null);
    if (adding) {
      if (value) onChange([...values, value]);
    } else if (value !== values[index]) {
      onChange(values.map((name, i) => (i === index ? value : name)));
    }
  }
  return (
    <>
      {(adding ? [...values, ""] : values).map((value, i) => (
        <div
          className="form-row"
          key={i}
          data-model-path={JSON.stringify(["game", "components", i])}
        >
          <label>
            구성 요소 {i + 1}
            <input
              autoFocus={adding && i === values.length}
              value={draft?.index === i ? draft.text : value}
              maxLength={120}
              onCompositionStart={() => {
                composing.current = true;
              }}
              onCompositionEnd={() => {
                composing.current = false;
              }}
              onChange={(e) => setDraft({ index: i, text: e.target.value })}
              onBlur={() => {
                composing.current = false;
                finish();
              }}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !composing.current &&
                  !e.nativeEvent.isComposing &&
                  e.nativeEvent.keyCode !== 229
                ) {
                  e.preventDefault();
                  e.currentTarget.blur();
                }
              }}
            />
          </label>
          <button
            onMouseDown={(e) => {
              if (draft?.index === i) e.preventDefault();
            }}
            onClick={() => {
              if (draft?.index === i) setDraft(null);
              if (i < values.length)
                onChange(
                  values.filter((_, j) => j !== i),
                  ["game", "components", i],
                );
            }}
          >
            구성 요소 제거
          </button>
        </div>
      ))}
      <button
        onMouseDown={(e) => {
          if (adding && !draft.text.trim()) e.preventDefault();
        }}
        disabled={values.length >= 128}
        onClick={() => setDraft({ index: values.length, text: "" })}
      >
        구성 요소 추가
      </button>
    </>
  );
}

function SetupInput(props: Parameters<typeof DomainInput>[0]) {
  if (props.domain.type === "int")
    return (
      <DraftNumber
        label={props.name}
        value={Number(props.value)}
        min={props.domain.min}
        max={props.domain.max}
        onChange={props.onChange}
      />
    );
  return <DomainInput {...props} />;
}

export function PlayerSetup({
  model,
  onChange,
}: {
  model: RuleModel;
  onChange: (v: RuleModel, removed?: ItemPath) => void;
}) {
  return (
    <>
      <p>
        별도로 지정하지 않은 값은 상태·기여의 기본 초기값을 사용합니다. 공유
        변수는 상태·기여에서 설정하세요.
      </p>
      {model.actors.map((actor, i) => {
        const setup = Object.hasOwn(model.setup ?? {}, actor)
          ? model.setup![actor]!
          : {};
        const update = (next: Schemas["PlayerSetup"]) =>
          onChange({ ...model, setup: { ...model.setup, [actor]: next } });
        return (
          <fieldset data-model-path={JSON.stringify(["setup", actor])} key={i}>
            <legend>{actor}</legend>
            <label className="check">
              <input
                type="checkbox"
                checked={setup.reward != null}
                onChange={(e) =>
                  update({
                    ...setup,
                    reward: e.target.checked ? model.reward.initial : null,
                  })
                }
              />
              초기 보상 지정
            </label>
            {setup.reward != null && (
              <SetupInput
                name={actor + " 초기 보상"}
                domain={{ ...model.reward, type: "int" }}
                value={setup.reward}
                onChange={(v) => update({ ...setup, reward: Number(v) })}
              />
            )}
            {Object.entries(model.state)
              .filter(([, f]) => f.scope !== "shared")
              .map(([id, f]) => {
                const state = { ...setup.state };
                const has = Object.hasOwn(state, id);
                return (
                  <div key={id}>
                    <label className="check">
                      <input
                        type="checkbox"
                        checked={has}
                        onChange={(e) => {
                          if (e.target.checked) state[id] = f.initial;
                          else delete state[id];
                          update({ ...setup, state });
                        }}
                      />{" "}
                      {actor} {id} 초기값 지정
                    </label>
                    {has && (
                      <SetupInput
                        name={actor + " " + id + " 초기값"}
                        domain={f}
                        value={state[id]!}
                        onChange={(v) =>
                          update({ ...setup, state: { ...state, [id]: v } })
                        }
                      />
                    )}
                  </div>
                );
              })}
            {Object.entries(model.contribution).map(([id, f]) => {
              const contribution = { ...setup.contribution };
              const has = Object.hasOwn(contribution, id);
              return (
                <div key={id}>
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={has}
                      onChange={(e) => {
                        if (e.target.checked) contribution[id] = f.initial;
                        else delete contribution[id];
                        update({ ...setup, contribution });
                      }}
                    />{" "}
                    {actor} {id} 기여 지정
                  </label>
                  {has && (
                    <SetupInput
                      name={actor + " " + id + " 초기 기여"}
                      domain={{ ...f, type: "int" }}
                      value={contribution[id]!}
                      onChange={(v) =>
                        update({
                          ...setup,
                          contribution: { ...contribution, [id]: Number(v) },
                        })
                      }
                    />
                  )}
                </div>
              );
            })}
          </fieldset>
        );
      })}
    </>
  );
}
const resultNames = { win: "승리", loss: "패배", draw: "무승부" } as const;
export function Outcomes({
  model,
  onChange,
}: {
  model: RuleModel;
  onChange: (v: RuleModel, removed?: ItemPath) => void;
}) {
  const list = model.outcomes ?? [];
  const set = (outcomes: typeof list, removed?: ItemPath) =>
    onChange({ ...model, outcomes }, removed);
  const move = (i: number, by: number) => {
    const next = list.slice();
    next.splice(i + by, 0, ...next.splice(i, 1));
    set(next);
  };
  return (
    <>
      <p>
        위에서부터 각 조건을 참여자별로 검사합니다. 처음 만족한 조건이 게임을
        종료합니다. 승리·패배는 조건을 만족한 참여자에게 적용되며, 무승부는
        모두에게 적용됩니다.
      </p>
      {list.map((o, i) => {
        const update = (delta: Partial<typeof o>) =>
          set(list.map((old, j) => (i === j ? { ...old, ...delta } : old)));
        return (
          <fieldset data-model-path={JSON.stringify(["outcomes", i])} key={i}>
            <legend>
              우선순위 {i + 1} · {o.id}
            </legend>
            <label className="field">
              결과 ID
              <input
                value={o.id}
                onChange={(e) => update({ id: e.target.value })}
              />
            </label>
            <label className="field">
              게임 결과
              <select
                value={o.result}
                onChange={(e) =>
                  update({ result: e.target.value as typeof o.result })
                }
              >
                {Object.entries(resultNames).map(([id, n]) => (
                  <option key={id} value={id}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
            <RuleExpression
              label="결과 조건"
              value={o.when}
              symbols={expressionSymbols(model)}
              onChange={(when) => update({ when })}
            />
            <button disabled={!i} onClick={() => move(i, -1)}>
              우선순위 올리기
            </button>
            <button disabled={i === list.length - 1} onClick={() => move(i, 1)}>
              우선순위 내리기
            </button>
            <button
              onClick={() =>
                set(
                  list.filter((_, j) => j !== i),
                  ["outcomes", i],
                )
              }
            >
              결과 조건 제거
            </button>
          </fieldset>
        );
      })}
      <button
        onClick={() => {
          let index = 1;
          while (list.some((o) => o.id === "finish_" + index)) index++;
          set([...list, { id: "finish_" + index, when: false, result: "win" }]);
        }}
      >
        결과 조건 추가
      </button>
    </>
  );
}
