import { renderToStaticMarkup } from "react-dom/server";
import { parse } from "yaml";
import { expect, test } from "vitest";
import type { RuleModel, Schemas } from "../../../src/api/client";
import { AnalysisResults } from "../../../src/components/explanation/AnalysisResults";
import {
  buildRules,
  traceDependencies,
} from "../../../src/components/explanation/dependencies";
import {
  observation,
  rows,
  simulationSteps,
  stepsFor,
  targetText,
  type Evidence,
  type Witness,
} from "../../../src/components/explanation/evidence";
import { markdown } from "../../../src/components/explanation/report";
import defect from "../../../../docs/parallel/fixtures/defect.json";
import normal from "../../../../docs/parallel/fixtures/normal.json";
import deadlock from "../../../../docs/parallel/fixtures/deadlock.json";
import cycle from "../../../../docs/parallel/fixtures/cycle.json";
import unreachable from "../../../../docs/parallel/fixtures/unreachable.json";

function read(raw: unknown): Evidence {
  return structuredClone(raw) as Evidence;
}
test("shows partial state observations independently when no item was retained", () => {
  const evidence = read(normal);
  evidence.analysis.state_observation_limits = [
    "timeout",
    "retention_limit",
    "report_limit",
    "site_limit",
  ];
  evidence.analysis.state_observations = [];
  const model: RuleModel = parse(evidence.input.source);
  const html = renderToStaticMarkup(
    <AnalysisResults
      model={model}
      evidence={evidence}
      jump={() => {}}
      replay={async () => false}
    />,
  );
  for (const text of [
    "추가로 관찰된 상태 차이",
    "관찰 시간 한도",
    "경로 보관 한도",
    "보고서 항목 수 한도",
    "관찰 위치 수 한도",
  ]) {
    expect(html).toContain(text);
    expect(markdown(evidence, model)).toContain(text);
  }
  expect(html).toContain("도달 가능한 전체 범위에서 조건 충족");
  expect(html).not.toContain("두 판본에서 관찰 수순 재생");
});
test.each([
  [normal, "도달 가능한 전체 범위에서 조건 충족"],
  [defect, "state.n"],
  [cycle, "순환 한 바퀴 2수"],
  [unreachable, "도달 상태 2개"],
  [deadlock, "선택 2개"],
] as const)(
  "renders the common envelope with its actual verdict and observations (%#)",
  (raw, text) => {
    const evidence = read(raw),
      model: RuleModel = parse(evidence.input.source);
    const html = renderToStaticMarkup(
      <AnalysisResults
        model={model}
        evidence={evidence}
        jump={() => {}}
        replay={async () => false}
      />,
    );
    expect(html).toContain(text);
    expect(html).toContain(evidence.analysis.candidate_hash);
  },
);
test("leaves absent targets, null conditions, unconfirmed and future evidence explicit", () => {
  const e = read(defect),
    w = e.analysis.findings![0]!,
    step = e.finding_details![0]!.candidate_steps![0]!;
  expect(targetText({ targets: [] })).toBe("대상 없음");
  expect(targetText({})).toBe("확인 불가");
  step.targets![0]!.value = false;
  expect(stepsFor(e, 0, "candidate")).toBeUndefined();
  delete step.targets;
  step.execution!.guard = null;
  step.execution!.effects[0]!.fired = false;
  w.kind = "future_observation";
  w.certainty = "NEEDS_INTENT";
  w.causes = [];
  w.locations = [];
  expect(observation(w).step).toBeNull();
  const report = markdown(e);
  expect(report).toContain("future_observation");
  expect(report).toContain("NEEDS_INTENT");
  expect(report).toContain("확인 불가");
  expect(report).not.toContain("증인에서 판정된 단계");
  e.analysis.status = "INCONCLUSIVE";
  e.analysis.search_extent = "exhaustive";
  e.analysis.reason = "unexercised_property";
  expect(markdown(e)).toContain("unexercised_property");
});
function sequence() {
  const w = read(defect).analysis.findings![0]!;
  const model: RuleModel = parse(defect.input.source);
  model.actions = ["prime", "finish"].map((id, i) => ({
    id,
    guard: true,
    effects: [{ if: true, set: "n", value: i + 1 }],
  }));
  const last = w.trace![0]!,
    first = structuredClone(last);
  last.before = structuredClone(first.after);
  for (const view of Object.values(first.after)) view.state.n = 1;
  for (const view of Object.values(last.before)) view.state.n = 1;
  w.moves = [
    { actor: "south", action: "prime" },
    { actor: "north", action: "finish" },
  ];
  w.trace = [first, last];
  w.causes = [];
  w.locations = [];
  return { w, model };
}
function condition(expect: string): Schemas["SemanticProperty"] {
  return {
    id: "check",
    kind: "transition",
    basis: "intent",
    source: "designer",
    when: true,
    expect,
    exempt_when: false,
    balance: 0,
    action: "finish",
  };
}
test("follows pre-state reads to the prior writer even if the failing move overwrote that field", () => {
  const { w, model } = sequence();
  w.condition = condition("pre_n == 0");
  w.locations = [{ side: "intent", path: ["properties", 0] }];
  const g = buildRules(model, [w.condition]);
  expect(g.edges).toContainEqual({
    source: "state:n",
    target: "properties.0",
    kind: "read",
  });
  const slice = traceDependencies(g, w);
  expect(slice.links).toEqual([
    { from: 1, to: 2, actor: "north", variable: "state:n" },
  ]);
  expect(slice.rules).toContain("properties.0");
  expect(slice.rules).toContain("prime.effects.0");
});
test("traces cumulative reward to the previous increment and ignores unrelated player balances", () => {
  const { w, model } = sequence();
  w.kind = "reward";
  w.property_id = "reward";
  model.actions.forEach((a) => (a.effects = [{ if: true, add_reward: 1 }]));
  w.moves![0]!.actor = "north";
  w.trace!.forEach((f, i) => {
    for (const v of [...Object.values(f.before), ...Object.values(f.after)])
      v.state.n = 0;
    f.before.north!.reward = i;
    f.after.north!.reward = i + 1;
  });
  expect(traceDependencies(buildRules(model), w).links).toEqual([
    { from: 1, to: 2, actor: "north", variable: "reward" },
  ]);
  w.moves![1]!.actor = "south";
  w.actor = "south";
  w.trace![1]!.before.north!.reward = 1;
  w.trace![1]!.after.north!.reward = 1;
  w.trace![1]!.after.south!.reward = 1;
  expect(traceDependencies(buildRules(model), w).links).toEqual([]);
});
test("a rejected attempt can precede guard evaluation, and a missing action is not a rule", () => {
  const { w, model } = sequence();
  model.actions[1]!.guard = "n > 0";
  const last = w.trace![1]!;
  last.allowed = false;
  last.reason = "ACTOR_RESTRICTED";
  last.after = structuredClone(last.before);
  const graph = buildRules(model);
  expect(
    traceDependencies(graph, w, [
      {},
      { execution: { guard: null, effects: [] } },
    ]).links,
  ).toEqual([]);
  w.moves![1]!.action = "undeclared";
  expect([...traceDependencies(graph, w).rules]).not.toContain(
    "action:undeclared",
  );
});
test("matches simulator identity, typed parameters, frames and verdicts before binding executed effects", () => {
  const e = read(defect),
    w = e.analysis.findings![0]!,
    f = w.trace![0]!,
    move = w.moves![0]!;
  const sim: Schemas["Simulation"] = {
    revision_hash: e.analysis.candidate_hash,
    initial: {},
    final: {},
    steps: [
      {
        move,
        before: f.before.north!,
        after: f.after.north!,
        allowed: f.allowed,
        reason: f.reason,
        detail: "",
        ...stepsFor(e, 0, "candidate")![0]!.execution!,
      },
    ],
  };
  expect(
    simulationSteps(sim, sim.revision_hash, w)?.[0]?.execution?.effects[0]
      ?.fired,
  ).toBe(true);
  expect(simulationSteps(sim, "wrong", w)).toBeUndefined();
  sim.steps[0]!.before = { ...f.before.north!, state: { n: false } };
  expect(simulationSteps(sim, sim.revision_hash, w)).toBeUndefined();
  f.after.north!.state.n = false;
  expect(rows(f).find((r) => r.name === "state.n")?.changed).toBe(true);
});
test("uses step zero for a recorded initial violation and preserves missing trace evidence", () => {
  const w: Witness = read(defect).analysis.findings![0]!;
  w.trace = [];
  w.moves = [];
  expect(observation(w).step).toBe(0);
  w.moves = [{ actor: "north", action: "give" }];
  expect(observation(w).step).toBeNull();
});

