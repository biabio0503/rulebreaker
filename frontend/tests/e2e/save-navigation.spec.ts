import { test, expect } from "@playwright/test";

test("저장 응답으로 받은 버전은 다시 불러오지 않고 시뮬레이터에서 연다", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("저장 직후 이동");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "폼 반영", exact: true }).click();
  const revisions: string[] = [];
  page.on("request", (req) => {
    if (req.method() === "GET" && req.url().includes("/api/v1/revisions/"))
      revisions.push(req.url());
  });
  const created = page.waitForResponse(
    (r) => r.request().method() === "POST" && /\/revisions$/.test(r.url()),
  );
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  const response = await created;
  expect(response.ok()).toBe(true);
  const { id } = await response.json();
  await page.getByRole("button", { name: "Simulator", exact: true }).click();
  await expect(page.getByLabel("실행할 행동")).toBeVisible();
  expect(revisions.some((url) => url.endsWith("/" + id))).toBe(false);
});
