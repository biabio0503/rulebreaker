import { expect, test } from "@playwright/test";
import { captureEvidence } from "./evidence";

for (const [example, maxGap, pairCount] of [
  ["퀘스트 보상", 90, 1],
  ["봉사 포인트", 0, 0],
] as const) {
  test(
    example + " 탐색의 실제 JSON/Markdown 보고서와 화면 지표가 일치한다",
    async ({ page }, info) => {
      const errors: string[] = [];
      page.on("pageerror", (e) => errors.push(e.message));
      page.on("console", (e) => {
        if (e.type() === "error") errors.push(e.text());
      });
      await page.goto("/#//dashboard");
      await page.getByRole("button", { name: example + " 열기" }).click();
      await page.getByRole("button", { name: "Report", exact: true }).click();
      await expect(page.getByText("저장된 실행이 없습니다")).toBeVisible();
      await page.getByRole("button", { name: "탐색 열기" }).click();
      await page.getByRole("button", { name: "탐색 시작" }).click();
      await expect(
        page.getByRole("main").getByText("COMPLETE", { exact: true }),
      ).toBeVisible();
      await page.getByRole("button", { name: "Report", exact: true }).click();
      await expect(
        page
          .getByRole("definition")
          .filter({ hasText: maxGap + "점" })
          .first(),
      ).toBeVisible();
      const reportLink = page.getByRole("link", { name: "JSON 다운로드" });
      const response = await page.request.get(
        (await reportLink.getAttribute("href"))!,
      );
      expect(response.ok()).toBeTruthy();
      const report = await response.json();
      expect(report.summary.max_gap).toBe(maxGap);
      expect(report.summary.pair_count).toBe(pairCount);
      expect(report.bounds.depth).toBe(8);
      const download = page.waitForEvent("download");
      await page.getByRole("link", { name: "Markdown 다운로드" }).click();
      expect((await download).suggestedFilename()).toBe(
        "rulebreak-" + report.run_id + ".md",
      );
      if (maxGap > 0) await captureEvidence(page, info, 13, "report");
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      expect(errors).toEqual([]);
    },
  );
}
