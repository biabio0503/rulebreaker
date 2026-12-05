import { expect, test } from "@playwright/test";

test("가중 자원 위반을 재생하고 동일 보고서를 내보낸다", async ({ page }) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const quantity = { type: "int", scope: "shared", min: 0, max: 6, initial: 2 };
  const rules = {
    schema_version: 1,
    id: "depot",
    actors: ["p"],
    state: { a: quantity, b: quantity },
    reward: { min: 0, max: 1, initial: 0 },
    contribution: { count: { min: 0, max: 1, initial: 0 } },
    normal_actions: [],
    actions: [
      ["load", "a-2", "b+1"],
      ["return_stock", "a+2", "b-1"],
      ["collect", "a-2", "b+2"],
    ].map(([id, a, b]) => ({
      id,
      effects: [
        { set: "a", value: a },
        { set: "b", value: b },
      ],
    })),
  };
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("자원 검사");
  await button("만들기").click();
  await button("YAML").click();
  await page.getByLabel("YAML 소스").fill(JSON.stringify(rules, null, 2));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByText("자원 보존량 추론", { exact: true }).click();
  await button("자원 이동 검사").click();
  await expect(
    page.getByText("잠재 위험 · collect", { exact: true }),
  ).toBeVisible();
  await button("자원 반례 재생").click();
  await expect(page.getByText("재생 일치", { exact: true })).toBeVisible();
  for (const [label, name] of [
    ["자원 분석 JSON", "resource-analysis.json"],
    ["자원 분석 Markdown", "resource-analysis.md"],
  ] as const) {
    const download = page.waitForEvent("download");
    await button(label).click();
    expect((await download).suggestedFilename()).toBe(name);
  }
});
