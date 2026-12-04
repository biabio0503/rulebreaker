import { expect, test, type Page } from "@playwright/test";
import { parse } from "yaml";
import {
  applyForm,
  button,
  condition,
  openBlank,
  save,
  setEffect,
} from "./authoring-controls";

const workshop = `schema_version: 1
id: stalls
actors: [north, south]
state:
  lock: {type: bool, initial: false}
  stock: {type: int, min: 0, max: 6, initial: 6, scope: shared}
  seat: {type: enum, values: [north, south], initial: south, scope: shared}
reward: {min: 0, max: 20, initial: 0}
contribution: {visits: {min: 0, max: 20, initial: 0}}
actions:
- id: buy
  params: {units: {type: int, min: 1, max: 2, initial: 1}}
  guard: (stock >= 2) and (not lock)
  effects:
  - {if: units == 2, add_reward: 3}
  - {set: stock, value: stock - units}
normal_actions: [buy]
`;

async function importForm(page: Page, source = workshop) {
  await openBlank(page, "stalls", ["north", "south"]);
  await button(page, "YAML").click();
  await page.getByLabel("YAML 소스").fill(source);
  await expect(button(page, "버전 저장")).toBeEnabled();
  await button(page, "폼").click();
  await button(page, "행동·효과").click();
}

test("효과 종류를 바꿀 때 적용 조건과 호환되는 수량을 그대로 옮긴다", async ({
  page,
}) => {
  await importForm(page);
  const effect = page.getByRole("group", { name: "효과 1", exact: true });
  await effect.getByLabel("효과 종류").selectOption("add_contribution");
  await expect(
    effect.getByLabel("적용 조건 (if)", { exact: true }),
  ).toHaveValue("units == 2");
  await expect(effect.getByLabel("효과 1 값", { exact: true })).toHaveValue(
    "3",
  );
  const model = parse(await applyForm(page));
  expect(model.actions[0].effects[0]).toMatchObject({
    if: "units == 2",
    add_contribution: "visits",
    value: 3,
  });
  const revision = await save(page);
  const response = await page.request.post("/api/v1/simulate", {
    data: {
      revision_id: revision.id,
      moves: [1, 2].map((units) => ({
        actor: "north",
        action: "buy",
        params: { units },
      })),
    },
  });
  expect(response.ok()).toBe(true);
  const trace = await response.json();
  expect(trace.final.north.contribution.visits).toBe(3);
  expect(trace.final.north.reward).toBe(0);
});

test("규칙서에서 가져온 조건과 산술 효과를 조합기로 다시 연다", async ({
  page,
}) => {
  await importForm(
    page,
    workshop.replace(
      "(not lock)",
      "(not lock) and ((reward > 1) == (stock > 0))",
    ),
  );
  const guard = page.getByText("실행 조건 (guard) 조합", { exact: true });
  await guard.click();
  const node = guard.locator("..");
  await expect(
    node.getByRole("combobox", { name: "조건 구조", exact: true }).first(),
  ).toHaveValue("and");
  await expect(
    node.getByText("이 하위식은 원문 입력란이나 YAML에서 편집할 수 있습니다."),
  ).toBeVisible();
  await node.getByLabel("오른쪽 값", { exact: true }).first().fill("1");
  await node.getByRole("button", { name: "조건 사용", exact: true }).click();
  const effect = page.getByRole("group", { name: "효과 2", exact: true });
  await effect.getByText("효과 2 값 조합", { exact: true }).click();
  await effect.getByText("복합 산술식", { exact: true }).click();
  const formula = effect.getByRole("group", { name: "결과 수식", exact: true });
  await expect(
    formula.getByRole("combobox", { name: "항 종류", exact: true }).first(),
  ).toHaveValue("subtract");
  await expect(
    formula.getByRole("combobox", { name: "참조 변수", exact: true }),
  ).toHaveCount(2);
  await expect(
    formula.getByRole("combobox", { name: "참조 변수", exact: true }).last(),
  ).toHaveValue("units");
  const model = parse(await applyForm(page));
  expect(model.actions[0].guard).toContain("stock >= 1");
  expect(model.actions[0].guard).toContain("lock");
  expect(model.actions[0].guard).toContain("((reward > 1) == (stock > 0))");
  expect(model.actions[0].effects[1].value).toBe("stock - units");
});

