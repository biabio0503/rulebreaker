import type { RuleModel, Schemas } from "../../api/client";
import {
  findings,
  guardSummary,
  frameSummary,
  locText,
  moveText,
  detailFor,
  observation,
  rows,
  stepsFor,
  targetText,
  unknownValue,
  value,
  type Evidence,
} from "./evidence";
import { buildRules, traceDependencies } from "./dependencies";

import {
  areaRows,
  coverageStatuses,
  observationRows,
  relationRows,
  staticRows,
  type Coverage,
  type CoverageRow,
} from "./coverage";

function code(v: unknown) {
  const text = String(v ?? unknownValue).replaceAll(/\s*\n\s*/g, " ");
  const width =
      Math.max(0, ...Array.from(text.matchAll(/`+/g), (m) => m[0].length)) + 1,
    fence = "`".repeat(width);
  return fence + " " + text + " " + fence;
}
function coverageSection(c: Coverage): string[] {
  const bullets = (rows: CoverageRow[]) =>
    rows.map(([label, text]) => "- " + label + " · " + code(text));
  const out = [
    "",
    "## 설계 계약 커버리지",
    "",
    c.scope_note,
    "",
    ...bullets(areaRows(c)),
    "",
    ...bullets(staticRows(c.static)),
  ];
  for (const [id, duty] of Object.entries(c.dynamic)) {
    out.push(
      "",
      "### " + code(id) + " · " + coverageStatuses[duty.status],
      "",
      ...bullets(observationRows(duty)),
    );
    const relation = c.static.duties[id];
    if (relation) out.push("", ...bullets(relationRows(relation)));
  }
  return out;
}

export function markdown(
  e: Evidence,
  model?: RuleModel,
  causeResults: Record<string, Schemas["CauseAnalysis"]> = {},
) {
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
    ...(model
      ? ["- 명시된 검증 조건 · " + code(value(model.obligations ?? []))]
      : []),
    ...(a.symmetry
      ? [
          "",
          "## 행동 대칭성",
          "",
          "- 추정 속성 " +
            a.symmetry.candidates.length +
            "개 · " +
            (a.symmetry.complete ? "검사 완료" : "검사 일부 완료") +
            " · " +
            code(a.symmetry.reason),
          ...(a.symmetry.contract_status
            ? ["- 계약 단독 판정 · " + code(a.symmetry.contract_status)]
            : []),
          ...a.symmetry.candidates.map(
            (p) =>
              "- " +
              code(p.id) +
              " · " +
              code(p.action) +
              " · " +
              code(p.kind) +
              " · " +
              code(p.expect) +
              " · 검사 " +
              (a.symmetry?.observations[p.id] ?? 0) +
              "회",
          ),
        ]
      : []),
    ...(a.contract_coverage
      ? coverageSection(a.contract_coverage)
      : ["- 조건별 검사 횟수 · " + code(value(a.coverage))]),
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
      "- 원인 후보 · " +
        (w.causes?.map((l) => code(locText(l))).join(", ") || unknownValue),
      "- 관련 위치 · " +
        (w.locations.map((l) => code(locText(l))).join(", ") || unknownValue),
      "- 증거 해시 · " + code(a.evidence_hashes[i]),
    );
    const digest = a.evidence_hashes[i];
    const cause = digest ? causeResults[digest] : undefined;
    if (cause) {
      const sites = (group: Schemas["CauseAnalysis"]["candidates"]) =>
        group.map((site) => code(locText(site))).join(", ") || "없음";
      out.push(
        "- 위반을 관측한 규칙 위치 · " + sites(cause.observation_sites),
        "- 직접 행동 · " +
          (cause.direct_move ? code(moveText(cause.direct_move)) : "없음"),
        "- 선행 상태를 만든 행동 · " +
          (cause.predecessors.map((m) => code(moveText(m))).join(" → ") ||
            "없음"),
        "- 수정할 원인 규칙 후보 · " + sites(cause.candidates),
        "- 개입 범위 안에서 검산한 최소 원인 집합 · " +
          (cause.minimal_sets
            .map((g, n) => n + 1 + ". {" + sites(g) + "}")
            .join(" 또는 ") || "없음"),
        "- 최소성의 적용 범위 · " + code(cause.scope),
        "- 개입 검사 · " +
          (cause.complete ? "완료" : "제한") +
          " · 검사한 개입 " +
          cause.interventions_tested +
          "개 · 보호 시나리오 " +
          cause.protected_checked +
          "개",
      );
    }
    for (const intervention of cause?.interventions ?? []) {
      const edits = intervention.edits.map(
        (edit) =>
          code(edit.path.join(".")) +
          " " +
          code(JSON.stringify(edit.before)) +
          " → " +
          code(JSON.stringify(edit.after)),
      );
      out.push(
        "- 검산한 규칙 변경 · " +
          edits.join(", ") +
          " · 보호 시나리오 " +
          intervention.protected_scenarios +
          "개 · 계약 상태 " +
          intervention.contract_states +
          "개 · 전이 시도 " +
          intervention.contract_transitions +
          "회",
      );
    }
    if (w.certificate)
      out.push("- 그래프 인증서 · " + code(value(w.certificate)));
    if (graph) {
      const d = traceDependencies(graph, w, stepsFor(e, i));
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
    const frames = w.trace ?? [],
      moves = w.moves ?? [],
      steps = stepsFor(e, i),
      initial = w.initial ?? e.candidate?.initial;
    out.push(
      "",
      "#### 분석 규칙의 반례 기록",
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
            ? " · " + (w.certainty === "CONFIRMED" ? "최초 위반" : "최초 차이")
            : "") +
          (moves.length === j + 1 ? " · 반례 종점" : ""),
        "   - 대상 · " +
          code(targetText(s)) +
          " · 행동 결과 " +
          code(f?.reason) +
          " · 허용 " +
          code(value(f?.allowed)),
        ...(model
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
  });
  out.push(
    "",
    "## 분석 한계",
    "",
    "이 기록의 관측값과 근거는 위 규칙 해시, 검증 조건 및 탐색 범위에 해당합니다. 개별 경로만으로 모든 발생 조건이나 과거 수정 위치를 확정할 수 없습니다. 제공되지 않은 실행·대상 정보는 확인 불가로 표시합니다.",
  );
  return out.join("\n") + "\n";
}
