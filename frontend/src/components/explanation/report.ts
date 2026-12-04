import type { RuleModel } from "../../api/client";
import {
  findings,
  guardSummary,
  frameSummary,
  locText,
  moveText,
  detailFor,
  observation,
  referenceContext,
  rows,
  stepsFor,
  targetText,
  unknownValue,
  value,
  type Evidence,
  type Side,
} from "./evidence";
import { buildRules, traceDependencies } from "./dependencies";
import { decisionText, observationBasis, observationLimitText } from "./labels";

function code(v: unknown) {
  const text = String(v ?? unknownValue).replaceAll(/\s*\n\s*/g, " ");
  const width =
      Math.max(0, ...Array.from(text.matchAll(/`+/g), (m) => m[0].length)) + 1,
    fence = "`".repeat(width);
  return fence + " " + text + " " + fence;
}
export function markdown(e: Evidence, model?: RuleModel) {
  const a = e.analysis,
    graph = model && buildRules(model, e.input.contract.properties);
  const out = [
    "# 규칙 분석 보고서",
    "",
    "## 분석 범위",
    "",
    "- 규칙 · " +
      code(e.candidate?.model_id ?? model?.id) +
      " · 실행 해시 " +
      code(a.candidate_hash),
    "- 저장 판본 · " + code(e.candidate?.revision_id),
    ...(a.reference_hash
      ? ["- 기준 실행 해시 · " + code(a.reference_hash)]
      : []),
    "- 분석 모드 · " + code(a.mode),
    "- 판정 · " + code(a.status),
    "- 탐색 종료 · " + code(a.search_extent) + " · " + code(a.reason),
    "- 예산 · 깊이 " +
      a.bounds.depth +
      "수, 상태 " +
      a.bounds.states +
      "개, 전이 " +
      a.bounds.transitions +
      "회, " +
      a.bounds.seconds +
      "초",
    "- 실제 탐색 · 상태 " + a.states + "개, 행동 검사 " + a.transitions + "회",
    "",
    "## 검증 조건",
    "",
    "- 입력 계약 · " + code(value(e.input.contract)),
    ...(model && a.mode === "rules"
      ? ["- 규칙의 불변조건 · " + code(value(model.invariants ?? []))]
      : []),
    ...(model && a.mode !== "reference"
      ? ["- 명시된 검증 조건 · " + code(value(model.obligations ?? []))]
      : []),
    "- 조건별 검사 횟수 · " + code(value(a.coverage)),
    "",
    "## 발견 결과",
    "",
  ];
  if (!findings(e).length)
    out.push(
      "기록된 발견 항목이 없습니다. 판정은 " + code(a.status) + "입니다.",
    );
  findings(e).forEach((w, i) => {
    const impact = a.impacts[i],
      observed = observation(w, detailFor(e, i));
    out.push(
      "### " + (i + 1) + ". " + code(w.property_id),
      "",
      "- 유형 · " + code(w.kind) + " · 확실성 " + code(w.certainty),
      "- 영향도와 근거 · " +
        code(impact?.severity) +
        " · " +
        code(impact?.reason),
      "- 출처 · " + code(w.basis) + " · " + code(w.source),
      "- 조건 · " + code(w.condition ? value(w.condition) : w.property_id),
      "- 관측 주체 · " +
        code(w.actor) +
        " · 기대 " +
        code(value(w.expected)) +
        " · 실제 " +
        code(value(w.actual)),
      "- 이 반례의 발생 조건 · " +
        code(observed.text) +
        " " +
        code(frameSummary(w)),
      "- 추가 관측 · " + code(value(w.observed)),
      ...(w.counterfactual_causes?.length
        ? w.counterfactual_causes.map(
            (group, i) =>
              "- 종점 차이를 해소한 규칙 · 묶음 " +
              (i + 1) +
              " · " +
              group.map((l) => code(locText(l))).join(" + ") +
              " · 이 규칙을 기준 판본 값으로 함께 바꾸고 같은 행동열을 재생해 종점 일치 확인",
          )
        : [
            "- 원인 후보 · " +
              (w.causes?.map((l) => code(locText(l))).join(", ") ||
                unknownValue),
          ]),
      "- 관련 위치 · " +
        (w.locations.map((l) => code(locText(l))).join(", ") || unknownValue),
      "- 증거 해시 · " + code(a.evidence_hashes[i]),
    );
    if (w.certificate)
      out.push("- 그래프 인증서 · " + code(value(w.certificate)));
    const context = referenceContext(e, i);
    if (context) out.push("- 판본 차이의 발생 단계 · " + context);
    if (graph) {
      const d = traceDependencies(graph, w, stepsFor(e, i, "candidate"));
      out.push(
        "- 관련 규칙·변수 · " +
          ([...d.rules].map(code).join(", ") || unknownValue),
      );
      for (const h of d.history)
        out.push("- 판정 전의 관련 행동 · " + h.step + "수 · " + code(h.label));
      for (const link of d.links)
        out.push(
          "- 선행 행동 · " +
            link.from +
            "수 → " +
            link.to +
            "수 · " +
            code(link.actor) +
            " · " +
            code(link.variable) +
            "의 마지막 관측 변화와 정적 읽기",
        );
    }
    function trace(side: Side) {
      const isC = side === "candidate",
        frames = (isC ? w.trace : w.reference_trace) ?? [],
        moves = (isC ? w.moves : w.reference_moves) ?? [],
        steps = stepsFor(e, i, side);
      const initial = isC
        ? (w.initial ?? e.candidate?.initial)
        : (w.reference_initial ?? e.reference?.initial);
      out.push(
        "",
        "#### " + (isC ? "분석 규칙" : "기준 규칙") + "의 반례 기록",
        "",
        "- 초기 상태 · " +
          code(
            initial && Object.keys(initial).length
              ? value(initial)
              : unknownValue,
          ),
      );
      moves.forEach((m, j) => {
        const f = frames[j],
          s = steps?.[j];
        out.push(
          "",
          j +
            1 +
            ". " +
            code(moveText(m)) +
            (observed.firstStep === j + 1
              ? " · " +
                (w.certainty === "CONFIRMED" ? "최초 위반" : "최초 차이")
              : "") +
            (moves.length === j + 1 ? " · 반례 종점" : ""),
          "   - 대상 · " +
            code(targetText(s)) +
            " · 행동 결과 " +
            code(f?.reason) +
            " · 허용 " +
            code(value(f?.allowed)),
          ...(isC && model
            ? ["   - 선언된 허용 조건 · " + code(guardSummary(model, m, f, s))]
            : []),
          "   - guard · " +
            code(value(s?.execution?.guard)) +
            " · 효과별 평가·실행 " +
            code(value(s?.execution?.effects)),
          "   - 이전 상태 · " + code(value(f?.before)),
          "   - 이후 상태 · " + code(value(f?.after)),
          "   - 변화 · " +
            (f
              ? rows(f)
                  .filter((r) => r.changed)
                  .map((r) =>
                    code(
                      r.actor +
                        " / " +
                        r.name +
                        " " +
                        value(r.before) +
                        " → " +
                        value(r.after),
                    ),
                  )
                  .join(", ") || "변화 없음"
              : unknownValue),
        );
        if (s?.locations?.length)
          out.push(
            "   - 수별 위치 · " +
              s.locations.map((l) => code(locText(l))).join(", "),
          );
      });
    }
    trace("candidate");
    if (a.mode === "reference") trace("reference");
  });
  const limits = a.state_observation_limits ?? [];
  if (a.state_observations?.length || limits.length) {
    out.push("", "## 추가로 관찰된 상태 차이", "");
    if (limits.length) out.push(observationLimitText(limits), "");
    for (const item of a.state_observations ?? []) {
      const moves = item.moves ?? [];
      out.push(
        "### " +
          code(item.reference_actor + " / " + item.field) +
          " · " +
          moves.length +
          "수",
        "",
        "- 관찰 근거 · " + observationBasis[item.basis],
        "- 분석 규칙 · " +
          code(item.actor + " / " + item.candidate_field) +
          " · " +
          decisionText(item.candidate_allowed) +
          " · " +
          code(value(item.candidate_before)) +
          " → " +
          code(value(item.candidate_after)),
        "- 정상 기준 · " +
          code(item.reference_actor + " / " + item.field) +
          " · " +
          decisionText(item.reference_allowed) +
          " · " +
          code(value(item.reference_before)) +
          " → " +
          code(value(item.reference_after)),
      );
      if (Object.keys(item.context ?? {}).length)
        out.push(
          "- 두 판본에서 같았던 행동 전 조건 · " + code(value(item.context)),
        );
      if (item.read_by?.length)
        out.push(
          "- 이 상태를 읽은 규칙 · " + item.read_by.map(code).join(", "),
        );
      const readMoves = item.read_moves ?? [];
      const hasRead = readMoves.length > moves.length;
      const path = hasRead ? readMoves : moves;
      const other =
        (hasRead ? item.reference_read_moves : item.reference_moves) ?? [];
      path.forEach((move, i) => {
        const ref = other[i];
        out.push(
          i +
            1 +
            ". 분석 규칙 " +
            code(moveText(move)) +
            " · 정상 기준 " +
            code(ref && moveText(ref)) +
            (i + 1 === moves.length
              ? " · 상태 관찰"
              : hasRead && i + 1 === path.length
                ? " · 후속 판독"
                : ""),
        );
      });
    }
  }
  out.push(
    "",
    "## 분석 한계",
    "",
    "이 기록의 관측값과 근거는 위 규칙 해시, 검증 조건 및 탐색 범위에 해당합니다. 개별 경로만으로 모든 발생 조건이나 과거 수정 위치를 확정할 수 없습니다. 제공되지 않은 실행·대상 정보는 확인 불가로 표시합니다.",
  );
  return out.join("\n") + "\n";
}
