import { expect, test } from "@playwright/test";
import { button, openBlank } from "./authoring-controls";

test("폼 자동 검증 응답 뒤에도 작성 중인 조건 조합을 유지한다", async ({
  page,
}) => {
  await openBlank(page, "editing", ["A", "B"]);
  await button(page, "상태·기여").click();
  await page.getByLabel("새 상태 타입").selectOption("owner");
  await page.getByLabel("상태 이름", { exact: true }).fill("owner");
  let release!: () => void;
  const editing = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/validate", async (route) => {
    if (route.request().postData()?.includes("owner")) await editing;
    await route.continue();
  });
  const validated = page.waitForResponse(
    (r) =>
      r.url().endsWith("/validate") &&
      r.ok() &&
      !!r.request().postData()?.includes("owner"),
  );
  await button(page, "상태 추가").click();
  await button(page, "행동·효과").click();
  const guard = page.getByText("실행 조건 (guard) 조합", { exact: true });
  await guard.click();
  const builder = guard.locator("..");
  await builder.getByLabel("왼쪽 변수").selectOption("owner");
  await builder.getByLabel("오른쪽 값").selectOption("B");
  release();
  await validated;
  await expect(button(page, "YAML")).toBeEnabled();
  await expect(builder.getByLabel("오른쪽 값")).toHaveValue("B");
  await builder.getByRole("button", { name: "조건 사용" }).click();
  await expect(
    page.getByLabel("실행 조건 (guard)", { exact: true }),
  ).toHaveValue('owner == "B"');
});
