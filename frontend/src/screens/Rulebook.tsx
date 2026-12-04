import type { RuleModel, Schemas } from "../api/client";
import { kinds, type Property } from "./PropertyEditor";

import { criteria } from "./VerificationCriteria";

type Field = Schemas["BoolField"] | Schemas["IntField"] | Schemas["EnumField"];
function domain(field: Field) {
  if (field.type === "enum")
    return field.values
      .map((v) => (field.labels?.[v] ? field.labels[v] + " (" + v + ")" : v))
      .join(", ");
  if (field.type === "int") return field.min + " ~ " + field.max;
  return "true / false";
}
function expression(
  value: string | number | boolean | undefined,
  fallback = true,
) {
  if (value === undefined) value = fallback;
  if (typeof value !== "string") return String(value);
  const words: Record<string, string> = {
    and: "그리고",
    or: "또는",
    not: "아님",
    "==": "=",
    "!=": "≠",
    ">=": "≥",
    "<=": "≤",
  };
  return value.replace(
    /"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:and|or|not)\b|==|!=|>=|<=/g,
    (token) => words[token] ?? token,
  );
}
function expectation(p: Property) {
  const expected = expression(p.expect);
  if (p.prerequisite_actions?.length)
    return (
      "같은 참여자의 선행 행동 " +
      p.prerequisite_actions.join(" → ") +
      (p.reset_action ? " · " + p.reset_action + " 허용 시 순서 초기화" : "") +
      (p.criterion === "interaction" ? " 이후에 검사 · " : " 순서 충족 및 ") +
      expected
    );
  if (p.fulfill_action)
    return (
      "의무가 발생하면 " +
      p.within +
      "수 이내에 " +
      p.fulfill_action +
      " 실행 및 " +
      expected +
      " · 면제 조건 " +
      expression(p.exempt_when, false)
    );
  if (p.rotation)
    return (
      p.rotation.field +
      " 순환 · " +
      [...p.rotation.order, p.rotation.order[0]].join(" → ") +
      " · 행동 직후 " +
      expected
    );
  if (p.criterion === "ownership" || p.criterion === "precondition")
    return "행동 허용에 필요한 조건 · " + expected;
  switch (p.kind) {
    case "invariant":
      return "항상 " + expected;
    case "permission":
      return "행동을 허용할 조건 · " + expected;
    case "terminal":
      return "해당 참여자의 행동이 종료될 조건 · " + expected;
    case "transition":
      return "행동 직후 " + expected;
    case "reachability":
      return "초기 상태에서 도달할 조건 · " + expected;
    case "response":
      return (
        "허용된 행동 " +
        p.within +
        "수 이내에 " +
        expected +
        " · 면제 조건 " +
        expression(p.exempt_when, false)
      );
    case "action_limit":
      return (
        "참여자당 최대 " +
        p.limit +
        "회" +
        (p.reset_action ? " · " + p.reset_action + " 허용 시 횟수 초기화" : "")
      );
    case "resource_growth":
    case "resource_conservation": {
      const fields = (p.fields ?? [])
        .map((f) => (p.weights?.[f] ?? 1) + " × " + f)
        .join(" + ");
      return (
        "자원 합계 (" +
        fields +
        ")의 변화량 " +
        (p.kind === "resource_growth" ? "≤" : "=") +
        " " +
        expression(p.balance ?? 0)
      );
    }
    case "deadlock":
      return "모든 비종료 국면에 허용되는 행동이 있어야 합니다.";
    case "closed_cycle":
      return "비종료 국면에서 빠져나갈 수 없는 순환을 검사합니다.";
  }
}
function effectText(effect: Schemas["Action"]["effects"][number]) {
  let text: string;
  if ("set" in effect) text = effect.set + " ← " + expression(effect.value);
  else if ("add_reward" in effect)
    text = "보상에 " + expression(effect.add_reward) + " 더하기";
  else
    text =
      effect.add_contribution +
      " 기여에 " +
      expression(effect.value) +
      " 더하기";
  return (effect.if ?? true) === true
    ? text
    : "(" + expression(effect.if) + ")일 때 " + text;
}
export default function Rulebook({ model }: { model: RuleModel }) {
  return (
    <details className="section rulebook">
      <summary>규칙서 미리보기</summary>
      <h3>{model.game?.name ?? model.id}</h3>
      {model.game?.description && <p>{model.game.description}</p>}
      {model.game?.version && <p>규칙 버전 {model.game.version}</p>}
      <h4>게임 준비</h4>
      <p>
        참여자 {model.actors.length}명 · {model.actors.join(", ")}
      </p>
      <p>
        초기 보상 {model.reward.initial} (범위 {model.reward.min} ~{" "}
        {model.reward.max})
      </p>
      {model.game?.components?.length ? (
        <p>게임 구성 요소 · {model.game.components.join(", ")}</p>
      ) : null}
      {Object.entries(model.game?.roles ?? {}).map(([id, role]) => (
        <p key={id}>
          {id} 역할 · {role}
        </p>
      ))}
      <h4>초기 상태</h4>
      <ul>
        {Object.entries(model.contribution).map(([id, x]) => (
          <li key={id}>
            {id} 기여 · 처음 {x.initial} · 범위 {x.min} ~ {x.max}
          </li>
        ))}
        {Object.entries(model.state).map(([id, x]) => (
          <li key={id}>
            {id} · {x.scope === "shared" ? "공유" : "참여자별"} · 처음{" "}
            {String(x.initial)} · {domain(x)}
          </li>
        ))}
      </ul>
      {Object.entries(model.setup ?? {}).map(([actor, setup]) => (
        <div key={actor}>
          <b>{actor}의 초기 배치</b>
          {setup.reward != null && <p>보상 {setup.reward}</p>}
          {Object.entries(setup.state ?? {}).map(([k, v]) => (
            <p key={k}>
              {k} · {String(v)}
            </p>
          ))}
          {Object.entries(setup.contribution ?? {}).map(([k, v]) => (
            <p key={k}>
              {k} 기여 · {v}
            </p>
          ))}
        </div>
      ))}
      <h4>게임 진행</h4>
      <p>
        허용된 참여자가 실행 조건을 만족하면 행동할 수 있습니다. 효과는 행동
        직전의 상태에서 함께 계산됩니다.
      </p>
      {(model.normal_paths ?? []).map((path, i) => (
        <p key={i}>
          정상 경로 {i + 1} · {path.join(" → ")}
        </p>
      ))}
      <h4>행동 규칙</h4>
      {model.actions.map((a, i) => (
        <article key={i} aria-label={a.id}>
          <b>{a.id}</b> · {(a.actors ?? model.actors).join(", ")}
          {a.target_bindings != null && (
            <p>
              대상 역할 ·{" "}
              {Object.entries(a.target_bindings)
                .map(([role, param]) => role + " = " + param)
                .join(", ") || "대상 없음"}
            </p>
          )}
          {a.description && <p>{a.description}</p>}
          {Object.entries(a.params ?? {}).map(([id, x]) => (
            <p key={id}>
              대상·매개변수 {id} · {domain(x)} · 기본값 {String(x.initial)}
            </p>
          ))}
          <p>
            실행 조건{" "}
            <code title={String(a.guard ?? true)}>
              {(a.guard ?? true) === true ? "항상" : expression(a.guard)}
            </code>
          </p>
          {a.effects.length ? (
            <ul>
              {a.effects.map((e, j) => (
                <li key={j}>{effectText(e)}</li>
              ))}
            </ul>
          ) : (
            <p>상태 변경 없음</p>
          )}
        </article>
      ))}
      <h4>승리와 종료 조건</h4>
      <p>
        참여자별 행동 종료 조건 <code>{expression(model.terminal, false)}</code>
      </p>
      {model.outcomes?.length ? (
        <>
          <p>
            위에서부터 처음 성립한 결과로 게임이 끝납니다. 무승부는 전원에게
            적용되며, 승리·패배 조건을 만족하지 않은 참여자는 반대 결과를
            받습니다.
          </p>
          <ol>
            {model.outcomes.map((o, i) => (
              <li key={i}>
                {o.id} ·{" "}
                {{ win: "승리", loss: "패배", draw: "무승부" }[o.result]} ·{" "}
                <code>{expression(o.when)}</code>
              </li>
            ))}
          </ol>
        </>
      ) : null}
      <p>
        비교 종점 <code>{String(model.endpoint)}</code> · 정상 행동{" "}
        {model.normal_actions.join(", ") || "없음"}
      </p>

      {!!model.context?.length && (
        <p>최종 상태 비교 항목 · {model.context.join(", ")}</p>
      )}
      <h4>제한 조건</h4>
      {!model.invariants?.length && <p>별도로 선언한 불변조건 없음</p>}
      {model.invariants?.map((p, i) => (
        <p key={i}>
          항상 성립 · <code>{expression(p)}</code>
        </p>
      ))}
      <h4>설계 의도</h4>
      {!model.obligations?.length && <p>규칙에 기록한 검증 조건 없음</p>}
      {model.obligations?.map((p, i) => (
        <article key={i} aria-label={p.id}>
          <b>
            {p.criterion ? criteria[p.criterion].label : kinds[p.kind]} · {p.id}
          </b>
          <p>
            {p.basis === "inferred" ? "확인이 필요한 관례" : "확인된 설계 의도"}{" "}
            · {p.source}
          </p>
          <p>
            {[
              p.actor,
              p.action,
              ...Object.entries(p.params ?? {}).map(([k, v]) => k + " = " + v),
            ]
              .filter(Boolean)
              .join(" · ")}
          </p>
          {(p.when ?? true) !== true && <p>적용 조건 · {expression(p.when)}</p>}
          <p>{expectation(p)}</p>
        </article>
      ))}
    </details>
  );
}
