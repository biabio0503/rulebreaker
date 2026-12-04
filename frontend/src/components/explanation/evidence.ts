import type { RuleModel, Schemas } from "../../api/client";

export type Witness = Schemas["SemanticWitness-Output"];
export type Move = Schemas["BoardMove"];
export type Frame = Schemas["TraceFrame"];
export type Views = Frame["before"];
export type Side = "candidate" | "reference";
export type Location = Witness["locations"][number];
export type Jump = (
  line: number,
  column?: number,
  path?: (string | number)[],
) => void;
type Scalar = Witness["actual"];
export interface StepEvidence {
  targets?: { role: string; parameter?: string; value: Scalar }[] | null;
  changed_state_variables?: Record<string, string[]>;
  execution?: Pick<Schemas["StepDTO"], "guard" | "effects">;
  locations?: Location[];
}
export interface FindingDetail {
  finding_id: string;
  evidence_sha256: string;
  candidate_steps?: StepEvidence[];
  reference_steps?: StepEvidence[] | null;
  violation_step?: number | null;
}
interface Subject {
  model_id: string;
  revision_id?: string;
  source_sha256?: string;
  initial?: Views | null;
}
// Archived v1 packets may omit the optional details supplied by the live engine.
export interface Evidence {
  producer_commit?: string;
  input: Schemas["SemanticInput"];
  analysis: Schemas["SemanticReport"];
  candidate?: Subject;
  reference?: Subject | null;
  finding_details?: FindingDetail[];
}
export const unknownValue = "확인 불가";
export const value = (v: unknown): string =>
  v === undefined || v === null ? unknownValue : JSON.stringify(v);
export const findings = (e: Evidence) =>
  e.analysis.findings ?? (e.analysis.witness ? [e.analysis.witness] : []);

export function referenceContext(e: Evidence, index: number) {
  const inputs = Object.entries(e.analysis.reference_context?.[index] ?? {});
  if (!inputs.length) return;
  const steps = inputs.map(
    ([name, step]) => `${name} (${step ? step + "수 후" : "초기 상태"})`,
  );
  return `입력값 차이가 시작된 지점은 ${steps.join(", ")}입니다. 이 반례의 종점 판정에서 이 값을 두 판본 사이에서 함께 교환하자 결과도 서로 바뀌었습니다.`;
}
export function detailFor(e: Evidence, index: number) {
  const detail = e.finding_details?.[index];
  return detail && detail.evidence_sha256 === e.analysis.evidence_hashes[index]
    ? detail
    : undefined;
}
export function stepsFor(e: Evidence, index: number, side: Side) {
  const d = detailFor(e, index),
    w = findings(e)[index];
  if (!w || !d) return;
  const steps = side === "candidate" ? d.candidate_steps : d.reference_steps;
  const moves = side === "candidate" ? w.moves : w.reference_moves;
  if (!steps || !moves || steps.length !== moves.length) return;
  if (
    steps.some((step, i) =>
      step.targets?.some(
        (t) =>
          t.parameter !== undefined &&
          moves[i]?.params?.[t.parameter] !== t.value,
      ),
    )
  )
    return;
  return steps;
}
export function targetText(step?: StepEvidence) {
  if (!step?.targets) return unknownValue;
  return (
    step.targets.map((t) => t.role + " = " + value(t.value)).join(", ") ||
    "대상 없음"
  );
}
export const moveText = (m: Move) =>
  m.actor +
  " / " +
  m.action +
  (Object.keys(m.params ?? {}).length
    ? " (" +
      Object.entries(m.params ?? {})
        .map(([k, v]) => k + "=" + value(v))
        .join(", ") +
      ")"
    : "");

