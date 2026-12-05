import { test, expect } from "@playwright/test";

test("로컬 규칙 편집기는 외부 호스트 요청 없이 원본 YAML을 연다", async ({
  page,
  request,
}) => {
  const hosts = new Set<string>();
  const errors: string[] = [];
  page.on("request", (r) => hosts.add(new URL(r.url()).hostname));
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  const icon = await page.locator('link[rel="icon"]').getAttribute("href");
  const iconResponse = await request.get(new URL(icon!, page.url()).href);
  expect(iconResponse.ok()).toBe(true);
  expect(iconResponse.headers()["content-type"]).toContain("image/svg+xml");
  await expect(page.getByRole("button", { name: "자연어 초안" })).toHaveCount(
    0,
  );
  await expect(page.getByLabel("YAML 소스")).toBeVisible();
  await page.getByText("DSL 작성 예제", { exact: true }).click();
  const example = await page.getByLabel("DSL 예제 코드").innerText();
  const checked = await request.post("/api/v1/validate", {
    data: { source: example },
  });
  expect(checked.ok()).toBe(true);
  expect((await checked.json()).ast.actions[0].id).toBe("take");
  const source = page.getByLabel("YAML 소스", { exact: true });
  const original = await source.inputValue();
  await source.focus();
  await source.evaluate((el: HTMLTextAreaElement) =>
    el.setSelectionRange(0, 0),
  );
  await source.press("Tab");
  await expect(source).toHaveValue("  " + original);
  await source.press("Shift+Tab");
  await expect(source).toHaveValue(original);
  await expect(page.locator(".syntax-layer .yaml-key").first()).toBeVisible();
  expect(await page.locator(".gutter").innerText()).toContain("1\n2\n3");
  expect([...hosts]).toEqual(["127.0.0.1"]);
  expect(errors).toEqual([]);
});
