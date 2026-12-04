import { expect, test, type Locator, type Page } from "@playwright/test";
import { parse, stringify } from "yaml";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import {
  action,
  applyForm,
  button,
  condition,
  field,
  leaf,
  openBlank,
  save,
  setEffect,
} from "./authoring-controls";

async function guardedWord(page: Page) {
  const toggle = page.getByText("실행 조건 (guard) 조합", { exact: true });
  await toggle.click();
  const group = toggle.locator("..");
  const structure = group.getByRole("combobox", {
    name: "조건 구조",
    exact: true,
  });
  await structure.first().selectOption("and");
  await structure.nth(2).selectOption("or");
  await structure.nth(4).selectOption("not");
  await leaf(group, { left: "counter", op: "<", value: "2" }, 0);
  await leaf(group, { left: "enabled", op: "==", value: "true" }, 1);
  await leaf(group, { left: "lane", op: "==", value: "idle" }, 2);
  await group.getByRole("button", { name: "조건 사용", exact: true }).click();
  await toggle.click();
}
async function numericEffect(
  page: Page,
  n: number,
  kind: string,
  name: string,
  conditional: boolean,
) {
  await button(page, "효과 추가").click();
  const group = page.getByRole("group", { name: "효과 " + n, exact: true });
  await group
    .getByRole("combobox", { name: "효과 종류", exact: true })
    .selectOption(kind);
  const toggle = group.getByText("효과 " + n + " 값 조합", { exact: true });
  await toggle.click();
  await group
    .getByRole("combobox", { name: "기준 변수", exact: true })
    .selectOption(name);
  await group.getByRole("button", { name: "값 사용", exact: true }).click();
  await toggle.click();
  if (conditional)
    await condition(group, "적용 조건 (if)", [
      { left: "enabled", op: "==", value: "true" },
    ]);
}
async function parameter(page: Page, name: string, type: string) {
  await page.getByLabel("매개변수 이름", { exact: true }).fill(name);
  await button(page, "매개변수 추가").click();
  await page
    .getByRole("combobox", { name: name + " 타입", exact: true })
    .selectOption(type);
}
async function saveRoundtrip(page: Page, id: string) {
  await applyForm(page);
  const first = await save(page);
  await button(page, "폼").click();
  await button(page, "기본").click();
  await page.getByLabel("규칙 ID", { exact: true }).fill(id + "-copy");
  await applyForm(page);
  const second = await save(page);
  expect({ ...second.ast, id: first.ast.id }).toEqual(first.ast);
  return [first, second];
}

