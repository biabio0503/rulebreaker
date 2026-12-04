import { expect, test } from "@playwright/test";
import { readFile, writeFile } from "node:fs/promises";
import { parse } from "yaml";
import type { Schemas } from "../../src/api/client";
import {
  action,
  applyForm,
  button,
  condition,
  field,
  openBlank,
  save,
  setEffect,
} from "./authoring-controls";

test.use({ serviceWorkers: "block" });

test("빈 폼에서 님 마지막 돌을 작성하고 실제 분석·그래프·수정 판본을 오프라인으로 조사한다", async ({
  page,
  context,
}, info) => {
  test.setTimeout(90_000);
  page.setDefaultTimeout(10_000);
  const allowed = new Set(["127.0.0.1", "localhost", "[::1]"]);
  const blocked: string[] = [],
    local = new Set<string>(),
    browserErrors: string[] = [];
  page.on("pageerror", (error) => browserErrors.push(error.message));
  await context.route(/^https?:\/\//, async (route) => {
    const url = new URL(route.request().url());
    if (allowed.has(url.hostname)) {
      local.add(url.origin);
      await route.continue();
    } else {
      blocked.push(url.origin);
      await route.abort();
    }
  });
  await context.routeWebSocket(/.*/, (ws) => {
    const url = new URL(ws.url());
    if (allowed.has(url.hostname)) {
      local.add(url.origin);
      ws.connectToServer();
    } else {
      blocked.push(url.origin);
      ws.close();
    }
  });
  // Ordinary play has exactly one counter and one move remaining. Leaving the
  // counter in place is an intentional test mutation of normal-play Nim.
  await openBlank(page, "last-counter", ["A", "B"]);
  await field(page, "stones", "int", "shared", { max: "1", initial: "1" });
  await action(page, "take", "A", true);
  await condition(page, "실행 조건 (guard)", [
    { left: "stones", op: "==", value: "1" },
  ]);
  await setEffect(page, 1, "stones", {
    variable: "stones",
    op: "-",
    integer: 0,
  });
  await button(page, "제약").click();
  await page.getByLabel("정상 행동 ID", { exact: true }).fill("take");
  await condition(page, "행동 종료 조건", [
    { left: "stones", op: "==", value: "0" },
  ]);
  await button(page, "검증 조건").click();
  await button(page, "검증 조건 추가").click();
  await page
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption("transition");
  await page.getByLabel("검증 조건 ID", { exact: true }).fill("last_removed");
  await page
    .getByLabel("근거 문장")
    .fill("마지막 돌을 가져가면 더미가 비어야 한다.");
  await page
    .getByRole("combobox", { name: "검사할 행동", exact: true })
    .selectOption("take");
  await page
    .getByLabel("성립해야 할 식", { exact: true })
    .fill("post_stones == 0");
  const generated = await applyForm(page);
  expect(parse(generated).actions[0].effects[0].value).toBe("stones - 0");
  const broken = await save(page);
  await button(page, "Simulator").click();
  const sim = page.waitForResponse(
    (r) =>
      r.url().endsWith("/simulate") &&
      r.request().postDataJSON().moves?.length === 1,
  );
  await button(page, "한 단계 실행").click();
  const trace = await (await sim).json();
  expect(trace.steps[0].allowed).toBe(true);
  for (const seat of ["A", "B"]) {
    expect(trace.initial[seat].state.stones).toBe(1);
    expect(trace.final[seat].state.stones).toBe(1);
  }
  await button(page, "Rule Studio").click();
  await page.getByText("규칙서 미리보기", { exact: true }).click();
  await expect(page.locator(".rulebook")).toContainText("stones ← stones - 0");
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  async function inspect() {
    const response = page.waitForResponse((r) =>
      new URL(r.url()).pathname.endsWith("/semantic/result"),
    );
    await button(page, "현재 규칙 검사").click();
    const live = await response;
    expect(live.ok()).toBe(true);
    return (await live.json()) as Schemas["AnalysisPacket"];
  }
  const packet = await inspect();
  const findings = packet.analysis.findings!;
  const index = findings.findIndex((f) => f.property_id === "last_removed");
  expect(index).toBeGreaterThanOrEqual(0);
  const finding = findings[index]!;
  expect(finding.moves).toMatchObject([{ actor: "A", action: "take" }]);
  expect(packet.finding_details[index]?.violation_step).toBe(1);
  const result = page.getByRole("region", { name: "분석 결과" });
  const loopIndex = findings.findIndex((f) => f.kind === "closed_cycle");
  expect(loopIndex).toBeGreaterThanOrEqual(0);
  expect(findings[loopIndex]?.certificate).toMatchObject({
    members: 1,
    edges: 1,
  });
  // Both witnesses must execute A's only available action. Its erroneous effect
  // subtracts zero, so the sole reachable node has one edge to itself.
  for (const w of findings) {
    expect(w.moves).toEqual([{ actor: "A", action: "take", params: {} }]);
    const state = {
      state: { stones: 1 },
      reward: 0,
      contribution: { work: 0 },
      terminal: false,
    };
    const snapshot = { A: state, B: state };
    expect(w.initial).toEqual(snapshot);
    expect(w.trace).toEqual([
      { allowed: true, reason: "ALLOWED", before: snapshot, after: snapshot },
    ]);
  }
  expect(finding).toMatchObject({
    certainty: "CONFIRMED",
    expected: true,
    actual: false,
    causes: [
      { side: "candidate", path: ["actions", 0, "effects", 0, "value"] },
    ],
  });
  await result
    .getByRole("button", { name: new RegExp(`^${loopIndex + 1}\\. `) })
    .click();
  await button(page, "행동열 다시 재생").click();
  await expect(result).toContainText("규칙에서 반례 재생 확인");
  await result
    .getByRole("button", { name: new RegExp(`^${index + 1}\\. `) })
    .click();
  await expect(result.getByRole("article")).toContainText(
    "이 반례에서 관측한 발생 조건",
  );
  await expect(result.getByRole("article")).toContainText("last_removed");
  await page.getByLabel("재생할 단계").selectOption("1");
  await expect(result).toContainText("최초 위반 관측");
  await button(page, "행동열 다시 재생").click();
  await expect(result).toContainText("규칙에서 반례 재생 확인");
  await result
    .getByRole("button", { name: "take.effects.0", exact: true })
    .click();
  const graph = result.getByRole("region", { name: "규칙 의존성" });
  await expect(graph.getByLabel("살펴볼 규칙·변수")).toHaveValue(
    "take.effects.0",
  );
  await expect(graph).toContainText("state:stones → 읽기 → take.effects.0");
  await expect(graph).toContainText("take.effects.0 → 쓰기 → state:stones");
  await expect(graph).toContainText("action:take → 실행 → take.effects.0");
  // A read-modify-write pair must remain distinguishable in the rendered SVG.
  const midpoint = (kind: string) =>
    graph
      .locator("path.relation." + kind)
      .evaluate(
        (p: SVGPathElement) => p.getPointAtLength(p.getTotalLength() / 2).y,
      );
  expect(
    Math.abs((await midpoint("read")) - (await midpoint("write"))),
  ).toBeGreaterThan(2);
  await graph
    .getByLabel("선택한 노드의 인접 규칙 그래프")
    .scrollIntoViewIfNeeded();
  await page.screenshot({ path: info.outputPath("live-rule-graph.png") });
  await graph.getByRole("button", { name: /규칙 작성 위치/ }).click();
  const editor = page.getByLabel("YAML 소스");
  await expect(editor).toBeFocused();
  expect(
    await editor.evaluate((el: HTMLTextAreaElement) =>
      el.value.slice(el.selectionStart, el.selectionEnd),
    ),
  ).toContain('value: "stones - 0"');
  const yaml = await editor.inputValue();
  const repaired = yaml.replace("stones - 0", "stones - 1");
  expect(repaired).not.toBe(yaml);
  await editor.fill(repaired);
  const fixed = await inspect();
  expect(fixed.analysis.status).toBe("PROVEN");
  expect(fixed.input.source).toBe(repaired);
  const revision = await save(page);
  expect(revision.parent_id).toBe(broken.id);
  if (!(await button(page, "현재 규칙 검사").isVisible()))
    await page.getByText("규칙 검증 V2", { exact: true }).click();
  const stored = await inspect();
  expect(stored.analysis.candidate_hash).toBe(revision.sha256);
  const download = page.waitForEvent("download");
  await button(page, "검증 보고서 내보내기").click();
  const file = info.outputPath("last-counter.json");
  await (await download).saveAs(file);
  expect(JSON.parse(await readFile(file, "utf8"))).toMatchObject({
    editor_base_revision_id: revision.id,
    source: repaired,
    analysis: { status: "PROVEN", candidate_hash: revision.sha256 },
  });
  await button(page, "Version History").click();
  await page.getByLabel("비교할 버전").selectOption(broken.id);
  const replay = await page.request.post("/api/v1/simulate", {
    data: {
      revision_id: revision.id,
      moves: [
        { actor: "A", action: "take" },
        { actor: "B", action: "take" },
      ],
    },
  });
  const after = await replay.json();
  expect(after.steps.map((s: { allowed: boolean }) => s.allowed)).toEqual([
    true,
    false,
  ]);
  for (const actor of ["A", "B"])
    expect(after.final[actor].state.stones).toBe(0);
  expect(browserErrors).toEqual([]);
  expect(blocked).toEqual([]);
  expect(local.size).toBeGreaterThan(0);
  await writeFile(
    info.outputPath("browser-network.json"),
    JSON.stringify({ local: [...local], blocked, browserErrors }, null, 2),
  );
});
