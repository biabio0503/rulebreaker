import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "@playwright/test";
import { parse, stringify } from "yaml";
import type { RuleModel, Schemas } from "../../../src/api/client";
import { applyForm, button } from "../authoring-controls";

// Only game rules and design obligations cross this boundary. Studio submits every
// analysis and independently asks the running HTTP server to replay its receipt.
const repo = fileURLToPath(new URL("../../../../", import.meta.url));
const inputs: Record<string, Schemas["SemanticInput"]> = JSON.parse(
  execFileSync(
    ".venv/bin/python",
    ["tests/detection/produce_packets.py", "--inputs-only"],
    { cwd: repo, encoding: "utf8" },
  ),
);
async function openGame(page: Page, source: string) {
  const res = await page.request.post("/api/v1/projects", {
    data: { name: "통합 검증", source },
  });
  expect(res.ok()).toBe(true);
  const { id } = await res.json();
  await page.goto("/#/" + id + "/studio");
}
async function analyze(page: Page): Promise<Schemas["AnalysisPacket"]> {
  const response = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith("/semantic/result"),
  );
  await button(page, "현재 규칙 검사").click();
  const live = await response;
  expect(live.ok()).toBe(true);
  return live.json();
}
for (const [kind, input] of Object.entries(inputs)) {
  test("실제 분석·원인·영수증 재생 · " + kind, async ({ page }) => {
    await openGame(page, input.source);
    await page.getByText("규칙 검증 V2", { exact: true }).click();
    await page.getByLabel("검증에 사용할 근거").selectOption("intent");
    await button(page, "설계 의도 YAML 편집").click();
    await page
      .getByLabel("독립 설계 의도 YAML")
      .fill(stringify({ properties: input.contract.properties }));
    await button(page, "의도 검증 및 반영").click();
    const packet = await analyze(page);
    expect(packet.candidate.source_sha256).toBe(
      createHash("sha256").update(input.source).digest("hex"),
    );
    const results = page.getByRole("region", { name: "분석 결과" });
    const list = packet.analysis.findings!;
    const i = list.findIndex((w) => w.kind === kind);
    expect(i).toBeGreaterThanOrEqual(0);
    if (list.length > 1)
      await results
        .getByRole("table", { name: "발견 항목 선택" })
        .getByRole("button", { name: new RegExp("^" + (i + 1) + "\\. ") })
        .click();
    const w = list[i]!,
      detail = packet.finding_details[i]!;
    expect(detail.evidence_sha256).toBe(packet.analysis.evidence_hashes[i]);
    await expect(results).toContainText("이 반례에서 관측한 발생 조건");
    await expect(results.getByRole("article")).toContainText(w.property_id);
    if (detail.violation_step != null) {
      await page
        .getByLabel("재생할 단계")
        .selectOption(String(detail.violation_step));
      await expect(
        results.getByRole("heading", { name: /최초 위반 관측/ }),
      ).toBeVisible();
    } else {
      await expect(results).toContainText(w.certificate!.digest);
    }
    await button(page, "행동열 다시 재생").click();
    await expect(results).toContainText("규칙에서 반례 재생 확인");
  });
}

