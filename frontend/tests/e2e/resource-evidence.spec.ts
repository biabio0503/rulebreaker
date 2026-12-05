import { expect, test } from "@playwright/test";
import type { Schemas } from "../../src/api/client";
import { resourceEvidenceLinks } from "../../src/screens/resourceEvidence";

test("같은 갱신을 지목한 두 분석 근거와 원시 경고를 보존한다", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const integer = { type: "int", scope: "shared", min: 0, max: 16, initial: 4 };
  const source = JSON.stringify({
    schema_version: 1,
    id: "yard",
    actors: ["seat"],
    state: { stock: integer, bag: integer },
    reward: { min: 0, max: 10, initial: 0 },
    contribution: { balance: { min: 0, max: 16, initial: 0 } },
    normal_actions: [],
    actions: ["collect", "transfer", "draw"].map((id, index) => ({
      id,
      guard: "stock >= 2 and bag < 12",
      effects: [
        { set: "bag", value: "bag + 1" },
        ...(index < 2 ? [{ set: "stock", value: "stock - 2" }] : []),
      ],
    })),
  });
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("근거 대조");
  await button("만들기").click();
  await button("YAML").click();
  await page.getByLabel("YAML 소스").fill(source);
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByText("자원 보존량 추론", { exact: true }).click();
  const resourceResponse = page.waitForResponse((r) =>
    r.url().endsWith("/semantic/resources"),
  );
  await button("자원 이동 검사").click();
  const report: Schemas["ResourceReport"] = await (
    await resourceResponse
  ).json();
  await expect(
    page.getByText("잠재 위험 · draw", { exact: true }),
  ).toBeVisible();
  await page.getByLabel("유사 행동의 가드·효과 차이 검사").check();
  const primaryResponse = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith("/semantic/result"),
  );
  await button("현재 규칙 검사").click();
  const packet: Schemas["AnalysisPacket"] = await (
    await primaryResponse
  ).json();
  const analysis = packet.analysis;
  await expect(
    page.getByText("연결된 자원 근거 · draw", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText(
      /추가 잠재 위험 0건 · 행동 대칭성 위험에 연결한 자원 근거 1건/,
    ),
  ).toBeVisible();
  await button("자원 반례 재생").click();
  await expect(page.getByText("재생 일치", { exact: true })).toBeVisible();
  const links = resourceEvidenceLinks(report, analysis);
  expect(links.size).toBe(1);
  expect(links.get(0)).toBe(analysis.findings![0]!.property_id);
  expect(report.warnings).toHaveLength(1);
  expect(
    resourceEvidenceLinks(report, { ...analysis, candidate_hash: "old" }).size,
  ).toBe(0);
  const mismatch = structuredClone(report);
  mismatch.warnings[0]!.difference += 1;
  expect(resourceEvidenceLinks(mismatch, analysis).size).toBe(0);
  mismatch.warnings[0]!.difference -= 1;
  mismatch.warnings[0]!.witness.moves![0]!.actor = "another";
  expect(resourceEvidenceLinks(mismatch, analysis).size).toBe(0);
  const unrelatedCause = structuredClone(report);
  unrelatedCause.warnings[0]!.cause_candidates[0]!.path.push(0);
  expect(resourceEvidenceLinks(unrelatedCause, analysis).size).toBe(0);
  expect(
    resourceEvidenceLinks(
      { ...report, warnings: [...report.warnings, ...report.warnings] },
      analysis,
    ).size,
  ).toBe(0);
});
