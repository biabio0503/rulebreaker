import { expect, type Locator, type Page } from "@playwright/test";

export const button = (page: Page, name: string) =>
  page.getByRole("button", { name, exact: true });
export async function openBlank(page: Page, id: string, actors: string[]) {
  await page.goto("/#//dashboard");
  await button(page, "새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill(id);
  await button(page, "만들기").click();
  await page.getByLabel("규칙 ID", { exact: true }).fill(id);
  await page
    .getByLabel("참여자 ID (쉼표 구분)", { exact: true })
    .fill(actors.join(", "));
}

export async function field(
  page: Page,
  name: string,
  type: "bool" | "int" | "enum",
  scope: "actor" | "shared",
  options: { initial?: string; max?: string; values?: string[] } = {},
) {
  await button(page, "상태·기여").click();
  await page.getByLabel("상태 이름", { exact: true }).fill(name);
  await button(page, "상태 추가").click();
  const group = page.getByRole("group", { name, exact: true });
  await group
    .getByRole("combobox", { name: "타입", exact: true })
    .selectOption(type);
  await group
    .getByRole("combobox", { name: "적용 범위", exact: true })
    .selectOption(scope);
  if (options.values)
    await group.getByLabel(name + " 가능한 값").fill(options.values.join(", "));
  if (options.max) await group.getByLabel(name + " 최대").fill(options.max);
  if (options.initial)
    await group.getByLabel(name + " 초기값").fill(options.initial);
}

type Compare = { left: string; op: string; value: string; variable?: boolean };
export async function leaf(root: Locator, part: Compare, index: number) {
  await root
    .getByRole("combobox", { name: "왼쪽 변수", exact: true })
    .nth(index)
    .selectOption(part.left);
  await root
    .getByRole("combobox", { name: "비교", exact: true })
    .nth(index)
    .selectOption(part.op);
  if (part.variable)
    await root
      .getByRole("combobox", { name: "비교 대상", exact: true })
      .nth(index)
      .selectOption("variable");
  const operand = root
    .getByRole("combobox", { name: "오른쪽 값", exact: true })
    .or(root.getByRole("spinbutton", { name: "오른쪽 값", exact: true }))
    .nth(index);
  if (await operand.evaluate((el) => el.tagName === "SELECT"))
    await operand.selectOption(part.value);
  else await operand.fill(part.value);
}
export async function condition(
  page: Page | Locator,
  label: string,
  parts: Compare[],
) {
  const summary = page.getByText(label + " 조합", { exact: true });
  const detail = summary.locator("..");
  await summary.click();
  if (parts.length > 1) {
    await detail
      .getByRole("combobox", { name: "조건 구조", exact: true })
      .selectOption("and");
    for (let i = 2; i < parts.length; i++)
      await detail.getByRole("button", { name: "하위 조건 추가" }).click();
  }
  for (const [i, part] of parts.entries()) await leaf(detail, part, i);
  await detail.getByRole("button", { name: "조건 사용", exact: true }).click();
  await summary.click();
}

export async function action(
  page: Page,
  id: string,
  actor: string | null,
  first = false,
) {
  await button(page, "행동·효과").click();
  if (first) await page.getByLabel("행동 ID", { exact: true }).fill(id);
  else {
    await page.getByLabel("행동 이름", { exact: true }).fill(id);
    await button(page, "행동 추가").click();
  }
  if (actor) await page.getByLabel("허용 참여자 (비우면 전체)").fill(actor);
}

type EffectValue = {
  variable?: string;
  op?: "+" | "-";
  integer?: number;
  scalar?: string;
};
export async function setEffect(
  page: Page,
  n: number,
  target: string,
  value: EffectValue,
) {
  await button(page, "효과 추가").click();
  const group = page.getByRole("group", { name: "효과 " + n, exact: true });
  await group
    .getByRole("combobox", { name: "효과 종류", exact: true })
    .selectOption("set");
  await group
    .getByRole("combobox", { name: "설정할 상태", exact: true })
    .selectOption(target);
  const summary = group.getByText("효과 " + n + " 값 조합", { exact: true });
  await summary.click();
  const detail = summary.locator("..");
  if (value.variable)
    await detail
      .getByRole("combobox", { name: "기준 변수", exact: true })
      .selectOption(value.variable);
  if (value.op)
    await detail
      .getByRole("combobox", { name: "계산", exact: true })
      .selectOption(value.op);
  if (value.integer !== undefined)
    await detail
      .getByLabel("정수", { exact: true })
      .fill(String(value.integer));
  if (value.scalar !== undefined)
    await detail
      .getByRole("combobox", { name: "설정할 값", exact: true })
      .selectOption(value.scalar);
  await detail.getByRole("button", { name: "값 사용", exact: true }).click();
  await summary.click();
}
export async function applyForm(page: Page) {
  await button(page, "폼 반영").click();
  await expect(button(page, "YAML")).toBeEnabled();
  await button(page, "YAML").click();
  await expect(page.getByLabel("YAML 소스")).toHaveValue(/schema_version/);
  return page.getByLabel("YAML 소스").inputValue();
}
export async function save(page: Page) {
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.request().method() === "POST" &&
      r.ok(),
  );
  await button(page, "버전 저장").click();
  return (await saved).json();
}
