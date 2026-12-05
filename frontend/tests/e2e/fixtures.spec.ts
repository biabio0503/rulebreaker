import { expect, test } from "@playwright/test";
import { captureEvidence } from "./evidence";

test("퀘스트는 재발행 격차 90점을 재현하고 봉사 사례는 비교 가능한 동일 기여에서 차이가 없다", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "퀘스트 보상 열기" }).click();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("cell", { name: "+90", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "1번 경로 재현" }).click();
  await expect(page.getByRole("heading", { name: "Rule Blame" })).toBeVisible();
  await expect(
    page.getByRole("cell", { name: "reissue_receipt.effects.0", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Dashboard", exact: true }).click();
  await page.getByRole("button", { name: "봉사 포인트 열기" }).click();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByText("이 범위에서 양의 보상 격차가 발견되지 않았습니다"),
  ).toBeVisible();
  await expect(
    page.getByRole("main").getByText("COMPLETE", { exact: true }),
  ).toBeVisible();
  const comparable = page
    .locator(".kv")
    .filter({ has: page.getByText("비교 가능", { exact: true }) })
    .locator("strong");
  expect(Number(await comparable.textContent())).toBeGreaterThan(0);
  await captureEvidence(page, info, 14, "volunteer");
  expect(errors).toEqual([]);
});
