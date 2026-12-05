import { expect, test } from "@playwright/test";
import type { Schemas } from "../../src/api/client";

test("여러 발견 전환과 선택한 결함 복귀가 각 최초 단계를 복원한다", async ({
  page,
}) => {
  // Exercise selection with an explicitly synthetic second packet entry.
  await page.route("**/api/v1/semantic/result?*", async (route) => {
    const response = await route.fetch();
    const packet = (await response.json()) as Schemas["AnalysisPacket"];
    const original = packet.analysis.findings?.[0];
    const detail = packet.finding_details[0];
    if (original && detail) {
      const hash = "a".repeat(64);
      packet.analysis.findings!.push({
        ...original,
        property_id: "synthetic_second_finding",
        first_violation_step: 1,
      });
      packet.analysis.evidence_hashes.push(hash);
      packet.finding_details.push({
        ...detail,
        finding_id: "synthetic-second",
        evidence_sha256: hash,
        violation_step: 1,
      });
    }
    await route.fulfill({ response, json: packet });
  });
  await page.goto("/");
  await page.getByRole("button", { name: /환불 예제 열기/ }).click();
  await page.getByRole("button", { name: "분석 실행", exact: true }).click();
  const inspector = page.getByRole("region", { name: "분석 결과" });
  const second = inspector.getByRole("button", {
    name: /synthetic_second_finding/,
  });
  await second.click();
  const graphButton = inspector.getByRole("button", {
    name: "의존성 그래프에서 확인",
  });
  await expect(graphButton).toBeEnabled();
  await graphButton.click();
  await expect(
    page.locator(".rb-graph .graph-node.active").first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "규칙 편집", exact: true }).click();
  const timeline = page.getByRole("group", { name: "행동 타임라인" });
  await expect(
    timeline.getByRole("button", { name: /apply.*최초 위반/ }),
  ).toHaveAttribute("aria-current", "step");
  await page.getByRole("button", { name: "다음 단계" }).click();
  await expect(timeline.getByRole("button", { name: /pay/ })).toHaveAttribute(
    "aria-current",
    "step",
  );
  await inspector
    .getByRole("button", { name: "선택한 결함으로 돌아가기" })
    .click();
  await expect(
    timeline.getByRole("button", { name: /apply.*최초 위반/ }),
  ).toHaveAttribute("aria-current", "step");
  await inspector
    .getByRole("button", { name: /확정 결함.*refund_amount/ })
    .click();
  await expect(
    timeline.getByRole("button", { name: /cancel.*최초 위반/ }),
  ).toHaveAttribute("aria-current", "step");
  const source = page.getByRole("textbox", { name: "YAML 소스", exact: true });
  await source.fill((await source.inputValue()) + "\n");
  const run = page.getByRole("button", { name: "분석 실행", exact: true });
  await expect(run).toBeEnabled();
  await run.click();
  await expect(
    inspector.getByRole("button", { name: "의존성 그래프에서 확인" }),
  ).toBeDisabled();
});
