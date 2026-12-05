import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("커넥트 포의 반례와 확인 근거를 보고서로 내보낸다", async ({
  page,
}, info) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/#//dashboard");
  await button("커넥트 포 · 마지막 네 칸 열기").click();
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await button("현재 규칙 검사").click();
  await expect(
    page.getByText("확정 결함", { exact: true }).first(),
  ).toBeVisible();
  const pending = page.waitForEvent("download");
  await button("검증 보고서 내보내기").click();
  const filename = info.outputPath("connect-four-report.json");
  await (await pending).saveAs(filename);
  const report = JSON.parse(await readFile(filename, "utf8"));
  expect(report.analysis.status).toBe("CONFIRMED");
  expect(report.analysis.findings[0].moves.length).toBeGreaterThan(0);
  expect(report.analysis.evidence_hashes).toHaveLength(
    report.analysis.findings.length,
  );
  expect(report.source).toBe(await page.getByLabel("YAML 소스").inputValue());
  expect(report).not.toHaveProperty("repairs");
});