test("매개변수·중첩 조건·원장·수정 허용 목록을 폼으로 작성하고 초기값과 경계 동작을 검증한다", async ({
  page,
}, info) => {
  test.setTimeout(100000);
  await openBlank(page, "accounting", ["A", "B"]);
  for (const [label, v] of [
    ["보상 초기값", "1"],
    ["보상 최소", "-2"],
    ["보상 최대", "9"],
  ] as const)
    await page.getByLabel(label, { exact: true }).fill(v);
  await field(page, "counter", "int", "shared", { max: "2", initial: "0" });
  await field(page, "phase", "enum", "shared", {
    values: ["idle", "done"],
    initial: "idle",
  });
  await page.getByText("phase 표시 이름", { exact: true }).click();
  await page.getByLabel("phase · idle 표시 이름").fill("시작");
  await page.getByLabel("기여 이름", { exact: true }).fill("units");
  await button(page, "기여 추가").click();
  await page.getByLabel("units 최대", { exact: true }).fill("8");
  await page.getByLabel("units 초기값", { exact: true }).fill("1");
  await action(page, "score", "A", true);
  await parameter(page, "n", "int");
  await page.getByLabel("n 최대", { exact: true }).fill("2");
  await page.getByLabel("n 초기값", { exact: true }).fill("1");
  await parameter(page, "enabled", "bool");
  await page.getByLabel("enabled 초기값 true", { exact: true }).check();
  await parameter(page, "lane", "enum");
  await page.getByLabel("lane 가능한 값", { exact: true }).fill("idle, paid");
  await page.getByText("lane 표시 이름", { exact: true }).click();
  await page.getByLabel("lane · paid 표시 이름").fill("정산");
  await guardedWord(page);
  await setEffect(page, 1, "counter", {
    variable: "counter",
    op: "+",
    integer: 1,
  });
  await numericEffect(page, 2, "add_reward", "n", true);
  await numericEffect(page, 3, "add_contribution", "counter", false);
  await page
    .getByRole("group", { name: "효과 3", exact: true })
    .getByRole("combobox", { name: "기여 항목", exact: true })
    .selectOption("units");
  await action(page, "temporary", null);
  await button(page, "행동 제거").click();
  await button(page, "제약").click();
  await page.getByLabel("정상 행동 ID", { exact: true }).fill("score");
  await page
    .getByLabel("비교할 최종 상태 필드", { exact: true })
    .fill("counter, phase");
  await condition(page, "비교 종점", [
    { left: "counter", op: ">", value: "0" },
  ]);
  await condition(page, "행동 종료 조건", [
    { left: "counter", op: ">=", value: "2" },
    { left: "phase", op: "!=", value: "done" },
  ]);
  await button(page, "불변식 추가").click();
  await condition(page, "항상 성립할 식 1", [
    { left: "counter", op: "<=", value: "1" },
  ]);
  await button(page, "고급").click();
  await button(page, "정상 행동 경로 추가").click();
  await button(page, "경로에 행동 추가").click();
  const revisions = await saveRoundtrip(page, "accounting");
  const repo = resolve(info.config.rootDir, "../../..");
  for (const r of revisions) {
    execFileSync(
      resolve(repo, ".venv/bin/python"),
      [
        "-c",
        `from sys import stdin
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.search.hunt import signature
engine = Engine(compile_model(stdin.read()))
move = Move("A", "score", (("enabled", True), ("lane", "paid"), ("n", 1)))
path = (move, move)
assert signature(engine, engine.initial, (), "A") is None
sig = signature(engine, engine.replay(path).final, path, "A")
assert sig is not None and sig.context == ((2, "idle"), (2, "idle"))`,
      ],
      { input: r.source },
    );
    expect(r.ast.actions.map((a: { id: string }) => a.id)).toEqual(["score"]);
    expect(r.ast.actions[0].params).toMatchObject({
      n: { min: 0, max: 2, initial: 1 },
      enabled: { initial: true },
      lane: {
        values: ["idle", "paid"],
        initial: "idle",
        labels: { paid: "정산" },
      },
    });
    expect(r.ast.state.phase.labels).toEqual({ idle: "시작" });
    expect(r.ast.normal_actions).toEqual(["score"]);
    expect(r.ast.normal_paths).toEqual([["score", "score"]]);
    expect(r.ast.context).toEqual(["counter", "phase"]);
    expect(r.ast.endpoint).toBe("counter > 0");
    for (const actor of ["A", "B"])
      for (const n of [0, 1, 2])
        for (const enabled of [false, true])
          for (const lane of ["idle", "paid"]) {
            const attempt = {
              actor,
              action: "score",
              params: { n, enabled, lane },
            };
            const result = await page.request.post("/api/v1/simulate", {
              data: { revision_id: r.id, moves: [attempt, attempt, attempt] },
            });
            expect(result.ok()).toBeTruthy();
            const v = await result.json();
            const legal = actor === "A" && (enabled || lane !== "idle");
            expect(v.steps.map((s: { allowed: boolean }) => s.allowed)).toEqual(
              [legal, legal, false],
            );
            expect(v.final.A.state.counter).toBe(legal ? 2 : 0);
            expect(v.final.B.state.counter).toBe(legal ? 2 : 0);
            expect(v.final.A.reward).toBe(1 + (legal && enabled ? 2 * n : 0));
            expect(v.final.B.reward).toBe(1);
            expect(v.final.A.contribution.units).toBe(legal ? 2 : 1);
            expect(v.final.B.contribution.units).toBe(1);
          }
    const analysis = await page.request.post("/api/v1/semantic/analyze", {
      data: { source: r.source, contract: { mode: "rules" } },
    });
    expect(analysis.ok()).toBeTruthy();
    const body = await analysis.json();
    expect(body.status).toBe("CONFIRMED");
    expect(
      body.findings.some(
        (x: { kind: string; moves: unknown[] }) =>
          x.kind === "invariant" && x.moves.length === 2,
      ),
    ).toBeTruthy();
  }
});

async function duty(page: Page, kind: string, id: string) {
  await button(page, "검증 조건 추가").click();
  const group = page
    .locator(".rule-form fieldset")
    .filter({ has: page.getByLabel("검증 조건 ID", { exact: true }) })
    .last();
  await group.getByLabel("검증 조건 ID", { exact: true }).fill(id);
  await group
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption(kind);
  await group
    .getByLabel("근거 문장", { exact: true })
    .fill("스키마 시험 " + id);
  return group;
}
async function isStep(group: Locator) {
  await group
    .getByRole("combobox", { name: "검사할 행동", exact: true })
    .selectOption("step");
}

