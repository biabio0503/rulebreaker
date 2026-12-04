import type { RuleModel, Schemas } from "../../api/client";
import { moveText, rows, type Witness, type StepEvidence } from "./evidence";

type Path = (string | number)[];
type Node = {
  id: string;
  label: string;
  kind: string;
  path: Path;
  definition: unknown;
};
type Edge = {
  source: string;
  target: string;
  kind: "read" | "trigger" | "write";
};
export type Rules = ReturnType<typeof buildRules>;

// Inputs have passed DSL validation. Inspect declared names only; a quoted
// enum and a short-circuited operand must never be called an observed read.
function names(expr: unknown) {
  if (typeof expr !== "string") return [];
  return [
    ...expr.matchAll(/"[^"]*"|'[^']*'|([A-Za-z_][A-Za-z_0-9]*)/g),
  ].flatMap((m) => (m[1] ? [m[1]] : []));
}
type Property = Schemas["SemanticProperty"];
type Reading = { id: string; before: boolean; table: boolean };
function conditionReads(
  p: Property,
  variables: Map<string, string>,
  params: Map<string, string>,
) {
  const refs: Reading[] = [];
  const onMove = [
    "permission",
    "transition",
    "resource_growth",
    "resource_conservation",
    "action_limit",
  ].includes(p.kind);
  function read(expr: unknown, before: boolean, bindings: boolean) {
    for (const name of names(expr)) {
      let id = bindings ? params.get(name) : undefined,
        pre = before;
      if (
        !id &&
        bindings &&
        !variables.has(name) &&
        /^(pre_|post_)/.test(name)
      ) {
        pre = name.startsWith("pre_");
        id = variables.get(name.slice(pre ? 4 : 5));
      }
      id ??= variables.get(name);
      if (id) refs.push({ id, before: pre, table: false });
    }
  }
  for (const name of Object.keys(p.params ?? {})) {
    const id = params.get(name);
    if (id) refs.push({ id, before: true, table: false });
  }
  read(p.when, onMove, onMove && !!p.action);
  read(p.expect, p.kind === "permission", onMove && !!p.action);
  if (p.kind === "response") read(p.exempt_when, false, false);
  if (p.kind === "resource_growth" || p.kind === "resource_conservation") {
    read(p.balance, true, !!p.action);
    for (const name of p.fields ?? []) {
      const id = variables.get(name);
      if (id)
        refs.push(
          { id, before: true, table: true },
          { id, before: false, table: true },
        );
    }
  }
  if (p.rotation) {
    const field = variables.get(p.rotation.field);
    if (field)
      refs.push(
        { id: field, before: true, table: false },
        { id: field, before: false, table: false },
      );
  }
  return refs;
}
export function buildRules(model: RuleModel, properties: Property[] = []) {
  const nodes: Node[] = [],
    edges: Edge[] = [],
    variables = new Map<string, string>(),
    keys = new Set<string>();
  const actionParams = new Map<string, Map<string, string>>();
  function node(
    id: string,
    label: string,
    kind: string,
    path: Path,
    definition: unknown,
  ) {
    nodes.push({ id, label, kind, path, definition });
    return id;
  }
  function edge(source: string, target: string, kind: Edge["kind"]) {
    const k = JSON.stringify([source, target, kind]);
    if (!keys.has(k)) {
      keys.add(k);
      edges.push({ source, target, kind });
    }
  }
  function reads(
    target: string,
    scope: Map<string, string>,
    ...expr: unknown[]
  ) {
    for (const name of expr.flatMap(names)) {
      const id = scope.get(name);
      if (id) edge(id, target, "read");
    }
  }
  for (const [kind, defs] of [
    ["state", model.state],
    ["contribution", model.contribution],
  ] as const) {
    for (const [name, def] of Object.entries(defs))
      variables.set(
        name,
        node(kind + ":" + name, name, kind, [kind, name], def),
      );
  }
  variables.set(
    "reward",
    node("reward", "reward", "reward", ["reward"], model.reward),
  );
  if (!variables.has("active_player"))
    variables.set(
      "active_player",
      node(
        "actor:active_player",
        "active_player",
        "actor",
        ["actors"],
        model.actors,
      ),
    );
  model.actions.forEach((action, i) => {
    const path: Path = ["actions", i],
      id = node("action:" + action.id, action.id, "action", path, action),
      scope = new Map(variables);
    for (const [name, def] of Object.entries(action.params ?? {}))
      scope.set(
        name,
        node(
          "param:" + action.id + ":" + name,
          name,
          "parameter",
          [...path, "params", name],
          def,
        ),
      );
    actionParams.set(
      action.id,
      new Map([...scope].filter(([, id]) => id.startsWith("param:"))),
    );
    reads(id, scope, action.guard);
    action.effects.forEach((effect, j) => {
      const target =
        "set" in effect
          ? effect.set
          : "add_contribution" in effect
            ? effect.add_contribution
            : "reward";
      const rule = node(
        action.id + ".effects." + j,
        action.id + " · " + target,
        "rule",
        [...path, "effects", j],
        effect,
      );
      edge(id, rule, "trigger");
      reads(
        rule,
        scope,
        effect.if,
        "value" in effect ? effect.value : effect.add_reward,
      );
      const field = variables.get(target);
      if (field) {
        edge(rule, field, "write");
        if (!("set" in effect)) edge(field, rule, "read");
      }
    });
  });
  for (const [i, expr] of (model.invariants ?? []).entries())
    reads(
      node(
        "invariants." + i,
        "불변조건 " + (i + 1),
        "constraint",
        ["invariants", i],
        expr,
      ),
      variables,
      expr,
    );
  for (const [i, o] of (model.outcomes ?? []).entries())
    reads(
      node("outcomes." + i, o.id, "constraint", ["outcomes", i], o),
      variables,
      o.when,
    );
  for (const field of ["terminal", "endpoint"] as const) {
    if (model[field] !== undefined)
      reads(
        node(field, field, "constraint", [field], model[field]),
        variables,
        model[field],
      );
  }
  if (model.outcomes?.length && !variables.has("game_result")) {
    variables.set(
      "game_result",
      node("view:outcome", "승패", "constraint", ["outcomes"], model.outcomes),
    );
    model.outcomes.forEach((_, i) =>
      edge("outcomes." + i, "view:outcome", "read"),
    );
  }
  for (const [kind, list] of [
    ["obligations", model.obligations ?? []],
    ["properties", properties],
  ] as const) {
    for (const [i, p] of list.entries()) {
      const id = node(kind + "." + i, p.id, "constraint", [kind, i], p);
      for (const action of [
        p.action,
        p.reset_action,
        p.fulfill_action,
        ...(p.prerequisite_actions ?? []),
      ]) {
        if (action && actionParams.has(action))
          edge("action:" + action, id, "trigger");
      }
      for (const r of conditionReads(
        p,
        variables,
        actionParams.get(p.action ?? "") ?? new Map(),
      ))
        edge(r.id, id, "read");
    }
  }
  const byTarget = new Map<string, Edge[]>(),
    bySource = new Map<string, Edge[]>();
  for (const e of edges) {
    const ins = byTarget.get(e.target) ?? [];
    ins.push(e);
    byTarget.set(e.target, ins);
    const outs = bySource.get(e.source) ?? [];
    outs.push(e);
    bySource.set(e.source, outs);
  }
  return {
    nodes,
    edges,
    variables,
    actionParams,
    bySource,
    byTarget,
    nodeIds: new Set(nodes.map((n) => n.id)),
  };
}

