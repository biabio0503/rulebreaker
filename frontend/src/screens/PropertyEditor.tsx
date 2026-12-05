import { DraftNumber } from "./formDrafts";
import type { RuleModel, Schemas } from "../api/client";
import { DomainInput } from "../components/DomainInput";
import RuleExpression, { expressionSymbols } from "./RuleExpression";
import {
  criteria,
  CriterionFields,
  type Criterion,
} from "./VerificationCriteria";
export type Property = Schemas["SemanticProperty"];
export const kinds: Record<Property["kind"], string> = {
  invariant: "항상 성립할 조건",
  permission: "행동 권한·선행 조건",
  transition: "행동 전후 상태",
  terminal: "종료·승리 조건",
  response: "기한 내 이행",
  resource_conservation: "자원 보존",
  resource_growth: "자원 증가 한도",
  action_limit: "행동 횟수",
  deadlock: "교착 상태",
  closed_cycle: "탈출 불가능 순환",
  reachability: "필수 상태 도달 가능성",
};
export const initialProperty = (
  id: string,
  kind: Property["kind"] = "invariant",
): Property => ({
  id,
  kind,
  basis: "intent",
  source: "",
  when: true,
  expect: [
    "invariant",
    "transition",
    "terminal",
    "response",
    "reachability",
    "permission",
  ].includes(kind)
    ? ""
    : true,
  balance: 0,
  exempt_when: false,
  ...(kind === "response" ? { within: 2 } : {}),
  ...(kind === "action_limit" ? { limit: 1 } : {}),
});