test("폼에서 순서·이행·차례·대상을 작성하고 편집본의 무상태 선행 수를 추적한다", async ({
  page,
}, info) => {
  page.setDefaultTimeout(8000);
  const model: RuleModel = parse(inputs.interaction!.source);
  model.actions[0]!.guard = true;
  model.actions[0]!.effects = [];
  model.actions[1]!.guard = true;
  model.actors = ["east", "west"];
  delete model.actions[1]!.target_bindings;
  model.actions.push({ id: "reset", guard: true, effects: [] });
  await openGame(page, "# 원문 주석\n" + stringify(model));
  await button(page, "폼").click();
  await button(page, "행동·효과").click();
  await page
    .getByRole("combobox", { name: "행동 선택", exact: true })
    .selectOption("1");
  await page.getByLabel("대상 역할 명시").check();
  await page.getByLabel("추가할 역할 이름").fill("destination");
  await page.getByLabel("연결할 매개변수").selectOption("slot");
  await button(page, "대상 역할 추가").click();
  await button(page, "검증 조건").click();
  const duty = async (criterion: string) => {
    await button(page, "검증 조건 추가").click();
    const group = page.locator(".rule-form .board-property").last();
    await group
      .getByRole("combobox", { name: "검사 속성", exact: true })
      .selectOption(criterion);
    await group.getByLabel("근거 문장").fill(criterion);
    await group.getByLabel("검사할 행동").selectOption("finish");
    return group;
  };
  const interaction = await duty("interaction");
  await button(page, "선행 행동 추가").click();
  await button(page, "선행 행동 추가").click();
  await interaction.getByLabel("순서를 초기화할 행동").selectOption("reset");
  await interaction
    .getByLabel("성립해야 할 식", { exact: true })
    .fill("post_pieces == 1");
  const turn = await duty("turn_transition");
  await turn.getByLabel("차례를 기록하는 공유 열거형").selectOption("turn");
  await turn.getByLabel("차례 순서 1").selectOption("west");
  const required = await duty("required_action");
  await required.getByLabel("기한 내 이행할 행동 ID").fill("prepare");
  const source = await applyForm(page);
  expect(source).toContain("# 원문 주석");
  const edited: RuleModel = parse(source);
  expect(edited.actions[1]!.target_bindings).toEqual({ destination: "slot" });
  expect(edited.obligations).toMatchObject([
    {
      criterion: "interaction",
      prerequisite_actions: ["prepare", "prepare"],
      reset_action: "reset",
    },
    {
      criterion: "turn_transition",
      rotation: { field: "turn", order: ["west", "east"] },
    },
    { criterion: "required_action", fulfill_action: "prepare" },
  ]);
  await page.getByText("규칙서 미리보기", { exact: true }).click();
  await expect(page.locator(".rulebook")).toContainText("prepare → prepare");
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  const packet = await analyze(page);
  const i = packet.analysis.findings!.findIndex(
    (w) => w.kind === "interaction",
  );
  expect(i).toBeGreaterThanOrEqual(0);
  const results = page.getByRole("region", { name: "분석 결과" });
  if (packet.analysis.findings!.length > 1)
    await results
      .getByRole("button", { name: new RegExp("^" + (i + 1) + "\\. ") })
      .click();
  await page.getByLabel("재생할 단계").selectOption("3");
  await expect(results).toContainText('destination = "left"');
  await page.getByText("규칙 의존성 살펴보기", { exact: true }).click();
  await expect(
    results
      .getByRole("region", { name: "규칙 의존성" })
      .getByRole("listitem")
      .filter({ hasText: "east / prepare" }),
  ).toHaveCount(2);
  await button(page, "행동열 다시 재생").click();
  await expect(results).toContainText("규칙에서 반례 재생 확인");
  const download = page.waitForEvent("download");
  await button(page, "공통 결과 JSON 내보내기").click();
  const path = info.outputPath("live-interaction.json");
  await (await download).saveAs(path);
  expect(JSON.parse(await readFile(path, "utf8"))).toEqual(packet);
});

test("판본별 이름 대응을 적용해 양쪽에서 서로 다른 행동과 주체를 재생한다", async ({
  page,
}) => {
  const candidate: RuleModel = parse(inputs.transition!.source);
  const ref: RuleModel = structuredClone(candidate);
  ref.actors = ["player"];
  ref.actions[0]!.id = "start";
  ref.actions[1]!.effects[1] = { set: "pieces", value: 1, if: true };
  await openGame(page, stringify(candidate));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("reference");
  await page.getByLabel("비교할 판본의 YAML").fill(stringify(ref));
  await page.getByLabel("일치 필수 항목").fill("state.pieces");
  await page.getByText("판본 간 식별자 대응", { exact: true }).click();
  await page
    .getByLabel("기준 이름과 현재 이름의 대응 (JSON)")
    .fill('{"actors":{"player":"east"},"actions":{"start":"prepare"}}');
  const packet = await analyze(page);
  expect(packet.analysis.findings![0]!.certainty).toBe("CONFIRMED");
  await page.getByLabel("재생할 단계").selectOption("1");
  await page.getByText("기준 모델의 같은 단계", { exact: true }).click();
  const replay = page.getByRole("region", { name: "반례 단계별 재생" });
  await expect(replay).toContainText("east / prepare");
  await expect(replay).toContainText("player / start");
  await button(page, "행동열 다시 재생").click();
  await expect(
    page.getByRole("status").filter({ hasText: "반례 재생 확인" }),
  ).toBeVisible();
});

test("초기 위반과 롤백된 효과를 실제 독립 의도 분석에서 구분한다", async ({
  page,
}) => {
  const model: RuleModel = parse(inputs.invariant!.source);
  model.actions[0]!.effects.push({ add_reward: 9, if: true });
  await openGame(page, stringify(model));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  await button(page, "설계 의도 YAML 편집").click();
  await page.getByLabel("독립 설계 의도 YAML").fill(
    stringify({
      properties: [
        { id: "initial", kind: "invariant", expect: "pieces > 0" },
        { id: "legal", kind: "permission", action: "prepare", expect: true },
      ],
    }),
  );
  await button(page, "의도 검증 및 반영").click();
  const packet = await analyze(page);
  const results = page.getByRole("region", { name: "분석 결과" });
  for (const id of ["initial", "legal"]) {
    const i = packet.analysis.findings!.findIndex((w) => w.property_id === id);
    expect(i).toBeGreaterThanOrEqual(0);
    await results
      .getByRole("table", { name: "발견 항목 선택" })
      .getByRole("button", { name: new RegExp("^" + (i + 1) + "\\. ") })
      .click();
    if (id === "initial") {
      await expect(
        results.getByRole("heading", { name: "초기 상태 · 최초 위반 관측" }),
      ).toBeVisible();
      await expect(button(page, "다음 단계")).toBeDisabled();
    } else {
      await button(page, "다음 단계").click();
      const trace = results.getByRole("region", { name: "반례 단계별 재생" });
      await expect(trace).toContainText("거부");
      await expect(
        trace.getByRole("listitem").filter({ hasText: "실행되지 않음" }),
      ).toHaveCount(2);
      await expect(trace.locator("tr.ex-changed")).toHaveCount(0);
    }
    await button(page, "행동열 다시 재생").click();
    await expect(results).toContainText("규칙에서 반례 재생 확인");
  }
});