export interface Dependency {
  from: number;
  to: number;
  actor: string;
  variable: string;
}
export function traceDependencies(
  graph: Rules,
  w: Witness,
  steps?: StepEvidence[],
) {
  const rules = new Set<string>(),
    links = new Map<string, Dependency>(),
    last = new Map<string, number>();
  type Input = { id: string; from?: number };
  type ExecutedRule = { id: string; field?: string; inputs: Input[] };
  const byStep = new Map<number, ExecutedRule[]>();
  const sources = new Set<string>();
  for (const loc of [...(w.causes ?? []), ...w.locations].filter(
    (l) => l.side !== "reference",
  )) {
    const matches = graph.nodes
      .filter(
        (n) =>
          (n.path[0] === "properties") === (loc.side === "intent") &&
          n.path.every((k, i) => loc.path[i] === k),
      )
      .sort((a, b) => b.path.length - a.path.length);
    if (matches[0]) sources.add(matches[0].id);
  }
  const observedFields = w.condition
    ? conditionReads(
        w.condition,
        graph.variables,
        graph.actionParams.get(w.condition.action ?? "") ?? new Map(),
      )
    : [];
  const beforeLast = new Map<string, number>();
  const moves = w.moves ?? [];
  const history: { step: number; label: string }[] = [];
  const condition = w.condition;
  moves.forEach((move, i) => {
    const action = "action:" + move.action,
      frame = w.trace?.[i],
      execution = steps?.[i]?.execution;
    if (frame?.allowed && condition && i < moves.length - 1) {
      const matching =
        move.actor === w.actor &&
        move.action === condition.action &&
        Object.entries(condition.params ?? {}).every(
          ([k, v]) => move.params?.[k] === v,
        );
      const resetting =
        move.actor === w.actor && move.action === condition.reset_action;
      if (resetting) history.length = 0;
      if (
        (condition.kind === "response" &&
          (matching ||
            (move.actor === w.actor &&
              move.action === condition.fulfill_action))) ||
        (move.actor === w.actor &&
          !!condition.prerequisite_actions?.length &&
          (resetting ||
            condition.prerequisite_actions.includes(move.action))) ||
        (condition.kind === "action_limit" && (matching || resetting))
      ) {
        history.push({
          step: i + 1,
          label: moveText(move) + (resetting ? " · 초기화 행동" : ""),
        });
      }
    }
    const changed = (frame ? rows(frame) : []).filter((r) => r.changed);
    const fieldId = (name: string) =>
      name === "outcome"
        ? "view:outcome"
        : name.replace(/^(state|contribution)\./, "$1:");
    const outputs = new Set(changed.map((r) => fieldId(r.name)));
    const inputsOf = (id: string): Input[] =>
      (graph.byTarget.get(id) ?? [])
        .filter((e) => e.kind === "read")
        .map((e) => ({
          id: e.source,
          from: last.get(JSON.stringify([move.actor, e.source])),
        }));
    const executed: ExecutedRule[] = [];
    if (graph.nodeIds.has(action))
      executed.push({
        id: action,
        inputs: execution?.guard === null ? [] : inputsOf(action),
      });
    for (const e of graph.bySource.get(action) ?? []) {
      if (e.kind !== "trigger") continue;
      const writer = (graph.bySource.get(e.target) ?? []).find(
        (x) => x.kind === "write",
      );
      if (!writer) continue;
      // Without effect events, a matching declared writer is a candidate only.
      if (
        execution
          ? execution.effects.some((x) => x.rule_id === e.target && x.fired)
          : frame?.allowed && outputs.has(writer.target)
      ) {
        executed.push({
          id: e.target,
          field: writer.target,
          inputs: inputsOf(e.target),
        });
      }
    }
    byStep.set(i + 1, executed);
    if (i === moves.length - 1)
      for (const [key, step] of last) beforeLast.set(key, step);
    for (const r of changed)
      last.set(JSON.stringify([r.actor, fieldId(r.name)]), i + 1);
  });
  const demands = new Map<number, Set<string>>();
  function requireStep(step: number, field?: string) {
    const fields = demands.get(step) ?? new Set<string>();
    if (field) fields.add(field);
    demands.set(step, fields);
  }
  function depend(from: number, to: number, actor: string, variable: string) {
    requireStep(from, variable);
    if (from < to) {
      const link = { from, to, actor, variable };
      links.set(JSON.stringify(link), link);
    }
  }
  if (moves.length) requireStep(moves.length);
  for (const prior of history) requireStep(prior.step);
  for (const id of sources) {
    rules.add(id);
    const writer = (graph.bySource.get(id) ?? []).find(
      (e) => e.kind === "write",
    );
    if (writer) {
      rules.add(writer.target);
      if (!w.condition)
        observedFields.push({ id: writer.target, before: false, table: false });
    }
  }
  if (w.kind === "reward")
    observedFields.push({ id: "reward", before: false, table: false });
  for (const { id, before, table } of observedFields) {
    rules.add(id);
    const actors = table ? Object.keys(w.initial ?? {}) : [w.actor];
    for (const actor of actors) {
      const step = (before ? beforeLast : last).get(
        JSON.stringify([actor, id]),
      );
      if (step !== undefined) depend(step, moves.length, actor, id);
    }
  }
  for (let step = moves.length; step > 0; step--) {
    const required = demands.get(step);
    if (!required && w.kind !== "closed_cycle") continue;
    const actor = moves[step - 1]!.actor;
    for (const rule of byStep.get(step) ?? []) {
      if (rule.field && !required?.has(rule.field) && w.kind !== "closed_cycle")
        continue;
      rules.add(rule.id);
      if (rule.field) rules.add(rule.field);
      for (const input of rule.inputs) {
        rules.add(input.id);
        if (input.from !== undefined) depend(input.from, step, actor, input.id);
      }
    }
  }
  // Include static inputs of sourced conditions, even for a zero-move witness.
  for (const id of sources)
    for (const e of graph.byTarget.get(id) ?? []) rules.add(e.source);
  return {
    rules,
    history,
    links: [...links.values()].sort((a, b) => a.to - b.to || a.from - b.from),
  };
}