function entries(
  view?: Schemas["ActorView"],
): Record<string, Scalar | null | undefined> {
  if (!view) return {};
  return Object.fromEntries([
    ...Object.entries(view.state).map(([k, v]) => ["state." + k, v]),
    ...Object.entries(view.contribution).map(([k, v]) => [
      "contribution." + k,
      v,
    ]),
    ["reward", view.reward],
    ["terminal", view.terminal],
    ...(view.outcome != null ? [["outcome", view.outcome]] : []),
  ]);
}
export function rows(frame: Frame) {
  return [
    ...new Set([...Object.keys(frame.before), ...Object.keys(frame.after)]),
  ].flatMap((actor) => {
    const before = entries(frame.before[actor]),
      after = entries(frame.after[actor]);
    return [...new Set([...Object.keys(before), ...Object.keys(after)])].map(
      (name) => ({
        actor,
        name,
        before: before[name],
        after: after[name],
        changed: before[name] !== after[name],
      }),
    );
  });
}
// Describe only the declared duty and values recorded by the verifier.
function conditionSummary(w: Witness): string {
  const p = w.condition;
  if (!p) return "";
  const facts = w.observed;
  const parts: string[] = [];
  if (p.when !== undefined && p.when !== true)
    parts.push("적용 조건 " + value(p.when));
  if (p.action) parts.push("검사 행동 " + p.action);
  if (Object.keys(p.params ?? {}).length)
    parts.push("매개변수 조건 " + value(p.params));
  if (p.prerequisite_actions?.length) {
    parts.push("필요한 선행 순서 " + p.prerequisite_actions.join(" → "));
    if (typeof facts?.prerequisites_met === "boolean")
      parts.push(
        facts.prerequisites_met
          ? "이 수 직전에 순서 충족"
          : "이 수 직전에 순서 미충족",
      );
  }
  if (p.reset_action)
    parts.push("순서·횟수를 초기화하는 행동 " + p.reset_action);
  if (p.fulfill_action)
    parts.push("의무 주체가 이행할 행동 " + p.fulfill_action);
  if (p.within != null)
    parts.push(
      "기한 " +
        p.within +
        "수 · 기록된 경과 " +
        value(facts?.age) +
        "수" +
        (facts?.reason === "terminal" ? " · 미이행 상태에서 종료" : ""),
    );
  if (p.rotation)
    parts.push(
      "차례 " +
        value(facts?.previous_turn) +
        " 이후 기대 " +
        value(facts?.expected_turn) +
        ", 실제 " +
        value(facts?.next_turn),
    );
  if (p.limit != null) parts.push("허용 횟수 " + p.limit + "회");
  if (p.expect !== true && p.expect !== undefined)
    parts.push("검사식 " + value(p.expect));
  // The verifier records expression bindings alongside monitor metadata. A DSL
  // field shadowing a metadata name has a distinct field.* key in this packet.
  const metadata = new Set<string>();
  switch (p.kind) {
    case "response":
      for (const key of [
        "age",
        "within",
        "reason",
        ...(p.fulfill_action
          ? ["required_action", "matched_response_move"]
          : []),
      ])
        metadata.add(key);
      break;
    case "resource_conservation":
    case "resource_growth":
      metadata.add("total_before");
      if (facts?.total_before !== undefined)
        parts.push("행동 직전 가중 합계 " + value(facts.total_before));
      break;
  }
  if (
    [
      "permission",
      "transition",
      "resource_conservation",
      "resource_growth",
      "action_limit",
    ].includes(p.kind)
  )
    metadata.add("step_reason");
  if (p.rotation)
    for (const key of ["previous_turn", "expected_turn", "next_turn"])
      metadata.add(key);
  if (p.prerequisite_actions?.length) metadata.add("prerequisites_met");
  const operands = Object.entries(facts ?? {})
    .filter(([key]) => !metadata.has(key))
    .map(([key, operand]) => key + " = " + value(operand));
  if (operands.length) parts.push("종점에서 기록한 값 " + operands.join(", "));
  return parts.length ? " " + parts.join(" · ") + "." : "";
}
export function observation(
  w: Witness,
  detail?: FindingDetail,
): { step: number | null; firstStep: number | null; text: string } {
  const n = w.moves?.length,
    cert = w.certificate;
  if (w.kind === "reachability")
    return {
      step: null,
      firstStep: null,
      text: cert
        ? "완결된 도달 그래프에서 목표 " +
          value(w.observed?.target) +
          "를 관측하지 못했습니다. 도달 상태 " +
          cert.members +
          "개, 간선 " +
          cert.edges +
          "개입니다."
        : "도달 가능성 판정의 그래프 인증서를 확인할 수 없습니다.",
    };
  if (w.kind === "closed_cycle") {
    const start = w.loop_start;
    return {
      step: null,
      firstStep: null,
      text:
        cert && start != null && n != null && start >= 0 && start < n
          ? "닫힌 비종료 요소에 진입 " +
            start +
            "수, 순환 한 바퀴 " +
            (n - start) +
            "수입니다. 요소 안의 상태 " +
            cert.members +
            "개와 간선 " +
            cert.edges +
            "개가 근거입니다."
          : "순환의 진입점 또는 닫힌 요소의 근거를 확인할 수 없습니다.",
    };
  }
  const known = [
    "permission",
    "state",
    "reward",
    "contribution",
    "ledger",
    "terminal",
    "outcome",
    "invariant",
    "transition",
    "response",
    "action_limit",
    "resource_conservation",
    "resource_growth",
    "contradiction",
  ];
  const marker =
    w.first_violation_step === undefined
      ? detail?.violation_step
      : w.first_violation_step;
  const length = n !== undefined && n === (w.trace?.length ?? 0) ? n : null;
  const firstStep =
    marker != null &&
    length !== null &&
    Number.isInteger(marker) &&
    marker >= 0 &&
    marker <= length
      ? marker
      : null;
  const step =
    marker === undefined &&
    (known.includes(w.kind) || w.condition || w.kind === "deadlock")
      ? length
      : firstStep;
  const at =
    length === null
      ? "기록된 관측"
      : length === 0
        ? "초기 상태"
        : length +
          (w.kind === "permission" || w.condition?.kind === "permission"
            ? "수 시도"
            : "수 직후");
  const start =
    firstStep !== null && firstStep !== length
      ? (w.certainty === "CONFIRMED" ? "최초 위반은 " : "최초 차이는 ") +
        (firstStep === 0
          ? "초기 상태"
          : firstStep + "수 (" + moveText(w.moves![firstStep - 1]!) + ")") +
        "에서 관측했습니다. "
      : "";
  if (w.kind === "deadlock")
    return {
      step,
      firstStep,
      text:
        at +
        "의 비종료 상태에서 선택 " +
        value(w.observed?.tested_choices) +
        "개를 검사했고 합법 후속 상태가 없었습니다.",
    };
  return {
    step,
    firstStep,
    text:
      start +
      at +
      "에 " +
      w.actor +
      " 관점에서 " +
      w.property_id +
      (w.basis === "reference" ? "의 기준 판본 값은 " : "의 기대값은 ") +
      value(w.expected) +
      (w.basis === "reference" ? ", 분석 판본 값은 " : ", 관측값은 ") +
      value(w.actual) +
      "입니다." +
      conditionSummary(w),
  };
}
export const locText = (l: Location) =>
  l.side +
  " · " +
  (l.path.join(".") || "(문서)") +
  (l.line != null
    ? " · " + l.line + "행" + (l.column != null ? " " + l.column + "열" : "")
    : "");
