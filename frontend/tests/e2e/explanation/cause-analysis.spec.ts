import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { button } from "../authoring-controls";

test("선택한 증인과 보호 조건에 귀속해 원인 검산 결과를 표시하고 저장한다", async ({
  page,
}, info) => {
  const source = JSON.stringify({
    schema_version: 1,
    id: "counter",
    actors: ["one"],
    state: { level: { type: "int", min: 0, max: 2, initial: 0 } },
    reward: { min: 0, max: 2, initial: 0 },
    contribution: { work: { min: 0, max: 2, initial: 0 } },
    actions: [
      {
        id: "raise_level",
        guard: "level < 2",
        effects: [{ set: "level", value: "level + 1" }],
      },
    ],
    normal_actions: ["raise_level"],
    invariants: ["level < 1", "level < 2"],
  });
  const created = await page.request.post("/api/v1/projects", {
    data: { name: "원인 검산", source },
  });
  expect(created.ok()).toBe(true);
  const { id, head_id } = await created.json();
  const goldens = [
    {
      id: "first_move",
      actor: "one",
      intent: "첫 행동과 그 결과를 보존한다.",
      actions: ["raise_level"],
      expected: {
        allowed: [true],
        reward: 0,
        contribution: { work: 0 },
        state: { level: 1 },
      },
    },
  ];
  const revision = await page.request.post(
    "/api/v1/projects/" + id + "/revisions",
    {
      data: { parent_id: head_id, source, goldens },
    },
  );
  expect(revision.ok()).toBe(true);
  const savedGoldens = (await revision.json()).goldens;
  await page.goto("/#/" + id + "/studio");
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  const packetResponse = page.waitForResponse((r) =>
    r.url().includes("/semantic/result"),
  );
  await button(page, "현재 규칙 검사").click();
  const packet = await (await packetResponse).json();
  expect(packet.analysis.findings).toHaveLength(2);

  // Hold the first response until the user has selected another finding.
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const requested = page.waitForRequest((r) =>
    r.url().endsWith("/semantic/causes"),
  );
  await page.route(
    "**/semantic/causes",
    async (route) => {
      await gate;
      await route.fulfill({
        status: 200,
        json: {
          first_violation_step: 1,
          observation_sites: [],
          direct_move: null,
          predecessors: [],
          candidates: [],
          minimal_sets: [],
          scope: "outdated result",
          complete: false,
          interventions_tested: 0,
          protected_checked: 0,
        },
      });
    },
    { times: 1 },
  );
  await button(page, "원인 규칙 검산").click();
  expect((await requested).postDataJSON().witness).toEqual(
    packet.analysis.findings[0],
  );
  await page
    .getByRole("table", { name: "발견 항목 선택" })
    .getByRole("button", { name: /^2\. / })
    .click();
  release();
  const liveResponse = page.waitForResponse(
    (r) =>
      r.url().endsWith("/semantic/causes") &&
      r.request().postDataJSON().witness.property_id ===
        packet.analysis.findings[1].property_id,
  );
  await button(page, "원인 규칙 검산").click();
  const live = await liveResponse;
  expect(live.ok()).toBe(true);
  const analysis = await live.json();
  const detail = page.getByRole("region", { name: "원인 검산 결과" });
  await expect(detail).toContainText(analysis.scope);
  await expect(page.getByText("outdated result", { exact: false })).toHaveCount(
    0,
  );
  const saving = page.waitForEvent("download");
  await button(page, "원인 검산 JSON 내보내기").click();
  const output = info.outputPath("cause.json");
  await (await saving).saveAs(output);
  const saved = JSON.parse(await readFile(output, "utf8"));
  expect(saved.witness).toEqual(packet.analysis.findings[1]);
  expect(saved.evidence_sha256).toBe(packet.analysis.evidence_hashes[1]);
  expect(saved.input.goldens).toEqual(savedGoldens);
  expect(live.request().postDataJSON().goldens).toEqual(savedGoldens);
  expect(saved.analysis).toEqual(analysis);
  const exporting = page.waitForEvent("download");
  await button(page, "Markdown 보고서 내보내기").click();
  const report = info.outputPath("cause.md");
  await (await exporting).saveAs(report);
  const markdown = await readFile(report, "utf8");
  expect(markdown).toContain(analysis.scope);
  expect(markdown).not.toContain("outdated result");
});
