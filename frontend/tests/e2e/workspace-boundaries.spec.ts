import { expect, test } from "@playwright/test";
import { stringify } from "yaml";
import type { Schemas } from "../../src/api/client";

// A linear counter reaches its declared boundary at exactly 96 successful moves.
// Extra observable fields and disabled audit actions stress presentation only.
function counterModel() {
  const counter = "count_".padEnd(64, "x");
  const advance = "advance_".padEnd(64, "x");
  const fields = Array.from({ length: 63 }, (_, i) => "flag_" + i);
  const source = stringify({
    schema_version: 1,
    id: "counter-boundary",
    actors: ["runner"],
    state: {
      [counter]: { type: "int", min: 0, max: 96, initial: 0 },
      ...Object.fromEntries(
        fields.map((field) => [field, { type: "bool", initial: false }]),
      ),
    },
    reward: { min: 0, max: 1, initial: 0 },
    contribution: Object.fromEntries(
      Array.from({ length: 24 }, (_, i) => [
        "ledger_" + i,
        { min: 0, max: 1, initial: 0 },
      ]),
    ),
    actions: [
      {
        id: advance,
        guard: counter + " < 96",
        effects: [{ set: counter, value: counter + " + 1" }],
      },
      ...Array.from({ length: 10 }, (_, i) => ({
        id: "audit_" + i,
        guard: fields[i],
        effects: fields
          .slice(10 + i, 30 + i)
          .map((field) => ({ set: field, value: true })),
      })),
    ],
    normal_actions: [advance],
    obligations: [
      {
        id: "counter_limit",
        kind: "invariant",
        expect: counter + " < 96",
        source: "96번째 이동 전까지 허용하는 카운터",
      },
    ],
  });
  return { source, counter, advance };
}

test("96수 반례에서 긴 이름, 상태표 페이지, 그래프와 판정 위치를 검사한다", async ({
  page,
  request,
}, info) => {
  const { source, counter, advance } = counterModel();
  const errors: string[] = [];
  const requests: Record<string, number> = {};
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("request", (r) => {
    const path = r.method() + " " + new URL(r.url()).pathname;
    if (path.includes("/api/v1/")) requests[path] = (requests[path] ?? 0) + 1;
  });
  const created = await request.post("/api/v1/projects", {
    data: { name: "긴 반례 경계 검사" },
  });
  expect(created.ok()).toBe(true);
  const { id } = await created.json();
  const saved = await request.post("/api/v1/projects/" + id + "/revisions", {
    data: { source, parent_id: null, goldens: [] },
  });
  expect(saved.ok(), await saved.text()).toBe(true);
  const revision: Schemas["Revision"] = await saved.json();
  const start = Date.now();
  await page.goto("/#/" + id + "/workspace");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await expect(button("분석 실행")).toBeEnabled();
  const opened = Date.now();
  await button("설계 계약").click();
  await page.getByLabel("최대 행동 수").fill("100");
  await page.getByText("탐색 자원 한도", { exact: true }).click();
  await page.getByLabel("탐색 시간 (초)").fill("30");
  const reply = page.waitForResponse((r) =>
    r.url().includes("/semantic/result?"),
  );
  const runAt = Date.now();
  await button("분석 실행").click();
  const response = await reply;
  expect(response.ok()).toBe(true);
  const packet: Schemas["AnalysisPacket"] = await response.json();
  const finding = packet.analysis.findings?.find(
    (w) => w.property_id === "counter_limit",
  );
  expect(finding?.moves).toHaveLength(96);
  const strip = page.getByRole("group", { name: "행동 타임라인", exact: true });
  const nodes = strip.getByRole("button");
  await expect(nodes).toHaveCount(97);
  await expect(nodes.last()).toHaveAttribute("aria-current", "step");
  await expect(nodes.last()).toContainText(advance);
  const rendered = Date.now();
  const table = page.getByRole("table", { name: "이전 상태와 이후 상태" });
  const counterRow = table.getByRole("row").filter({
    has: page.getByRole("rowheader", { name: counter, exact: true }),
  });
  await expect(counterRow).toContainText(/95\s*96\s*\+1/);
  const tableAt = Date.now();
  await page.getByLabel("변경된 변수만").uncheck();
  await expect(table.locator("tbody tr")).toHaveCount(80);
  await page.getByRole("button", { name: /변수 더 보기/ }).click();
  await expect(table.locator("tbody tr")).toHaveCount(90);
  const paged = Date.now();
  await button("초기 상태로").click();
  await expect(nodes.first()).toHaveAttribute("aria-current", "step");
  await nodes.first().focus();
  await page.keyboard.press("End");
  await expect(nodes.last()).toBeFocused();
  await page.keyboard.press("ArrowLeft");
  await expect(nodes.nth(95)).toBeFocused();
  await expect(counterRow).toContainText(/94\s*95\s*\+1/);
  const stepped = Date.now();
  const graphReply = page.waitForResponse(
    (r) => r.url().endsWith("/graph") && r.ok(),
  );
  await button("규칙 그래프").click();
  const graph: Schemas["GraphDTO"] = await (await graphReply).json();
  const select = page.getByRole("combobox", { name: /그래프 노드/ });
  await expect(select.locator("option")).toHaveCount(graph.nodes.length);
  const audit = graph.nodes.find(
    (n) => n.kind === "action" && n.label === "audit_0",
  );
  expect(audit).toBeDefined();
  await select.selectOption(audit!.id);
  const neighborhood = page.getByRole("group", {
    name: "선택한 노드의 인접 규칙 그래프",
  });
  await expect(neighborhood).toBeVisible();
  const incident = graph.edges.filter(
    (edge) => edge.source === audit!.id || edge.target === audit!.id,
  );
  await expect(
    page.getByText("인접 관계 " + incident.length + "개", { exact: true }),
  ).toBeVisible();
  const graphAt = Date.now();
  expect(graph.nodes.length).toBeGreaterThan(100);
  expect(graph.edges.length).toBeGreaterThan(100);
  const metrics = {
    viewport: page.viewportSize(),
    sourceBytes: Buffer.byteLength(source),
    witnessMoves: finding?.moves?.length,
    states: packet.analysis.states,
    transitions: packet.analysis.transitions,
    reason: packet.analysis.reason,
    firstViolationStep: packet.finding_details[0]?.violation_step,
    timelineNodes: await nodes.count(),
    tableRows: await table.locator("tbody tr").count(),
    graphTruncated: graph.truncated,
    graphNodes: graph.nodes.length,
    graphEdges: graph.edges.length,
    incidentEdges: incident.length,
    svgLines: await neighborhood.locator("path.relation").count(),
    documentElements: await page.locator("*").count(),
    elapsedMs: {
      openAndValidate: opened - start,
      clickRunToRenderedWitness: rendered - runAt,
      expandTable: paged - tableAt,
      keyboardNavigation: stepped - paged,
      loadAndSelectGraphNode: graphAt - stepped,
    },
    requests,
    errors,
  };
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(requests["GET /api/v1/revisions/" + revision.id]).toBe(1);
  expect(requests["POST /api/v1/validate"]).toBe(1);
  expect(requests["POST /api/v1/semantic/result"]).toBe(1);
  expect(metrics.svgLines).toBe(incident.length);
  if (graph.truncated)
    await expect(
      page.getByText("표시 한도에 도달했습니다.", { exact: true }),
    ).toBeVisible();
  expect(errors).toEqual([]);
  await info.attach("boundary-metrics", {
    body: JSON.stringify(metrics, null, 2),
    contentType: "application/json",
  });
});
