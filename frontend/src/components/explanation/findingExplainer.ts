import type { RuleModel } from "../../api/client";
import {
  detailFor,
  findings,
  observation,
  rows,
  type Evidence,
  type Location,
} from "./evidence";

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
  const title = `${subject} · ${description}${witness.certainty === "CONFIRMED" ? "" : " (확인 필요)"}`;
  const steps = (witness.moves ?? []).map((move, i) => ({
    number: i + 1,
    move,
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
  const locations: Location[] = witness.locations ?? [];
  return {
    findingId: detail?.finding_id ?? `F-${index + 1}`,
    title,
    summary: witness.source || observed.text,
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
        ? ["확정 결함이 아닙니다. 설계 의도를 확인하세요."]
        : []),
      ...(evidence.analysis.search_extent !== "exhaustive"
        ? ["탐색이 완료되지 않아 미발견 영역이 남을 수 있습니다."]
        : []),
    ],
  };
}