test("소유자와 플레이어 대상을 고르고 플레이어별 횟수·예외·초기화를 실제 행동에 적용한다", async ({
  page,
}) => {
  await openBlank(page, "transfer", ["north", "south"]);
  await button(page, "상태·기여").click();
  await page.getByLabel("새 상태 타입").selectOption("owner");
  await page.getByLabel("초기 소유자").selectOption("north");
  await page.getByLabel("상태 이름", { exact: true }).fill("banner");
  await button(page, "상태 추가").click();
  await button(page, "행동·효과").click();
  await page.getByLabel("행동 이름", { exact: true }).fill("refresh");
  await button(page, "행동 추가").click();
  await page.getByLabel("행동 선택").selectOption({ label: "participate" });
  await page.getByLabel("다른 플레이어만 대상으로 허용").check();
  await button(page, "플레이어 대상 추가").click();
  await page.getByLabel("매개변수 이름", { exact: true }).fill("bonus");
  await button(page, "매개변수 추가").click();
  await setEffect(page, 1, "banner", { variable: "target" });
  await page.getByText("행동 횟수 제한", { exact: true }).click();
  await page.getByLabel("횟수 기준").selectOption("actor");
  await page.getByLabel("허용 횟수", { exact: true }).fill("1");
  await page
    .getByLabel("다시 사용할 수 있게 하는 행동")
    .selectOption("refresh");
  await condition(page, "횟수 제한을 면제할 때", [
    { left: "bonus", op: "==", value: "true" },
  ]);
  await button(page, "실행 규칙에 횟수 제한 추가").click();
  const model = parse(await applyForm(page));
  expect(model.state.banner).toMatchObject({
    scope: "shared",
    values: ["north", "south"],
    initial: "north",
  });
  const revision = await save(page);
  const claim = (actor: string, target: string, bonus = false) => ({
    actor,
    action: "participate",
    params: { target, bonus },
  });
  const moves = [
    claim("north", "north"),
    claim("north", "south"),
    claim("north", "south"),
    claim("north", "south", true),
    claim("south", "north"),
    { actor: "north", action: "refresh" },
    claim("north", "south"),
  ];
  const response = await page.request.post("/api/v1/simulate", {
    data: { revision_id: revision.id, moves },
  });
  expect(response.ok()).toBe(true);
  const trace = await response.json();
  expect(trace.steps.map((s: { allowed: boolean }) => s.allowed)).toEqual([
    false,
    true,
    false,
    true,
    true,
    true,
    true,
  ]);
  for (const seat of ["north", "south"])
    expect(trace.final[seat].state.banner).toBe("south");
});

test("차례를 건너뛴 뒤 다음 참가자의 행동과 라운드 종료를 재생한다", async ({
  page,
}) => {
  await openBlank(page, "passing", ["north", "south"]);
  await button(page, "턴·라운드").click();
  await page.getByLabel("마지막 라운드").fill("1");
  await page
    .getByRole("checkbox", { name: "participate", exact: true })
    .check();
  await page
    .getByRole("checkbox", { name: "행동을 남겨도 차례 넘기기 허용" })
    .check();
  await button(page, "차례·라운드 규칙 생성").click();
  const revision = await save(page);
  const moves = [
    { actor: "north", action: "pass_1" },
    { actor: "north", action: "participate" },
    { actor: "south", action: "participate" },
    { actor: "south", action: "pass_2" },
    { actor: "north", action: "participate" },
  ];
  const response = await page.request.post("/api/v1/simulate", {
    data: { revision_id: revision.id, moves },
  });
  expect(response.ok()).toBe(true);
  expect(
    (await response.json()).steps.map((s: { allowed: boolean }) => s.allowed),
  ).toEqual([true, false, true, true, false]);
});

test("상태 효과의 대상을 바꾸면 기존 조건과 도메인에 맞는 값으로 저장한다", async ({
  page,
}) => {
  await importForm(page);
  const first = page.getByRole("group", { name: "효과 1", exact: true });
  await first
    .getByRole("combobox", { name: "효과 종류", exact: true })
    .selectOption("set");
  await first
    .getByRole("combobox", { name: "설정할 상태", exact: true })
    .selectOption("seat");
  await expect(first.getByLabel("효과 1 값", { exact: true })).toHaveValue(
    '"south"',
  );
  await expect(first.getByLabel("적용 조건 (if)", { exact: true })).toHaveValue(
    "units == 2",
  );
  const model = parse(await applyForm(page));
  expect(model.actions[0].effects[0]).toMatchObject({
    set: "seat",
    value: '"south"',
    if: "units == 2",
  });
});

test("조건 조합은 빈 정수와 범위를 벗어난 정수를 원래 규칙에 반영하지 않는다", async ({
  page,
}) => {
  await importForm(page);
  const summary = page.getByText("실행 조건 (guard) 조합", { exact: true });
  await summary.click();
  const detail = summary.locator("..");
  const right = detail
    .getByRole("spinbutton", { name: "오른쪽 값", exact: true })
    .first();
  const apply = detail.getByRole("button", { name: "조건 사용", exact: true });
  await right.fill("");
  await expect(apply).toBeDisabled();
  await right.fill("2147483648");
  await expect(apply).toBeDisabled();
  await right.fill("4");
  await expect(apply).toBeEnabled();
  await expect(
    page.getByLabel("실행 조건 (guard)", { exact: true }),
  ).toHaveValue("(stock >= 2) and (not lock)");
});
