import { copyFile, mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import type { Page, TestInfo } from "@playwright/test";

export async function captureEvidence(
  page: Page,
  info: TestInfo,
  round: number,
  name: string,
) {
  const output = info.outputPath(name + ".png");
  await page.screenshot({ path: output });
  if (process.env.RULEBREAK_UPDATE_EVIDENCE === "1") {
    const directory = resolve(
      info.config.rootDir,
      "../../../docs/evidence",
      "round-" + round,
    );
    const width = page.viewportSize()?.width;
    if (!width) throw Error("Evidence capture requires a fixed viewport.");
    await mkdir(directory, { recursive: true });
    await copyFile(output, resolve(directory, name + "-" + width + ".png"));
  }
}