test("keeps prior accepted moves in a count witness when they changed no state variables", () => {
  const { w, model } = sequence();
  w.condition = {
    ...condition("true"),
    kind: "action_limit",
    limit: 1,
    action: "finish",
    reset_action: "prime",
  };
  w.moves = [
    { actor: "north", action: "finish" },
    { actor: "north", action: "finish" },
  ];
  for (const f of w.trace!) f.after = structuredClone(f.before);
  const graph = buildRules(model, [w.condition]);
  expect(graph.edges).toContainEqual({
    source: "action:prime",
    target: "properties.0",
    kind: "trigger",
  });
  const slice = traceDependencies(graph, w);
  expect(slice.history).toEqual([{ step: 1, label: "north / finish" }]);
  expect(slice.links).toEqual([]);
});

test("graph source positions use the editor's Unicode columns and line endings", async () => {
  const { sourceLookup } =
    await import("../../../src/components/explanation/RuleGraph");
  const row = 'actions: [{description: "🎲", id: first}, {id: second}]';
  const lookup = sourceLookup("# 게임\r\n" + row + "\r\n");
  expect(lookup(["actions", 1])).toEqual({
    line: 2,
    col: [...row.slice(0, row.indexOf("{id: second}"))].length + 1,
  });
  expect(lookup(["terminal"])).toBeNull();
});

