import type { Schemas } from "../../api/client";

export const labels: Record<string, string> = {
  CONFIRMED: "확정 결함",
  PROVEN: "도달 가능한 전체 범위에서 조건 충족",
  NEEDS_INTENT: "설계 의도 확인 필요",
  INCONCLUSIVE: "분석 불가 또는 미완료",
  BOUNDED_NO_FINDING: "제한된 범위에서 미발견",
  POTENTIAL_RISK: "잠재적 위험",
  explicit: "입력 규칙",
  inferred: "추론한 관례",
  structural: "구조적 조건",
  intent: "사용자 설계 의도",
  rules: "입력 규칙",
  reachable_state_space_exhausted: "도달 상태 전체 탐색",
  exhaustive: "도달 가능한 상태 전체를 검사함",
  partial: "전체 탐색 전에 중단됨",
  invalid_input: "입력 규칙과 검증 조건의 호환성을 확인하세요",
  evaluation_error: "수식을 계산할 수 없는 상태가 있습니다",
  evidence_size_limit: "실행 근거 크기 한도",
  independent_witness_depth_limit: "독립 원인 탐색의 깊이 한도",
  cancelled: "탐색 취소",
  depth_limit: "깊이 한도",
  timeout: "시간 한도",
  state_limit: "상태 수 한도",
  transition_limit: "행동 검사 한도",
  unexercised_property: "적용된 적 없는 조건",
  all_candidates_witnessed: "모든 추정 속성의 실행 차이 확인",
  no_structural_candidates: "비교할 다수 패턴 없음",
  all_properties_have_counterexamples: "지정한 각 조건의 반례 발견",
  no_explicit_safety_or_progress_obligation: "검사할 설계 의도를 입력하세요.",
};

export function analysisStatus(report: Schemas["SemanticReport"]) {
  if (
    report.status === "INCONCLUSIVE" &&
    report.reason === "unexercised_property"
  )
    return "미적용 계약으로 판정 보류";
  return labels[report.status] ?? report.status;
}

export const severity: Record<string, string> = {
  high: "높음",
  medium: "중간",
  unrated: "미정",
};
export const impactReason: Record<string, string> = {
  game_result_or_progress: "승패·종료 또는 필수 진행에 영향",
  observable_rule_violation: "명시한 행동·상태 조건 위반",
  intent_not_confirmed: "영향도 판정에 설계 의도 확인 필요",
};
