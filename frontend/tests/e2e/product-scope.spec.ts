import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("보드게임을 분석하고 사용자가 직접 고친 규칙을 다시 검사한다", async ({
  page,
}, info) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/#//dashboard");
  await expect(
    page.getByRole("navigation", { name: "주 탐색" }),
  ).not.toContainText("Patch Lab");
  await button("커넥트 포 · 마지막 네 칸 열기").click();
  await expect(button("자연어 초안")).toHaveCount(0);
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await expect(
    page.getByLabel("검증에 사용할 근거").locator("option"),
  ).toHaveText(["입력 규칙", "설계 의도"]);
  const check = button("현재 규칙 검사");
  await check.click();
  await expect(
    page.getByText("확정 결함", { exact: true }).first(),
  ).toBeVisible();
  await expect(button("보호 조건으로 수정 탐색")).toHaveCount(0);
  await page.getByRole("button", { name: "행동열 다시 재생" }).first().click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();

  const editor = page.getByLabel("YAML 소스");
  const old = await editor.inputValue();
  const broken = "guard: (column == 'c1' and top_1 == 'empty')";
  expect(old).toContain(broken);
  await editor.fill(
    old
      .replace(
        broken,
        "guard: turn == 'gold' and ((column == 'c1' and top_1 == 'empty')",
      )
      .replace(
        "or (column == 'c6' and top_6 == 'empty') or (column == 'c7' and top_7 == 'empty')\n  effects:",
        "or (column == 'c6' and top_6 == 'empty') or (column == 'c7' and top_7 == 'empty'))\n  effects:",
      ),
  );
  await check.click();
  await expect(
    page.getByText("도달 가능한 전체 범위에서 조건 충족"),
  ).toBeVisible();
  const download = page.waitForEvent("download");
  await button("검증 보고서 내보내기").click();
  const filename = info.outputPath("report.json");
  await (await download).saveAs(filename);
  const result = JSON.parse(await readFile(filename, "utf8"));
  expect(result.analysis.status).toBe("PROVEN");
  expect(result.source).toContain("turn == 'gold'");
  const nav = page.getByRole("navigation", { name: "주 탐색" });
  for (const name of [
    "Simulator",
    "Exploit Hunter",
    "Exploit Replay",
    "Rule Graph",
    "Report",
    "Version History",
  ]) {
    await expect(nav.getByRole("button", { name, exact: true })).toBeVisible();
  }
});
