import { test, expect } from "@playwright/test";

test("키보드와 포인터로 패널을 조정하고 집중 모드를 복원한다", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "환불 예제 열기" }).click();
  const edge = page.getByRole("separator", { name: "탐색기 너비" });
  await edge.focus();
  const width = Number(await edge.getAttribute("aria-valuenow"));
  await edge.press("ArrowRight");
  await expect(edge).toHaveAttribute("aria-valuenow", String(width + 16));
  const box = await edge.boundingBox();
  if (!box) throw Error("탐색기 경계가 보이지 않습니다.");
  await page.mouse.move(box.x + box.width / 2, box.y + 40);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 24, box.y + 40);
  await page.mouse.up();
  await expect(edge).toHaveAttribute("aria-valuenow", String(width + 40));
  await page.getByRole("button", { name: "편집기 집중 모드" }).click();
  await expect(
    page.getByRole("complementary", { name: "규칙 탐색기" }),
  ).toBeHidden();
  await page.getByRole("button", { name: "편집기 집중 모드" }).click();
  await expect(edge).toHaveAttribute("aria-valuenow", String(width + 40));
  await page.getByRole("button", { name: "분석 실행" }).click();
  await expect(page.getByRole("region", { name: "상태 검사기" })).toBeVisible();
  await page.getByRole("button", { name: "반례 재생 집중 모드" }).click();
  await expect(page.getByLabel("YAML 소스")).toBeHidden();
  await page.getByRole("button", { name: "반례 재생 집중 모드" }).click();
  await expect(page.getByLabel("YAML 소스")).toBeVisible();
});
test("좁은 화면의 탐색기와 검사기를 키보드로 열고 원래 위치로 돌아온다", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "환불 예제 열기" }).click();
  const rail = page.getByRole("navigation", { name: "작업 패널" });
  const explore = rail.getByRole("button", { name: "규칙 탐색기" }),
    panel = page.getByRole("complementary", { name: "규칙 탐색기" });
  await explore.click();
  await expect(panel).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(explore).toBeFocused();
  const inspect = rail.getByRole("button", { name: "분석 검사기" });
  await inspect.click();
  await expect(
    page.getByRole("complementary", { name: "분석 검사기" }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(inspect).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
});
