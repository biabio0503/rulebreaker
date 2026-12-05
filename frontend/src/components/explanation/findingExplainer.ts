import type { RuleModel } from "../../api/client";
import {
  detailFor,
  findings,
  observation,
  rows,
  type Evidence,
  type Location,
  type FindingDetail,
  value,
} from "./evidence";

type Outcome = NonNullable<FindingDetail["expectation"]>;
export const signed = (n: number) => (n > 0 ? "+" : "") + n;

// Use only own keys. Identifiers such as "constructor" are valid model names.
function displayName(names: Record<string, string> | undefined, id: string) {
  return names && Object.hasOwn(names, id) ? names[id] || id : id;
}
export function stateName(model: RuleModel, id: string) {
  return displayName(model.game?.state_names, id);
}
export function resultValue(
  model: RuleModel,
  out: Outcome,
  result: unknown,
): string {
  if (out.kind === "permission" && typeof result === "boolean")
    return result ? "허용" : "거부";
  if (typeof result === "boolean") return result ? "참" : "거짓";
  const field =
    out.field && Object.hasOwn(model.state, out.field)
      ? model.state[out.field]
      : null;
  return typeof result === "string"
    ? displayName(field?.type === "enum" ? field.labels : undefined, result)
    : value(result);
}
export function expectedText(model: RuleModel, out: Outcome): string {
  const v = resultValue(model, out, out.expected);
  switch (out.kind) {
    case "upper":
      return v + (out.inclusive ? " 이하" : " 미만");
    case "lower":
      return v + (out.inclusive ? " 이상" : " 초과");
    case "different":
      return v + " 이외의 값";
    case "range":
      return (out.children ?? [])
        .map((child) => expectedText(model, child))
        .join(" · ");
    case "all":
      return "모든 조건 충족";
    case "any":
      return "조건 중 하나 이상 충족";
    case "unavailable":
      return "확인 불가";
    default:
      return v;
  }
}
/** A presentation of recorded evidence; it never changes or reruns the analysis. */
export function explainFinding(
  evidence: Evidence,
  model: RuleModel,
  index: number,
) {
  const witness = findings(evidence)[index];
  if (!witness) return undefined;
  const detail = detailFor(evidence, index);
  const observed = observation(witness, detail);
  const action =
    witness.condition?.action ??
    (observed.firstStep != null && observed.firstStep > 0
      ? witness.moves?.[observed.firstStep - 1]?.action
      : undefined);
  const subject = action ? `행동 ${action}` : `조건 ${witness.property_id}`;
  const descriptions: Record<string, string> = {
    permission: "허용 결과가 검증 조건과 다름",
    transition: "실행 후 상태가 검증 조건과 다름",
    invariant: "불변 조건이 성립하지 않음",
    resource_conservation: "자원 보존 조건이 성립하지 않음",
    resource_growth: "자원 변화 조건이 성립하지 않음",
    action_limit: "행동 횟수 조건이 성립하지 않음",
    response: "기한 내 이행 조건이 성립하지 않음",
    deadlock: "종료하지 않은 상태에서 후속 행동이 없음",
    closed_cycle: "종료하지 않는 닫힌 순환이 발견됨",
    reachability: "목표 상태에 도달하지 못함",
    terminal: "종료 결과가 검증 조건과 다름",
  };
  const kind = witness.condition?.kind ?? witness.kind;
  const validCycle =
    witness.certificate &&
    witness.loop_start != null &&
    witness.loop_start >= 0 &&
    witness.loop_start < (witness.moves?.length ?? 0);
  const description =
    kind === "reachability" && !witness.certificate
      ? "도달성 근거 확인 불가"
      : kind === "closed_cycle" && !validCycle
        ? "순환 근거 확인 불가"
        : (descriptions[kind] ?? "기록된 검증 결과 확인 필요");
  const out = detail?.expectation;
  const actorName = (id: string) => displayName(model.game?.roles, id);
  const actionName = (id: string) => displayName(model.game?.action_names, id);
  const endpointMove = witness.moves?.at(-1);
  const comparisonAction =
    endpointMove && witness.moves?.length === witness.trace?.length
      ? actionName(endpointMove.action)
      : undefined;
  const when = comparisonAction ? comparisonAction + " 후 " : "";
  const field = out?.field ? stateName(model, out.field) : undefined;
  let headline = subject + " · " + description;
  if (
    out?.kind === "permission" &&
    typeof out.expected === "boolean" &&
    out.expected !== out.actual
  ) {
    headline =
      (comparisonAction ?? subject) +
      " · " +
      (out.expected
        ? "허용해야 할 행동이 거부됨"
        : "거부해야 할 행동이 허용됨");
  } else if (out?.kind === "exact" && field && out.difference) {
    headline =
      when +
      field +
      " 값이 기대보다 " +
      Math.abs(out.difference) +
      (out.difference > 0 ? " 높음" : " 낮음");
  } else if (
    out &&
    field &&
    ["range", "upper", "lower", "different", "exact"].includes(out.kind)
  ) {
    headline =
      when +
      field +
      " 조건 불충족 · 기대 " +
      expectedText(model, out) +
      ", 실제 " +
      resultValue(model, out, out.actual);
  } else if (out?.kind === "all" || out?.kind === "any") {
    headline =
      when +
      (out.kind === "any"
        ? "대안 조건을 하나도 충족하지 못함"
        : "함께 지켜야 할 조건을 모두 충족하지 못함");
  }
  const title =
    headline + (witness.certainty === "CONFIRMED" ? "" : " (확인 필요)");
  const steps = (witness.moves ?? []).map((move, i) => ({
    number: i + 1,
    move,
    actorLabel: actorName(move.actor),
    actionLabel: actionName(move.action),
    frame:
      witness.trace?.length === witness.moves?.length
        ? witness.trace?.[i]
        : undefined,
    firstViolation: observed.firstStep === i + 1,
  }));
  // Bind observed operands only to the endpoint, where the verifier records them.
  const endpoint =
    witness.trace?.length === witness.moves?.length
      ? witness.trace?.at(-1)
      : undefined;
  const changes = endpoint
    ? rows(endpoint)
        .filter((row) => row.changed)
        .map((row) => {
          const field = row.name.startsWith("state.")
            ? row.name.slice(6)
            : undefined;
          const facts = witness.observed ?? {};
          const related =
            row.actor === witness.actor &&
            field !== undefined &&
            ((row.before !== undefined &&
              Object.hasOwn(facts, `pre_${field}`) &&
              facts[`pre_${field}`] === row.before) ||
              (row.after !== undefined &&
                Object.hasOwn(facts, `post_${field}`) &&
                facts[`post_${field}`] === row.after));
          return { ...row, related };
        })
        .sort((a, b) => Number(b.related) - Number(a.related))
    : [];
  const actionIndex = action
    ? model.actions.findIndex((item) => item.id === action)
    : -1;
  const role = actorName(witness.actor);
  const situation = steps.length
    ? `마지막 행동은 ${steps.at(-1)!.actorLabel}의 ‘${steps.at(-1)!.actionLabel}’입니다.`
    : observed.firstStep === 0
      ? `${role}의 초기 상태에서 조건을 검사했습니다.`
      : observed.text;
  const summary =
    witness.source && /[가-힣]/.test(witness.source)
      ? witness.source + " " + situation
      : situation;
  const instruction =
    out?.kind === "permission"
      ? "행동의 허용 조건과 예외가 계약의 적용 조건에 맞는지 확인하세요."
      : out &&
          field &&
          typeof out.expected_delta === "number" &&
          typeof out.actual_delta === "number"
        ? `${field} 변경 효과를 확인하세요. 이 단계의 기대 변화량은 ${signed(out.expected_delta)}, 실제 변화량은 ${signed(out.actual_delta)}입니다.`
        : "기록된 상태 변화와 계약을 대조하고, 관련 위치를 수정한 뒤 동일 조건으로 재검증하세요.";
  const locations: Location[] = witness.locations ?? [];
  return {
    findingId: detail?.finding_id ?? `F-${index + 1}`,
    title,
    summary,
    outcome: out,
    instruction,
    actionDescription: model.actions[actionIndex]?.description,
    classification: witness.certainty,
    triggerConditions: witness.condition?.when,
    steps,
    firstViolation: observed.firstStep,
    expected: witness.expected,
    actual: witness.actual,
    expression: witness.condition?.expect,
    observed: witness.observed ?? {},
    changes,
    hasEndpoint: endpoint !== undefined,
    action,
    actionPath:
      actionIndex >= 0
        ? (["actions", actionIndex, "id"] as (string | number)[])
        : null,
    contractId: witness.property_id,
    locations,
    causeCandidates: witness.causes ?? [],
    limitations: [
      ...(observed.firstStep === null
        ? ["최초 위반 시점은 기록에서 확인할 수 없습니다."]
        : []),
      ...(witness.certainty !== "CONFIRMED"
        ? ["의도된 예외인지 규칙 작성자의 설계 의도를 확인하세요."]
        : []),
      ...(evidence.analysis.search_extent !== "exhaustive"
        ? ["탐색이 완료되지 않아 미발견 영역이 남을 수 있습니다."]
        : []),
    ],
  };
}