export function frameSummary(w: Witness) {
  const last = w.moves?.at(-1),
    frame = w.trace?.at(-1);
  if (!last || !frame || w.moves?.length !== w.trace?.length) return "";
  const changes = rows(frame).filter((r) => r.changed && r.actor === w.actor);
  const items = changes
    .slice(0, 4)
    .map((r) => r.name + " " + value(r.before) + " → " + value(r.after));
  return (
    "종점 행동 " +
    moveText(last) +
    " 시도가 " +
    (frame.allowed ? "허용" : "거부") +
    "되었습니다 (" +
    frame.reason +
    "). " +
    (items.length
      ? items.join(", ") +
        (changes.length > 4 ? " 외 " + (changes.length - 4) + "개" : "") +
        "."
      : "")
  );
}

export function guardSummary(
  model: RuleModel,
  move?: Move,
  frame?: Frame,
  step?: StepEvidence,
) {
  const rule = model.actions.find((a) => a.id === move?.action);
  if (!rule || !frame || !move) return "";
  const guard = value(rule.guard ?? true);
  const result = step?.execution?.guard;
  return (
    "행동 " +
    move.action +
    "의 허용 조건은 " +
    guard +
    "입니다. " +
    (result == null
      ? "조건 평가 기록은 확인 불가입니다."
      : "이 단계의 평가 결과는 " + String(result) + "입니다.")
  );
}

// Simulator evidence is an optional supplement to the semantic all-actor frames.
export function simulationSteps(
  sim: Schemas["Simulation"],
  hash: string,
  w: Witness,
): StepEvidence[] | undefined {
  const moves = w.moves ?? [],
    frames = w.trace ?? [];
  const equalFields = (a: Record<string, Scalar>, b: Record<string, Scalar>) =>
    Object.keys(a).length === Object.keys(b).length &&
    Object.entries(a).every(
      ([key, v]) => Object.hasOwn(b, key) && b[key] === v,
    );
  const matchesView = (
    snapshot: Schemas["StepDTO"]["before"],
    view: Schemas["ActorView"] | undefined,
  ) =>
    snapshot && view
      ? snapshot.reward === view.reward &&
        equalFields(snapshot.state, view.state) &&
        equalFields(snapshot.contribution, view.contribution)
      : !snapshot && !view;
  if (
    sim.revision_hash !== hash ||
    sim.steps.length !== moves.length ||
    frames.length !== moves.length
  )
    return;
  for (const [i, s] of sim.steps.entries()) {
    const m = moves[i]!,
      f = frames[i]!,
      actual = s.move.params ?? {},
      expected = m.params ?? {};
    if (
      s.move.actor !== m.actor ||
      s.move.action !== m.action ||
      !equalFields(expected, actual) ||
      !matchesView(s.before, f.before[m.actor]) ||
      !matchesView(s.after, f.after[m.actor]) ||
      s.reason !== f.reason ||
      s.allowed !== f.allowed
    )
      return;
  }
  return sim.steps.map((s) => ({
    execution: { guard: s.guard, effects: s.effects },
  }));
}
