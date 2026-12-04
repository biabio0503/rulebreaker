import { test, expect } from "@playwright/test";

test("동아리 예제를 열고 폼과 YAML을 왕복한 뒤 유효한 revision만 저장한다", async ({
  page,
}, testInfo) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const consoleErrors: string[] = [];
  page.on("console", (msg) => {
    if (
      msg.type() === "error" &&
      !(
        msg.location().url.endsWith("/api/v1/validate") &&
        msg.text().includes("400")
      )
    )
      consoleErrors.push(msg.text());
  });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "동아리 출석 열기" }),
  ).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("dashboard.png") });
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  await page.getByRole("button", { name: "Rule Studio", exact: true }).click();
  await page.getByRole("button", { name: "폼", exact: true }).click();
  const id = page.getByLabel("규칙 ID", { exact: true });
  await expect(id).toHaveValue("club-attendance");
  await id.fill("club-attendance-studio");
  await page.getByRole("button", { name: "폼 반영", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  const editor = page.getByLabel("YAML 소스", { exact: true });
  await expect(editor).toHaveValue(/club-attendance-studio/);
  const valid = await editor.inputValue();
  await page.screenshot({ path: testInfo.outputPath("studio.png") });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await editor.fill("id: [");
  await page.getByRole("button", { name: "검증", exact: true }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "버전 저장", exact: true }),
  ).toBeDisabled();
  await page.getByRole("button", { name: /오류 위치로 이동/ }).click();
  await expect(editor).toBeFocused();
  await page.screenshot({ path: testInfo.outputPath("invalid.png") });
  await editor.fill(valid);
  await page.getByRole("button", { name: "검증", exact: true }).click();
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  await page.reload();
  await expect(page.getByLabel("YAML 소스", { exact: true })).toHaveValue(
    /club-attendance-studio/,
  );
  expect(errors).toEqual([]);
  expect(consoleErrors).toEqual([]);
});
