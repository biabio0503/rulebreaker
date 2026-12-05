import { test, expect } from "@playwright/test";
import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import type { Page } from "@playwright/test";
async function capture(page: Page, name: string) {
  const out = process.env.RULEBREAK_PHASE12_SCREENS;
  if (out) {
    await mkdir(out, { recursive: true });
    await page.screenshot({
      path: resolve(out, name + "-" + page.viewportSize()?.width + ".png"),
    });
  }
}
test("시작 화면에서 서버의 예제와 프로젝트를 열고 잘못된 가져오기를 복구한다", async ({
  page,
  request,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "환불 예제 열기" }),
  ).toBeEnabled();
  await capture(page, "welcome");
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "작업 영역으로 이동" }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  const count = async () =>
    ((await (await request.get("/api/v1/projects")).json()) as unknown[])
      .length;
  const before = await count();
  await page
    .getByLabel("시작 화면 YAML 파일")
    .setInputFiles({
      name: "broken.yaml",
      mimeType: "application/yaml",
      buffer: Buffer.from("id: ["),
    });
  await expect(page.getByRole("alert")).toBeVisible();
  expect(await count()).toBe(before);
  await page.getByRole("button", { name: "환불 예제 열기" }).click();
  await expect(
    page.getByRole("navigation", { name: "편집 문서" }),
  ).toBeVisible();
  expect(page.url()).toMatch(/\/workspace$/);
  expect(await count()).toBe(before + 1);
  expect(errors).toEqual([]);
});
test("연결 실패를 표시하고 로컬 API 재시도로 복구한다", async ({ page }) => {
  await page.route("**/api/v1/projects", (r) => r.abort("failed"));
  await page.goto("/");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "환불 예제 열기" }),
  ).toBeDisabled();
  await capture(page, "api-error");
  await page.unroute("**/api/v1/projects");
  await page.getByRole("button", { name: "연결 다시 시도" }).click();
  await expect(
    page.getByRole("button", { name: "환불 예제 열기" }),
  ).toBeEnabled();
});