test("같은 불변식의 독립 원인을 선택해 서로 다른 작성 위치와 반례를 확인한다", async ({
  page,
}) => {
  const model: RuleModel = parse(inputs.invariant!.source);
  model.invariants = ["pieces == 0"];
  model.actions.push({
    id: "spill",
    guard: true,
    effects: [{ set: "pieces", value: 2, if: true }],
  });
  await openGame(page, stringify(model));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  const quick = await analyze(page);
  expect(quick.analysis.findings).toHaveLength(1);
  await page.getByLabel("독립 불변식 원인까지 탐색").check();
  const broad = await analyze(page);
  const witnesses = broad.analysis.findings!;
  expect(broad.input.contract.independent_invariant_causes).toBe(true);
  expect(witnesses.map((w) => w.moves?.at(-1)?.action).sort()).toEqual([
    "finish",
    "spill",
  ]);
  const table = page.getByRole("table", { name: "발견 항목 선택" });
  for (const [i, w] of witnesses.entries()) {
    const row = table.getByRole("row").nth(i + 1);
    await expect(row).toContainText(w.causes![0]!.path.join("."));
    await row
      .getByRole("button", { name: new RegExp("^" + (i + 1) + "\\. ") })
      .click();
    await button(page, "행동열 다시 재생").click();
    await expect(
      page.getByRole("status").filter({ hasText: "반례 재생 확인" }),
    ).toBeVisible();
  }
});

test("권한 폼에서 미선언 행동을 요구하고 거부된 수를 재생한다", async ({
  page,
}) => {
  await openGame(page, inputs.permission!.source);
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  const panel = page
    .locator(".board-panel")
    .filter({ has: button(page, "현재 규칙 검사") });
  await panel
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption("permission");
  await panel.getByLabel("근거 문장").fill("끝내기 전에 되돌릴 수 있다");
  await panel.getByText("미선언 행동의 권한 검사", { exact: true }).click();
  await panel.getByLabel("의도에서 요구하는 행동 ID").fill("undo");
  await panel.getByLabel("성립해야 할 식", { exact: true }).fill("true");
  await expect(
    panel.getByRole("combobox", { name: "검사할 행동", exact: true }),
  ).toHaveValue("undo");
  const packet = await analyze(page);
  expect(packet.analysis.witness?.moves?.[0]?.action).toBe("undo");
  expect(
    packet.finding_details[0]?.candidate_steps[0]?.execution.guard,
  ).toBeNull();
  await button(page, "다음 단계").click();
  await expect(
    page.getByRole("region", { name: "반례 단계별 재생" }),
  ).toContainText("거부");
  await button(page, "행동열 다시 재생").click();
  await expect(
    page.getByRole("status").filter({ hasText: "반례 재생 확인" }),
  ).toBeVisible();
});

test("최초 위반을 일으킨 수와 재발급 뒤의 종점 관측을 구분한다", async ({
  page,
}) => {
  const model: RuleModel = parse(inputs.invariant!.source);
  model.terminal = false;
  model.state = {
    issued: { type: "bool", initial: false, scope: "shared" },
    stock: { type: "int", initial: 2, min: 0, max: 2, scope: "shared" },
  };
  model.actions = [
    {
      id: "issue",
      guard: "not issued and stock > 0",
      effects: [
        { if: true, set: "issued", value: true },
        { if: true, set: "stock", value: "stock - 1" },
      ],
    },
    {
      id: "clear",
      guard: "issued",
      effects: [{ if: true, set: "issued", value: false }],
    },
  ];
  model.invariants = ["(issued and stock == 1) or (not issued and stock == 2)"];
  await openGame(page, stringify(model));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  const packet = await analyze(page);
  const i = packet.analysis.findings!.findIndex((w) => w.moves?.length === 3);
  expect(i).toBeGreaterThanOrEqual(0);
  const result = page.getByRole("region", { name: "분석 결과" });
  await result
    .getByRole("table", { name: "발견 항목 선택" })
    .getByRole("button", { name: new RegExp("^" + (i + 1) + "\\. ") })
    .click();
  await expect(result.getByRole("article")).toContainText(
    "최초 위반은 2수 (east / clear)",
  );
  await expect(result.getByRole("article")).toContainText("3수 직후");
  await button(page, "판정 단계로 이동").click();
  await expect(
    result.getByRole("heading", { name: "2수 · 최초 위반 관측" }),
  ).toBeVisible();
  await button(page, "다음 단계").click();
  await expect(
    result.getByRole("heading", { name: "3수 · 종점 관측" }),
  ).toBeVisible();
  await button(page, "행동열 다시 재생").click();
  await expect(result).toContainText("규칙에서 반례 재생 확인");
});