test("열한 검증 조건의 범위·예외·이력·출처를 폼에서 구성해 독립적으로 예측한 판정을 얻는다", async ({
  page,
}) => {
  test.setTimeout(100000);
  await openBlank(page, "duties", ["A"]);
  await field(page, "tokens", "int", "shared", { initial: "0", max: "2" });
  await action(page, "step", "A", true);
  await parameter(page, "flag", "bool");
  await setEffect(page, 1, "tokens", {
    variable: "tokens",
    op: "+",
    integer: 1,
  });
  await action(page, "hold", null);
  await button(page, "제약").click();
  await page.getByLabel("정상 행동 ID", { exact: true }).fill("step,hold");
  await condition(page, "행동 종료 조건", [
    { left: "tokens", op: "==", value: "2" },
  ]);
  await button(page, "검증 조건").click();
  const invariant = await duty(page, "invariant", "soft");
  await invariant.getByLabel("근거 유형").selectOption("inferred");
  await condition(invariant, "적용할 때", [
    { left: "tokens", op: ">", value: "0" },
  ]);
  await condition(invariant, "성립해야 할 식", [
    { left: "tokens", op: "<", value: "1" },
  ]);
  const perm = await duty(page, "permission", "permission");
  await isStep(perm);
  await perm.getByLabel("검사할 참여자").selectOption("A");
  await perm.getByLabel("flag 값으로 검사 범위 제한").check();
  await perm.getByLabel("flag 검사 값").selectOption("true");
  await condition(perm, "적용할 때", [{ left: "tokens", op: "<", value: "2" }]);
  await condition(perm, "성립해야 할 식", [
    { left: "tokens", op: ">", value: "0" },
  ]);
  const transition = await duty(page, "transition", "increment");
  await isStep(transition);
  await condition(transition, "성립해야 할 식", [
    { left: "post_tokens", op: ">", value: "pre_tokens", variable: true },
  ]);
  const terminal = await duty(page, "terminal", "stops_at_two");
  await condition(terminal, "성립해야 할 식", [
    { left: "tokens", op: "==", value: "2" },
  ]);
  const response = await duty(page, "response", "deadline");
  await isStep(response);
  await response.getByLabel("기한 (수)").fill("1");
  await condition(response, "성립해야 할 식", [
    { left: "tokens", op: "==", value: "2" },
  ]);
  await condition(response, "기한을 면제할 때", [
    { left: "tokens", op: "==", value: "0" },
  ]);
  for (const [kind, id] of [
    ["resource_conservation", "supply"],
    ["resource_growth", "growth"],
  ] as const) {
    const resource = await duty(page, kind, id);
    await isStep(resource);
    await resource
      .getByRole("listbox", { name: "합산할 자원" })
      .selectOption("tokens");
    await resource.getByLabel("tokens 가중치").fill("2");
    const summary = resource.getByText("허용된 순변화량 조합", { exact: true });
    await summary.click();
    await summary
      .locator("..")
      .getByLabel("정수", { exact: true })
      .fill(kind === "resource_growth" ? "1" : "2");
    await resource
      .getByRole("button", { name: "값 사용", exact: true })
      .click();
    await summary.click();
  }
  const limit = await duty(page, "action_limit", "once");
  await isStep(limit);
  await limit.getByLabel("검사할 참여자").selectOption("A");
  await limit.getByLabel("최대 허용 횟수").fill("1");
  await limit.getByLabel("횟수를 초기화할 행동").selectOption("hold");
  await duty(page, "deadlock", "deadlock");
  await duty(page, "closed_cycle", "cycle");
  const reach = await duty(page, "reachability", "goal");
  await condition(reach, "성립해야 할 식", [
    { left: "tokens", op: "==", value: "2" },
  ]);
  const revisions = await saveRoundtrip(page, "duties");
  const expected: Record<string, string> = {
    soft: "POTENTIAL_RISK",
    permission: "CONFIRMED",
    increment: "PROVEN",
    stops_at_two: "PROVEN",
    deadline: "CONFIRMED",
    supply: "PROVEN",
    growth: "CONFIRMED",
    once: "CONFIRMED",
    deadlock: "PROVEN",
    cycle: "PROVEN",
    goal: "PROVEN",
  };
  for (const r of revisions) {
    expect(r.ast.obligations.map((o: { id: string }) => o.id).sort()).toEqual(
      Object.keys(expected).sort(),
    );
    // Submit the exact form-authored duties individually as independent intent.
    // Keep the executable rules identical and prevent re-declaring the same ID.
    const executable = parse(r.source);
    delete executable.obligations;
    const source = stringify(executable);
    for (const property of r.ast.obligations) {
      const answer = await page.request.post("/api/v1/semantic/analyze", {
        data: {
          source,
          contract: { mode: "intent", properties: [property] },
        },
      });
      expect(answer.ok()).toBeTruthy();
      const body = await answer.json();
      expect(body.status, property.id).toBe(expected[property.id]);
      if (property.id === "permission")
        expect(body.witness.moves[0]).toMatchObject({
          actor: "A",
          action: "step",
          params: { flag: true },
        });
      if (property.id === "deadline" || property.id === "once")
        expect(body.witness.moves.length).toBe(2);
      if (property.id === "growth")
        expect([body.witness.expected, body.witness.actual]).toEqual([1, 2]);
    }
  }
});

