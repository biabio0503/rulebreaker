import { useState } from "react";
import type { RuleModel } from "../api/client";
import { usePendingInput } from "./formDrafts";

function nextId(stem: string, used: Set<string>): string {
  let name = stem;
  for (let counter = 2; used.has(name); counter++) name = stem + "_" + counter;
  used.add(name);
  return name;
}

export default function TurnRules({
  model,
  onChange,
}: {
  model: RuleModel;
  onChange: (m: RuleModel) => void;
}) {
  const [selected, setSelected] = useState<string[]>([]);
  const [start, setStart] = useState(model.actors[0] ?? "");
  const [actions, setActions] = useState(1);
  const [rounds, setRounds] = useState(3);
  const [earlyPass, setEarlyPass] = useState(false);
  const [createdTurn, setCreatedTurn] = useState<string | null>(null);
  const applied =
    createdTurn !== null && Object.hasOwn(model.state, createdTurn);
  const settings = JSON.stringify([
    start,
    actions,
    rounds,
    earlyPass,
    selected,
  ]);
  const [accepted, setAccepted] = useState(settings);
  usePendingInput(
    settings !== accepted
      ? "턴·라운드에서 차례·라운드 규칙을 생성하거나 입력을 취소해 주세요."
      : null,
  );
  const [error, setError] = useState("");
  const make = () => {
    if (!selected.length || !model.actors.includes(start)) return;
    const draft = structuredClone(model);
    const used = new Set([
      "reward",
      ...Object.keys(model.state),
      ...Object.keys(model.contribution),
      ...model.actions.flatMap((a) => [a.id, ...Object.keys(a.params ?? {})]),
    ]);
    if (used.has("active_player")) {
      setError(
        "이 모델은 active_player를 직접 정의합니다. 해당 이름을 정리한 뒤 차례 규칙을 생성하세요.",
      );
      return;
    }
    if (
      draft.actions.length + draft.actors.length > 32 ||
      Object.keys(draft.state).length + 3 > 64 ||
      draft.actions.some(
        (a) => selected.includes(a.id) && a.effects.length >= 64,
      )
    ) {
      setError("추가할 상태 변수·행동·효과가 DSL의 개수 한도를 초과합니다.");
      return;
    }
    const turn = nextId("turn_player", used),
      budget = nextId("turn_actions_left", used),
      round = nextId("round_number", used);
    draft.state[turn] = {
      type: "enum",
      scope: "shared",
      values: [...draft.actors],
      initial: start,
    };
    draft.state[budget] = {
      type: "int",
      scope: "shared",
      min: 0,
      max: actions,
      initial: actions,
    };
    draft.state[round] = {
      type: "int",
      scope: "shared",
      min: 1,
      max: rounds + 1,
      initial: 1,
    };
    for (const action of draft.actions) {
      if (!selected.includes(action.id)) continue;
      const extra = turn + " == active_player and " + budget + " > 0";
      action.guard =
        action.guard === true
          ? extra
          : "(" + String(action.guard) + ") and (" + extra + ")";
      action.effects.push({ if: true, set: budget, value: budget + " - 1" });
    }
    draft.actors.forEach((actor, i) => {
      const next = draft.actors[(i + 1) % draft.actors.length]!;
      const effects: RuleModel["actions"][number]["effects"] = [
        { if: true, set: turn, value: JSON.stringify(next) },
        { if: true, set: budget, value: actions },
      ];
      if (next === start)
        effects.push({ if: true, set: round, value: round + " + 1" });
      draft.actions.push({
        id: nextId("pass_" + (i + 1), used),
        actors: [actor],
        description: actor + "의 차례를 마치고 " + next + "에게 넘긴다.",
        guard:
          turn +
          " == active_player" +
          (earlyPass ? "" : " and " + budget + " == 0"),
        effects,
      });
    });
    const stop = round + " > " + rounds;
    draft.terminal =
      draft.terminal === false
        ? stop
        : "(" + String(draft.terminal) + ") or (" + stop + ")";
    onChange(draft);
    setCreatedTurn(turn);
    setAccepted(settings);
    setError("");
  };
  return (
    <>
      <p>
        시작 플레이어부터 참여자 목록 순으로 진행합니다. 한 차례에 지정한
        횟수만큼 행동하고 차례 넘기기를 실행하면 다음 플레이어가 시작합니다.
        모두 차례를 마치면 한 라운드가 끝납니다.
      </p>
      <label className="field">
        시작 플레이어
        <select
          disabled={applied}
          value={start}
          onChange={(e) => setStart(e.target.value)}
        >
          {model.actors.map((id, i) => (
            <option key={i}>{id}</option>
          ))}
        </select>
      </label>
      <div className="form-row">
        <label>
          차례당 행동 수
          <input
            type="number"
            min={1}
            max={256}
            value={actions}
            disabled={applied}
            onChange={(e) => setActions(Number(e.target.value))}
          />
        </label>
        <label>
          마지막 라운드
          <input
            type="number"
            min={1}
            max={256}
            value={rounds}
            disabled={applied}
            onChange={(e) => setRounds(Number(e.target.value))}
          />
        </label>
      </div>
      <label className="check">
        <input
          type="checkbox"
          checked={earlyPass}
          disabled={applied}
          onChange={(e) => setEarlyPass(e.target.checked)}
        />
        행동을 남겨도 차례 넘기기 허용
      </label>
      <fieldset disabled={applied}>
        <legend>차례와 횟수를 적용할 행동</legend>
        {model.actions.map((a, i) => (
          <label key={i} className="check">
            <input
              type="checkbox"
              checked={selected.includes(a.id)}
              onChange={(e) =>
                setSelected(
                  e.target.checked
                    ? [...selected, a.id]
                    : selected.filter((id) => id !== a.id),
                )
              }
            />
            {a.id}
          </label>
        ))}
      </fieldset>
      <p>
        선택한 행동에 실행 조건과 횟수 차감을 추가합니다. 플레이어별 차례 넘기기
        행동, 공유 상태 세 개, 마지막 라운드 후 종료 조건을 생성합니다. 생성한
        항목은 각 탭에서 수정할 수 있습니다.
      </p>
      <button
        disabled={
          applied ||
          !selected.length ||
          !model.actors.includes(start) ||
          !Number.isInteger(actions) ||
          !Number.isInteger(rounds) ||
          actions < 1 ||
          actions > 256 ||
          rounds < 1 ||
          rounds > 256
        }
        onClick={make}
      >
        차례·라운드 규칙 생성
      </button>
      {applied && (
        <p role="status">
          규칙을 추가했습니다. 상태·기여와 행동·효과에서 전환 규칙을 확인하세요.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
    </>
  );
}