export function PropertyEditor({
  p,
  model,
  update,
}: {
  p: Property;
  model: RuleModel | null;
  update: (p: Property) => void;
}) {
  const graph = p.kind === "deadlock" || p.kind === "closed_cycle";
  const resource = p.kind.startsWith("resource_");
  const actionRequired = ["transition", "permission", "action_limit"].includes(
    p.kind,
  );
  const actionOptions = model?.actions.map((a) => (
    <option key={a.id}>{a.id}</option>
  ));
  const action = model?.actions.find((a) => a.id === p.action);
  const base = model ? expressionSymbols(model) : {};
  if (
    (model?.outcomes?.length || p.criterion === "victory") &&
    !Object.hasOwn(base, "game_result")
  )
    base.game_result = {
      type: "enum",
      values: ["undecided", "win", "loss", "draw"],
    };
  const prefix = (name: string) =>
    Object.fromEntries(Object.entries(base).map(([k, d]) => [name + k, d]));
  const before =
    p.action && p.kind !== "response"
      ? { ...base, ...prefix("pre_"), ...action?.params }
      : base;
  const after =
    p.kind === "transition" ? { ...before, ...prefix("post_") } : before;
  return (
    <div className="board-property">
      <label>
        검사 속성
        <select
          value={p.criterion ?? p.kind}
          onChange={(e) => {
            const name = e.target.value;
            const criterion = Object.hasOwn(criteria, name)
              ? (name as Criterion)
              : undefined;
            const kind = criterion
              ? criteria[criterion].kind
              : (name as Property["kind"]);
            update({
              ...initialProperty(p.id, kind),
              ...(criterion ? { criterion } : {}),
              ...(criterion === "action_order" ||
              criterion === "required_action"
                ? { expect: true }
                : {}),
              source: p.source,
              basis: p.basis,
            });
          }}
        >
          {Object.entries(kinds).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
          <optgroup label="세부 검증 조건">
            {Object.entries(criteria).map(([id, c]) => (
              <option key={id} value={id}>
                {c.label}
              </option>
            ))}
          </optgroup>
        </select>
      </label>
      <label>
        근거 유형
        <select
          value={p.basis}
          onChange={(e) =>
            update({ ...p, basis: e.target.value as Property["basis"] })
          }
        >
          <option value="intent">확인된 설계 의도</option>
          <option value="inferred">확인이 필요한 관례</option>
        </select>
      </label>
      <label>
        근거 문장
        <input
          value={p.source}
          placeholder="이 조건이 필요한 이유 또는 원문"
          onChange={(e) => update({ ...p, source: e.target.value })}
        />
      </label>
      {!graph && (
        <label>
          검사할 참여자
          <select
            value={p.actor ?? ""}
            onChange={(e) => update({ ...p, actor: e.target.value || null })}
          >
            <option value="">모든 참여자</option>
            {model?.actors.map((a) => (
              <option key={a}>{a}</option>
            ))}
          </select>
        </label>
      )}
      {(actionRequired || resource || p.kind === "response") && (
        <label>
          검사할 행동
          <select
            value={p.action ?? ""}
            onChange={(e) =>
              update({ ...p, action: e.target.value || null, params: {} })
            }
          >
            <option value="">
              {actionRequired ? "행동 선택" : "모든 행동"}
            </option>
            {actionOptions}
            {p.action && !action && (
              <option value={p.action}>{p.action} · 미선언</option>
            )}
          </select>
        </label>
      )}
      {p.kind === "permission" && (
        <details open={p.action && !action ? true : undefined}>
          <summary>미선언 행동의 권한 검사</summary>
          <label>
            의도에서 요구하는 행동 ID
            <input
              value={p.action ?? ""}
              onChange={(e) =>
                update({ ...p, action: e.target.value || null, params: {} })
              }
            />
          </label>
        </details>
      )}
      <CriterionFields p={p} model={model} update={update} />
      {action &&
        Object.entries(action.params ?? {}).map(([key, domain]) => {
          const selected = Object.hasOwn(p.params ?? {}, key);
          return (
            <div key={key}>
              <label>
                <input
                  type="checkbox"
                  checked={selected}
                  onChange={(e) => {
                    const params = { ...p.params };
                    if (e.target.checked) params[key] = domain.initial;
                    else delete params[key];
                    update({ ...p, params });
                  }}
                />{" "}
                {key} 값으로 검사 범위 제한
              </label>
              {selected &&
                (domain.type === "int" ? (
                  <DraftNumber
                    label={key + " 검사 값"}
                    value={Number(p.params![key])}
                    min={domain.min}
                    max={domain.max}
                    onChange={(v) =>
                      update({ ...p, params: { ...p.params, [key]: v } })
                    }
                  />
                ) : (
                  <DomainInput
                    name={key + " 검사 값"}
                    domain={domain}
                    value={p.params![key]!}
                    onChange={(v) =>
                      update({ ...p, params: { ...p.params, [key]: v } })
                    }
                  />
                ))}
            </div>
          );
        })}
      {!graph && p.kind !== "reachability" && (
        <RuleExpression
          label="적용할 때"
          value={p.when}
          symbols={before}
          onChange={(v) => update({ ...p, when: v })}
        />
      )}
      {!graph && !resource && p.kind !== "action_limit" && (
        <RuleExpression
          label="성립해야 할 식"
          value={p.expect}
          symbols={after}
          onChange={(v) => update({ ...p, expect: v })}
        />
      )}
      {p.kind === "transition" && (
        <small>이전 값은 pre_필드명, 이후 값은 post_필드명으로 씁니다.</small>
      )}
      {resource && (
        <>
          <label>
            합산할 자원
            <select
              multiple
              value={p.fields ?? []}
              onChange={(e) => {
                const fields = Array.from(
                  e.target.selectedOptions,
                  (o) => o.value,
                );
                update({
                  ...p,
                  fields,
                  weights: Object.fromEntries(
                    Object.entries(p.weights ?? {}).filter(([k]) =>
                      fields.includes(k),
                    ),
                  ),
                });
              }}
            >
              {Object.entries(model?.state ?? {})
                .filter(([, f]) => f.type === "int")
                .map(([k]) => (
                  <option key={k}>{k}</option>
                ))}
              {Object.keys(model?.contribution ?? {}).map((k) => (
                <option key={k}>{k}</option>
              ))}
              <option>reward</option>
            </select>
          </label>
          {p.fields?.map((field) => (
            <DraftNumber
              key={field}
              label={field + " 가중치"}
              min={-1000000}
              max={1000000}
              value={p.weights?.[field] ?? 1}
              onChange={(weight) =>
                update({ ...p, weights: { ...p.weights, [field]: weight } })
              }
            />
          ))}
          <RuleExpression
            label="허용된 순변화량"
            value={p.balance}
            symbols={before}
            domain={{ type: "int" }}
            onChange={(v) => update({ ...p, balance: v })}
          />
        </>
      )}
      {p.kind === "action_limit" && (
        <>
          <DraftNumber
            label="최대 허용 횟수"
            min={0}
            max={256}
            value={p.limit ?? 1}
            onChange={(value) => update({ ...p, limit: value })}
          />
          <label>
            횟수를 초기화할 행동
            <select
              value={p.reset_action ?? ""}
              onChange={(e) =>
                update({ ...p, reset_action: e.target.value || null })
              }
            >
              <option value="">없음</option>
              {actionOptions}
            </select>
          </label>
        </>
      )}
      {p.kind === "response" && (
        <>
          <DraftNumber
            label="기한 (수)"
            min={1}
            max={256}
            value={p.within ?? 2}
            onChange={(value) => update({ ...p, within: value })}
          />
          <RuleExpression
            label="기한을 면제할 때"
            value={p.exempt_when}
            symbols={base}
            onChange={(v) => update({ ...p, exempt_when: v })}
          />
        </>
      )}
    </div>
  );
}