test("수식 입력 없이 부호·변수 간 산술과 상수로 시작하는 연쇄 비교를 구성한다", async ({
  page,
}) => {
  await openBlank(page, "signed", ["A"]);
  await field(page, "credit", "int", "actor", { max: "10", initial: "1" });
  await action(page, "adjust", "A", true);
  await parameter(page, "n", "int");
  await page.getByLabel("n 최소", { exact: true }).fill("-2");
  await page.getByLabel("n 최대", { exact: true }).fill("2");
  const guard = page.getByText("실행 조건 (guard) 조합", { exact: true });
  await guard.click();
  const formula = guard.locator("..");
  await formula
    .getByRole("combobox", { name: "조건 구조", exact: true })
    .selectOption("chain");
  await formula
    .getByRole("combobox", { name: "비교할 자료형", exact: true })
    .selectOption("@int");
  await formula
    .getByRole("button", { name: "비교 항 추가", exact: true })
    .click();
  await formula
    .getByRole("group", { name: "비교 항 1", exact: true })
    .getByLabel("고정 정수", { exact: true })
    .fill("-1");
  const two = formula.getByRole("group", { name: "비교 항 2", exact: true });
  await two
    .getByRole("combobox", { name: "항 종류", exact: true })
    .selectOption("positive");
  const plus = two.getByRole("group", {
    name: "부호를 적용할 항",
    exact: true,
  });
  await plus
    .getByRole("combobox", { name: "항 종류", exact: true })
    .selectOption("field");
  await plus
    .getByRole("combobox", { name: "참조 변수", exact: true })
    .selectOption("n");
  await formula
    .getByRole("group", { name: "비교 항 3", exact: true })
    .getByLabel("고정 정수", { exact: true })
    .fill("2");
  await formula
    .getByRole("combobox", { name: "비교 연산자 1", exact: true })
    .selectOption("<=");
  await formula
    .getByRole("combobox", { name: "비교 연산자 2", exact: true })
    .selectOption("<");
  await formula.getByRole("button", { name: "조건 사용", exact: true }).click();
  await guard.click();
  await setEffect(page, 1, "credit", { integer: 1 });
  const effect = page.getByRole("group", { name: "효과 1", exact: true });
  await effect.getByText("효과 1 값 조합", { exact: true }).click();
  await effect.getByText("복합 산술식", { exact: true }).click();
  const result = effect.getByRole("group", { name: "결과 수식", exact: true });
  await result
    .getByRole("combobox", { name: "항 종류", exact: true })
    .selectOption("subtract");
  const left = result.getByRole("group", { name: "왼쪽 항", exact: true });
  await left
    .getByRole("combobox", { name: "항 종류", exact: true })
    .selectOption("field");
  await left
    .getByRole("combobox", { name: "참조 변수", exact: true })
    .selectOption("credit");
  const right = result.getByRole("group", { name: "오른쪽 항", exact: true });
  await right
    .getByRole("combobox", { name: "항 종류", exact: true })
    .selectOption("negative");
  const minus = right.getByRole("group", {
    name: "부호를 적용할 항",
    exact: true,
  });
  await minus
    .getByRole("combobox", { name: "항 종류", exact: true })
    .selectOption("field");
  await minus
    .getByRole("combobox", { name: "참조 변수", exact: true })
    .selectOption("n");
  await effect
    .getByRole("button", { name: "수식 값 사용", exact: true })
    .click();
  await button(page, "제약").click();
  await page.getByLabel("정상 행동 ID", { exact: true }).fill("adjust");
  for (const r of await saveRoundtrip(page, "signed"))
    for (const n of [-2, -1, 0, 1, 2]) {
      const answer = await page.request.post("/api/v1/simulate", {
        data: {
          revision_id: r.id,
          moves: [{ actor: "A", action: "adjust", params: { n } }],
        },
      });
      expect(answer.ok()).toBeTruthy();
      const body = await answer.json();
      expect(body.steps[0].allowed).toBe(n >= -1 && n < 2);
      expect(body.final.A.state.credit).toBe(n >= -1 && n < 2 ? 1 + n : 1);
    }
});
