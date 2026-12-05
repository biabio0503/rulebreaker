import type { Schemas } from "../../api/client";

export type Coverage = NonNullable<
  Schemas["SemanticReport"]["contract_coverage"]
>;
type Results = Coverage["dynamic"][string];
type Relations = Coverage["static"]["duties"][string];
export type CoverageRow = [string, string];

export const coverageStatuses: Record<Results["status"], string> = {
  exercised: "실제 적용되어 검증됨",
  vacuous: "완전 탐색에서 적용 가능한 상태 없음",
  not_reached_within_bounds: "제한 탐색에서 적용 상태 미발견",
  violated: "적용 상태에서 위반 발견",
  incomplete: "검증 불완전",
};

const list = (names: readonly string[] = []) => names.join(", ") || "없음";
const mapping = (fields: Record<string, string[]> = {}) =>
  list(
    Object.entries(fields).map(
      ([action, names]) => action + " → " + list(names),
    ),
  );

export function areaRows(c: Coverage): CoverageRow[] {
  return [
    ["검증된 행동", list(c.verified_actions)],
    ["미검증 행동", list(c.unverified_actions)],
    ["검증된 상태 변수", list(c.verified_variables)],
    ["미검증 상태 변수", list(c.unverified_variables)],
    ["적용되지 않은 계약", list(c.unapplied_contracts)],
    ["추가 계약 검토 · 행동", list(c.additional_contract_actions)],
    ["추가 계약 검토 · 상태 변수", list(c.additional_contract_variables)],
    ["탐색 제한이 남은 계약", list(c.limited_contracts)],
    ["탐색 제한이 남은 행동", list(c.limited_actions)],
    ["탐색 제한이 남은 상태 변수", list(c.limited_variables)],
  ];
}

export function staticRows(c: Coverage["static"]): CoverageRow[] {
  return [
    ["직접 참조되지 않은 행동", list(c.unreferenced_actions)],
    ["어떤 계약도 읽지 않는 상태 변수", list(c.unobserved_variables)],
    ["중복 후보", list(c.duplicate_candidates.map((pair) => pair.join(" ↔ ")))],
    ["충돌 후보", list(c.conflict_candidates.map((pair) => pair.join(" ↔ ")))],
  ];
}

export function observationRows(d: Results): CoverageRow[] {
  return [
    ["검사 기회", d.opportunities + "회"],
    ["전제 성립", d.antecedent_true + "회"],
    ["실제 적용", d.applications + "회"],
    ["실제 검사", d.checks + "회"],
    ["위반", d.violations + "회"],
    ["관련 상태 도달", d.related_state_reached ? "관측됨" : "미관측"],
    ["실행된 관련 행동", list(d.executed_actions)],
    ["검사한 행동", list(d.checked_actions)],
    ["검사한 상태 변수", list(d.checked_variables)],
  ];
}

export function relationRows(r: Relations): CoverageRow[] {
  return [
    ["직접 참조 행동", list(r.direct_actions)],
    ["판정 대상 행동", list(r.assertion_actions)],
    ["읽는 상태 변수", list(r.read_variables)],
    ["선행 상태에서 읽는 변수", list(r.pre_variables)],
    ["제약 대상 변수", list(r.constraint_variables)],
    ["제약할 수 있는 행동 효과", mapping(r.constrained_effects)],
    ["간접 의존 행동", list(r.indirect_actions)],
    ["간접 의존 변수", list(r.indirect_variables)],
    ["행동별 읽기 의존성", mapping(r.dependency_reads)],
    ["행동별 쓰기 의존성", mapping(r.dependency_writes)],
  ];
}