test("reports endpoint values separately when the first violation was earlier", () => {
  const e = read(defect),
    { w } = sequence();
  w.actual = 2;
  w.expected = 0;
  e.analysis.findings = [w];
  e.finding_details![0]!.violation_step = 1;
  const text = markdown(e);
  expect(text).toContain("최초 위반은 1수");
  expect(text).toContain("2수 직후");
  expect(text).not.toContain(
    "1수 직후에 north 관점에서 state.n의 기대값은 0, 관측값은 2",
  );
});

test("archived traces without a first-violation marker identify only the endpoint", () => {
  const e = read(defect);
  const html = renderToStaticMarkup(
    <AnalysisResults
      model={parse(e.input.source)}
      evidence={e}
      jump={() => {}}
      replay={async () => false}
    />,
  );
  expect(html).toContain("종점 관측");
  expect(html).not.toContain("최초 위반 관측");
});

test("renders minimal counterfactual groups separately from untested candidates", () => {
  const e = read(defect);
  const w = e.analysis.findings![0]!;
  const model = parse(e.input.source);
  const view = () =>
    renderToStaticMarkup(
      <AnalysisResults
        model={model}
        evidence={e}
        jump={() => {}}
        replay={async () => false}
      />,
    );
  expect(view()).toContain("원인 후보");
  expect(view()).not.toContain("종점 차이를 해소한 규칙");
  const other = { ...w.causes![0]!, path: ["terminal"] };
  w.counterfactual_causes = [
    [w.causes![0]!, other],
    [{ ...other, path: ["outcomes"] }],
  ];
  expect(view()).toContain("종점 차이를 해소한 규칙");
  expect(markdown(e)).toMatch(
    /묶음 1.*actions\.0\.effects\.0\.value.* \+ .*terminal/,
  );
  expect(markdown(e)).toMatch(/묶음 2.*outcomes/);
});

test("excludes a co-written field and its prior writer from a property-specific slice", () => {
  const { w, model } = sequence();
  model.state.noise = structuredClone(model.state.n!);
  for (const [i, action] of model.actions.entries()) {
    action.effects.push({ if: true, set: "noise", value: "noise + 1" });
    const f = w.trace![i]!;
    for (const row of Object.values(f.before)) row.state.noise = i;
    for (const row of Object.values(f.after)) row.state.noise = i + 1;
  }
  w.condition = condition("post_n == 0");
  const slice = traceDependencies(buildRules(model, [w.condition]), w);
  expect([...slice.rules]).toContain("finish.effects.0");
  expect([...slice.rules]).not.toContain("finish.effects.1");
  expect([...slice.rules]).not.toContain("prime.effects.1");
  expect(slice.links.map((l) => l.variable)).not.toContain("state:noise");
});

test("editor selection uses the named YAML row and Unicode code-point column", async () => {
  const { yamlSelection } = await import("../../../src/readYaml");
  const doc =
    "# intro\r\n# secondary\u0085actions: [{id: '🎲'}, {id: second}]\u2029";
  const at = doc.indexOf("{id: second}");
  const col = [...doc.slice(doc.indexOf("actions"), at)].length + 1;
  const pos = yamlSelection(doc, 3, col);
  expect(pos && doc.slice(...pos)).toBe("{id: second}]");
  expect(yamlSelection(doc, 8, 1)).toBeUndefined();
});

test("attaches recorded predicate operands to the endpoint in the visible explanation", () => {
  const { w } = sequence();
  w.condition = condition("post_n == 0");
  w.observed = { step_reason: "ALLOWED", post_n: 2 };
  const text = observation(w, {
    finding_id: "case",
    evidence_sha256: "sha",
    violation_step: 1,
  }).text;
  expect(text).toContain("종점에서 기록한 값 post_n = 2");
  expect(text).not.toContain("step_reason =");
});

test("prior counts cleared by a recorded reset are outside the endpoint count history", () => {
  const { w, model } = sequence();
  w.condition = {
    ...condition("true"),
    kind: "action_limit",
    limit: 1,
    reset_action: "prime",
  };
  w.moves = ["finish", "prime", "finish", "finish"].map((action) => ({
    actor: "north",
    action,
  }));
  w.trace = w.moves.map(() => w.trace![0]!);
  expect(
    traceDependencies(buildRules(model, [w.condition]), w).history.map(
      (h) => h.step,
    ),
  ).toEqual([2, 3]);
});
