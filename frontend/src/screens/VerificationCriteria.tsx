import type { RuleModel, Schemas } from "../api/client";

type Property = Schemas["SemanticProperty"];
export type Criterion = NonNullable<Property["criterion"]>;
export const criteria = {
  ownership: { kind: "permission", label: "소유권" },
  precondition: { kind: "permission", label: "행동의 필요조건" },
  required_action: { kind: "response", label: "기한 내 필수 행동" },
  action_order: { kind: "transition", label: "행동 순서" },
  turn_transition: { kind: "transition", label: "차례 전환" },
  victory: { kind: "invariant", label: "승패 판정" },
  reward: { kind: "transition", label: "보상 변화" },
  interaction: { kind: "transition", label: "행동 간 상호작용" },
} as const satisfies Record<
  Criterion,
  { kind: Property["kind"]; label: string }
>;

export function CriterionFields({
  p,
  model,
  update,
}: {
  p: Property;
  model: RuleModel | null;
  update: (next: Property) => void;
}) {
  const options = model?.actions.map((a) => <option key={a.id}>{a.id}</option>);
  if (p.criterion === "required_action") {
    return (
      <label>
        기한 내 이행할 행동 ID
        <input
          value={p.fulfill_action ?? ""}
          onChange={(e) => update({ ...p, fulfill_action: e.target.value })}
        />
      </label>
    );
  }
  if (p.criterion === "action_order" || p.criterion === "interaction") {
    const sequence = p.prerequisite_actions ?? [];
    return (
      <fieldset>
        <legend>같은 참여자가 먼저 실행할 행동 순서</legend>
        {sequence.map((action, i) => (
          <div className="form-row" key={i}>
            <label>
              선행 행동 {i + 1}
              <select
                value={action}
                onChange={(e) =>
                  update({
                    ...p,
                    prerequisite_actions: sequence.map((old, j) =>
                      j === i ? e.target.value : old,
                    ),
                  })
                }
              >
                {options}
              </select>
            </label>
            <button
              onClick={() =>
                update({
                  ...p,
                  prerequisite_actions: sequence.filter((_, j) => j !== i),
                })
              }
            >
              선행 행동 {i + 1} 제거
            </button>
          </div>
        ))}
        <button
          disabled={!model?.actions.length || sequence.length >= 32}
          onClick={() => {
            if (model?.actions[0])
              update({
                ...p,
                prerequisite_actions: [...sequence, model.actions[0].id],
              });
          }}
        >
          선행 행동 추가
        </button>
        <label>
          순서를 초기화할 행동
          <select
            value={p.reset_action ?? ""}
            onChange={(e) =>
              update({ ...p, reset_action: e.target.value || null })
            }
          >
            <option value="">없음</option>
            {model?.actions
              .filter((a) => a.id !== p.action && !sequence.includes(a.id))
              .map((a) => (
                <option key={a.id}>{a.id}</option>
              ))}
          </select>
        </label>
      </fieldset>
    );
  }
  if (p.criterion !== "turn_transition") return null;
  const fields = Object.entries(model?.state ?? {}).filter(
    ([, f]) =>
      f.type === "enum" &&
      f.scope === "shared" &&
      f.values.length >= 2 &&
      f.values.every((v) => model?.actors.includes(v)),
  );
  const rotation = p.rotation;
  return (
    <fieldset>
      <legend>차례 순환</legend>
      <label>
        차례를 기록하는 공유 열거형
        <select
          value={rotation?.field ?? ""}
          onChange={(e) => {
            const field = model?.state[e.target.value];
            if (field?.type === "enum")
              update({
                ...p,
                rotation: { field: e.target.value, order: [...field.values] },
                expect: p.expect === "" ? true : p.expect,
              });
            else {
              const next = { ...p };
              delete next.rotation;
              update(next);
            }
          }}
        >
          <option value="">전후 조건식만 사용</option>
          {fields.map(([k]) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </label>
      {rotation?.order.map((seat, i) => (
        <label key={i}>
          차례 순서 {i + 1}
          <select
            value={seat}
            onChange={(e) => {
              const order = [...rotation.order];
              const j = order.indexOf(e.target.value);
              order[j] = seat;
              order[i] = e.target.value;
              update({ ...p, rotation: { ...rotation, order } });
            }}
          >
            {rotation.order.map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
      ))}
    </fieldset>
  );
}
