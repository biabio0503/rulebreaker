import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("키보드로 최근 분석의 이전 버전 보고서와 실제 내보내기 수치를 확인한다", async ({
  page,
}) => {
  await page.goto("/#//dashboard");
  const example = page.getByRole("button", { name: "동아리 출석 열기" });
  await expect(example).toBeVisible();
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "작업 영역으로 이동" });
  await expect(skip).toBeFocused();
  await expect(skip).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");
  await expect(page.locator("#workspace-content")).toBeFocused();
  await example.click();
  const nav = page.getByRole("navigation", { name: "주 탐색" });
  await expect(nav.getByRole("button", { disabled: false })).toHaveCount(8);
  const hunter = nav.getByRole("button", {
    name: "Exploit Hunter",
    exact: true,
  });
  await hunter.focus();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("cell", { name: "+40", exact: true }),
  ).toBeVisible();
  await nav.getByRole("button", { name: "Rule Studio", exact: true }).click();
  const editor = page.getByLabel("YAML 소스", { exact: true });
  await expect(editor).toHaveValue(/club-attendance/);
  const firstSource = await editor.inputValue();
  await editor.fill(
    firstSource.replace("club-attendance", "club-attendance-next"),
  );
  const saved = page.waitForResponse(
    (r) =>
      r.request().method() === "POST" &&
      r.url().endsWith("/revisions") &&
      r.ok(),
  );
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  await saved;
  await expect(
    page.getByRole("button", { name: "버전 저장", exact: true }),
  ).toBeDisabled();
  await nav.getByRole("button", { name: "Dashboard", exact: true }).click();
  const previous = page
    .locator(".scenario")
    .filter({ hasText: "이전 버전" })
    .getByRole("link", { name: /보고서 열기/ });
  await previous.focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/report\?run=/);
  await expect(
    page.getByLabel("컨텍스트 검사기").getByText("이전 버전", { exact: true }),
  ).toBeVisible();
  const table = page.getByRole("table", { name: "동일 기여 경로" });
  await expect(
    table
      .getByRole("row")
      .filter({ has: page.getByRole("cell", { name: "+40", exact: true }) }),
  ).toContainText("50");
  const exportText = async (label: string) => {
    const ready = page.waitForEvent("download");
    await page.getByRole("link", { name: label }).click();
    const file = await (await ready).path();
    expect(file).toBeTruthy();
    return readFile(file!, "utf8");
  };
  const report = JSON.parse(await exportText("JSON 다운로드"));
  expect(report.run_id).toBe(
    new URLSearchParams(new URL(page.url()).hash.split("?")[1]).get("run"),
  );
  expect(report.summary.max_gap).toBe(40);
  expect(report.summary.witnesses).toContainEqual(
    expect.objectContaining({
      normal_reward: 50,
      alternative_reward: 90,
      gap: 40,
    }),
  );
  const md = await exportText("Markdown 다운로드");
  for (const entry of [
    "정상 50점",
    "대안 90점",
    "범위 내 최대 격차 · 40",
    report.revision_hash,
    report.result_hash,
  ])
    expect(md).toContain(entry);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
