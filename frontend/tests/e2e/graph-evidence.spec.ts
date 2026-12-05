import { expect, test } from "@playwright/test";

test("그래프에서 미관측과 완전 탐색의 부재 증명을 구분하고 내보낸다", async ({
  page,
}) => {
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/#//dashboard");
  await click("새 프로젝트");
  await page.getByLabel("프로젝트 이름").fill("그래프 증거");
  await click("만들기");
  await click("YAML");
  const state = { type: "int", min: 0, max: 1, initial: 0 };
  const rules = {
    schema_version: 1,
    id: "finite",
    actors: ["a"],
    state: { count: state },
    reward: { min: 0, max: 3, initial: 0 },
    contribution: { unit: { min: 0, max: 2, initial: 0 } },
    actions: [
      { id: "wait", effects: [] },
      { id: "closed", guard: "count == 1", effects: [] },
    ],
    normal_actions: [],
  };
  await page.getByLabel("YAML 소스").fill(JSON.stringify(rules));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("최대 행동 수").fill("0");
  await page.getByText("도달 가능성과 종료 경로", { exact: true }).click();
  await click("상태 그래프 검사");
  const box = page.getByRole("region", { name: "상태 그래프 결과" });
  await expect(box).toContainText("불완전 탐색");
  await expect(box).toContainText("탐색 범위에서 미관측");
  await page.getByLabel("최대 행동 수").fill("3");
  await page.getByText("도달 가능성과 종료 경로", { exact: true }).click();
  await click("상태 그래프 검사");
  await expect(box).toContainText("완전 탐색에서 도달 불가");
  await expect(box).toContainText("actions.1.guard");
  const download = page.waitForEvent("download");
  await click("그래프 증거 내보내기");
  expect((await download).suggestedFilename()).toBe("liveness.json");
});
