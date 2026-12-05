import { test, expect, type Page } from "@playwright/test";
import { stringify } from "yaml";
import { mkdir, readFile } from "node:fs/promises";
import { resolve } from "node:path";
import type { Schemas } from "../../src/api/client";
import { field, setEffect } from "./authoring-controls";

const run = (p: Page, name = "분석 실행") =>
  p.getByRole("button", { name, exact: true });
const result = (p: Page) => p.getByRole("region", { name: "분석 결과" });
const inspect = (p: Page) =>
  p.getByRole("complementary", { name: "분석 검사기" });
const editor = (p: Page) =>
  p.getByRole("textbox", { name: "YAML 소스", exact: true });
async function screen(page: Page, name: string) {
  const output = process.env.RULEBREAK_PHASE12_SCREENS;
  if (!output) return;
  await mkdir(output, { recursive: true });
  await page.screenshot({
    path: resolve(output, name + "-" + page.viewportSize()?.width + ".png"),
  });
}
async function open(page: Page, label: string) {
  await page.goto("/");
  await page.getByRole("button", { name: label, exact: false }).click();
  await expect(page).toHaveURL(/\/workspace$/);
  await expect(
    page.getByRole("navigation", { name: "편집 문서" }),
  ).toBeVisible();
}
async function analyze(
  page: Page,
  name?: string,
): Promise<Schemas["AnalysisPacket"]> {
  const reply = page.waitForResponse(
    (r) => r.url().includes("/semantic/result?") && r.ok(),
  );
  await run(page, name).click();
  const packet: Schemas["AnalysisPacket"] = await (await reply).json();
  await expect(result(page)).toBeVisible();
  await expect(result(page)).toContainText(
    "방문 상태 " + packet.analysis.states,
  );
  await expect(result(page)).toContainText(
    "행동 검사 " + packet.analysis.transitions,
  );
  return packet;
}

test("A·D·E 환불 위반의 실측 상태를 재생하고 같은 의무로 수정본을 다시 검사한다", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await open(page, "환불 예제 열기");
  await expect(run(page)).toBeEnabled();
  await screen(page, "workspace-yaml");
  await page.getByRole("button", { name: "설계 계약", exact: true }).click();
  await expect(page.getByLabel("검증에 사용할 근거")).toHaveValue("intent");
  await expect(page.getByLabel("성립해야 할 식", { exact: true })).toHaveValue(
    "post_cash == pre_cash + 1",
  );
  await page
    .getByLabel("성립해야 할 식", { exact: true })
    .scrollIntoViewIfNeeded();
  await screen(page, "contracts");
  await page.getByRole("button", { name: "규칙 편집", exact: true }).click();
  const first = await analyze(page);
  expect(first.analysis).toMatchObject({
    status: "CONFIRMED",
    states: 7,
    transitions: 35,
    search_extent: "exhaustive",
  });
  const refundIndex = (first.analysis.findings ?? []).findIndex(
    (item) => item.property_id === "refund_amount",
  );
  expect(refundIndex).toBeGreaterThanOrEqual(0);
  expect(first.finding_details[refundIndex]?.expectation).toMatchObject({
    kind: "exact",
    field: "cash",
    before: 1,
    expected: 2,
    actual: 4,
    expected_delta: 1,
    actual_delta: 3,
    difference: 2,
  });
  const finding = result(page).getByRole("button", {
    name: /확정 결함.*refund_amount/,
  });
  await finding.click();
  await expect(finding).toContainText("행동 cancel");
  await expect(result(page)).toContainText(
    "A cancellation returns one unit after administration.",
  );
  const comparison = result(page).getByRole("table", {
    name: "참가비 잔액 기대값과 실제값",
  });
  await expect(
    comparison.getByRole("row", { name: "변화량 +1 +3 +2" }),
  ).toBeInViewport();
  await expect(
    comparison.getByRole("row", { name: "상태값 2 4 +2" }),
  ).toBeInViewport();
  await expect(comparison.locator("caption")).toHaveText("행동 직전 1");
  await expect(finding).toContainText(/참가 취소.*참가비 잔액.*2/);
  await expect(result(page)).toContainText("visitor · apply");
  await expect(result(page)).toContainText("visitor · pay");
  await expect(result(page)).toContainText("visitor · cancel");
  const timeline = page.getByRole("group", { name: "행동 타임라인" });
  await expect(
    timeline.getByRole("button", { name: /cancel.*최초 위반/ }),
  ).toHaveAttribute("aria-current", "step");
  const table = page.getByRole("table", { name: "이전 상태와 이후 상태" });
  await expect(
    table.getByRole("row").filter({
      has: page.getByRole("rowheader", { name: "cash", exact: true }),
    }),
  ).toContainText(/cash\s*1\s*4\s*\+3/);
  const mark = page.getByTitle("선택된 규칙 위치");
  const sourceLine = (action: string) =>
    first.input.source
      .split("\n")
      .findIndex((line) => line.trim() === "- id: " + action) + 1;
  await expect(mark).toHaveText(String(sourceLine("cancel")));
  await expect(mark).toBeInViewport();
  await screen(page, "confirmed-state");
  const captureDir = process.env.RULEBREAK_PHASE121_INSPECTOR;
  if (captureDir) {
    await mkdir(captureDir, { recursive: true });
    await inspect(page).screenshot({
      path: resolve(
        captureDir,
        "inspector-" + page.viewportSize()?.width + ".png",
      ),
    });
  }
  await result(page)
    .getByRole("button", { name: "관련 설계 계약 열기" })
    .click();
  await expect(page.getByLabel("성립해야 할 식", { exact: true })).toHaveValue(
    "post_cash == pre_cash + 1",
  );
  await result(page)
    .getByRole("button", { name: "의존성 그래프에서 확인" })
    .click();
  const observation = page.getByRole("region", {
    name: "선택한 반례의 실행 근거",
  });
  await expect(observation).toContainText("결함 자동 추적");
  await expect(observation).toContainText("visitor · cash · 1 → 4");
  const node = page.getByRole("combobox", { name: "그래프 노드" });
  await expect(node.locator("option:checked")).toContainText("cancel");
  await screen(page, "finding-graph");
  await node.selectOption({ label: "pay · 행동" });
  await expect(observation).toContainText("자유 탐색");
  await observation
    .getByRole("button", { name: "결함 자동 추적으로 복귀" })
    .click();
  await expect(node.locator("option:checked")).toContainText("cancel");
  await page.getByRole("button", { name: "규칙 편집", exact: true }).click();
  await page.getByRole("button", { name: "초기 상태로" }).click();
  await expect(page.getByRole("table", { name: "초기 변수 값" })).toBeVisible();
  await page.getByRole("button", { name: "다음 단계" }).click();
  await expect(timeline.getByRole("button", { name: /apply/ })).toHaveAttribute(
    "aria-current",
    "step",
  );
  const apply = timeline.getByRole("button", { name: /apply/ });
  await apply.focus();
  await page.keyboard.press("ArrowRight");
  const pay = timeline.getByRole("button", { name: /pay/ });
  await expect(pay).toBeFocused();
  await expect(mark).toHaveText(String(sourceLine("pay")));
  await expect(mark).toBeInViewport();
  await screen(page, "replay");
  await page.getByRole("button", { name: "자동 재생" }).click();
  await expect(
    timeline.getByRole("button", { name: /cancel/ }),
  ).toHaveAttribute("aria-current", "step");
  await page.getByRole("button", { name: "관련 규칙 열기 · cancel" }).click();
  await expect(editor(page)).toBeFocused();
  await result(page).getByRole("button", { name: "행동열 다시 재생" }).click();
  await expect(result(page)).toContainText("규칙에서 반례 재생 확인");
  await result(page)
    .getByRole("button", { name: "원인 후보", exact: true })
    .click();
  await result(page)
    .getByRole("button", { name: "원인 규칙 검산", exact: true })
    .click();
  await expect(
    result(page).getByRole("button", { name: "원인 검산 JSON 내보내기" }),
  ).toBeVisible();
  await result(page)
    .getByRole("button", { name: "커버리지", exact: true })
    .click();
  await expect(result(page)).toContainText("refund_amount");
  await expect(result(page)).toContainText("한 번 이상 검사된 행동");
  await page.getByRole("button", { name: "규칙 그래프", exact: true }).click();
  await expect(
    page.getByRole("group", { name: "선택한 노드의 인접 규칙 그래프" }),
  ).toBeVisible();
  await expect(
    page.locator(".rb-graph .graph-node.active").first(),
  ).toBeVisible();
  await screen(page, "graph");
  await page.getByRole("button", { name: /원문에서 열기/ }).click();
  const source = await editor(page).inputValue();
  expect(source).toContain("cash + 3");
  await editor(page).fill(source.replace("cash + 3", "cash + 1"));
  await expect(inspect(page)).toContainText("이전 입력의 결과");
  await page.getByRole("button", { name: "관련 규칙 열기 · cancel" }).click();
  const snapshot = page.getByRole("dialog", { name: "분석 당시 원문" });
  await expect(snapshot).toContainText("cash + 3");
  await snapshot.getByRole("button", { name: "닫기" }).click();
  await expect(editor(page)).toHaveValue(/cash \+ 1/);
  const second = await analyze(page, "동일 조건 재검증");
  expect(second.input.contract).toEqual(first.input.contract);
  expect(second.analysis).toMatchObject({
    status: "INCONCLUSIVE",
    search_extent: "exhaustive",
    contract_coverage: {
      dynamic: {
        refund_amount: { checks: 2, violations: 0 },
        large_bib_deposit: { status: "vacuous" },
      },
    },
  });
  const compare = inspect(page).getByRole("region", { name: "실행 비교" });
  if (!(await compare.isVisible()))
    await inspect(page)
      .getByRole("button", { name: "실행 비교", exact: true })
      .click();
  await expect(compare).toContainText("현재 미적용 계약으로 판정 보류");
  await expect(compare).toContainText("이번 실행에서 미관측");
  await expect(compare).toContainText("refund_amount");
  await screen(page, "recheck");
  expect(errors).toEqual([]);
});

test("B 새 프로젝트의 행동과 상태를 폼으로 만들고 독립 계약을 작성한다", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트", exact: true }).click();
  await page.getByLabel("프로젝트 이름").fill("참가 확인");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await field(page, "done", "bool", "actor");
  await page.getByRole("button", { name: "행동·효과", exact: true }).click();
  await page.getByLabel("실행 조건 (guard)", { exact: true }).fill("not done");
  await setEffect(page, 1, "done", { scalar: "true" });
  await page.getByRole("button", { name: "폼 반영", exact: true }).click();
  await expect(run(page)).toBeEnabled();
  await screen(page, "authoring");
  await page.getByRole("button", { name: "설계 계약", exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  await page
    .getByLabel("근거 문장")
    .fill("새 참가 확인은 미처리 상태여야 한다.");
  await page.getByLabel("성립해야 할 식", { exact: true }).fill("not done");
  const report = await analyze(page);
  expect(report.input.source).toContain("not done");
  expect(report.analysis).toMatchObject({
    status: "CONFIRMED",
    findings: [
      expect.objectContaining({
        property_id: "property_1",
        moves: [expect.objectContaining({ action: "participate" })],
      }),
    ],
  });
});

test("C·H·I 보드게임 YAML을 가져오고 폼 왕복 및 구문 오류 복구 후 실제 결과를 확인한다", async ({
  page,
}, info) => {
  const board = await readFile(
    resolve(
      info.config.rootDir,
      "../../../examples/connect-four-endgame/model.yaml",
    ),
    "utf8",
  );
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "YAML 열기", exact: true }),
  ).toBeEnabled();
  await page.getByLabel("시작 화면 YAML 파일").setInputFiles({
    name: "board.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(board),
  });
  await expect(editor(page)).toHaveValue(board);
  await page.getByRole("button", { name: "폼", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await expect(editor(page)).toHaveValue(board);
  await editor(page).fill("actions: [");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(editor(page)).toHaveValue("actions: [");
  await expect(run(page)).toBeDisabled();
  await screen(page, "invalid-yaml");
  await editor(page).fill("# retained comment\n" + board);
  await page.getByRole("button", { name: "폼", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await expect(editor(page)).toHaveValue("# retained comment\n" + board);
  const packet = await analyze(page);
  expect(packet.analysis).toMatchObject({
    status: "CONFIRMED",
    states: 85,
    transitions: 680,
  });
  const turnIndex = (packet.analysis.findings ?? []).findIndex(
    (item) => item.property_id === "turn_gold",
  );
  expect(turnIndex).toBeGreaterThanOrEqual(0);
  expect(packet.finding_details[turnIndex]?.expectation).toMatchObject({
    kind: "permission",
    expected: false,
    actual: true,
  });
  await expect(result(page)).toContainText("turn_gold");
  const permission = result(page).getByRole("table", {
    name: "기대값과 실제값",
  });
  await expect(
    permission.getByRole("row", { name: "행동 판정 거부 허용" }),
  ).toBeInViewport();
  await screen(page, "game");
});
test("F·G 정상 예외와 상태 한도 도달을 서로 다른 탐색 결과로 표시한다", async ({
  page,
}) => {
  await open(page, "축제 VIP 초대 입장");
  const normal = await analyze(page);
  expect(normal.analysis).toMatchObject({
    status: "PROVEN",
    states: 8,
    transitions: 32,
    search_extent: "exhaustive",
  });
  await expect(result(page)).toContainText(
    "도달 가능한 전체 범위에서 조건 충족",
  );
  await screen(page, "normal");
  await page.getByRole("button", { name: "시작 화면", exact: true }).click();
  await page
    .getByRole("button", { name: "환불 예제 열기", exact: true })
    .click();
  await page.getByRole("button", { name: "설계 계약", exact: true }).click();
  await page.getByText("탐색 자원 한도", { exact: true }).click();
  await page.getByLabel("최대 상태 수").fill("2");
  const part = await analyze(page);
  expect(part.analysis).toMatchObject({
    status: "INCONCLUSIVE",
    states: 2,
    reason: "state_limit",
    search_extent: "partial",
  });
  await expect(result(page)).toContainText("전체 탐색 전에 중단됨");
  await expect(result(page)).toContainText("상태 수 한도");
  await screen(page, "partial");
});
test("추론한 허용 차이를 잠재 위험으로만 집계한다", async ({ page }) => {
  const source = stringify({
    schema_version: 1,
    id: "press",
    actors: ["visitor"],
    state: {
      mark: { type: "bool", initial: false },
      gate: { type: "bool", initial: false },
    },
    actions: ["stamp", "fold", "etch"].map((id, index) => ({
      id,
      guard: index === 2 || "gate",
      effects: [{ set: "mark", value: true }],
    })),
    normal_actions: [],
    reward: { min: 0, max: 1, initial: 0 },
    contribution: { score: { min: 0, max: 1, initial: 0 } },
  });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "YAML 열기", exact: true }),
  ).toBeEnabled();
  await page.getByLabel("시작 화면 YAML 파일").setInputFiles({
    name: "press.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(source),
  });
  await page.getByRole("button", { name: "설계 계약", exact: true }).click();
  await page.getByLabel("유사 행동의 가드·효과 차이 검사").check();
  await page.getByRole("button", { name: "규칙 편집", exact: true }).click();
  const packet = await analyze(page);
  expect(packet.analysis.status).toEqual("POTENTIAL_RISK");
  await expect(result(page)).toContainText("확정 결함 0");
  await expect(result(page)).toContainText("잠재 위험 1");
  await expect(result(page)).toContainText("의도된 예외");
  await screen(page, "risk");
});
test("탐색 시간 초과와 잘못된 독립 계약 입력이 전체 충족으로 표시되지 않는다", async ({
  page,
}) => {
  await open(page, "환불 예제 열기");
  await page.getByRole("button", { name: "설계 계약", exact: true }).click();
  await page.getByText("탐색 자원 한도", { exact: true }).click();
  await page.getByLabel("탐색 시간 (초)").fill("0.00000001");
  const clock = await analyze(page);
  expect(clock.analysis).toMatchObject({
    reason: "timeout",
    search_extent: "partial",
  });
  await expect(result(page)).toContainText("시간 한도");
  await page
    .getByRole("button", { name: "설계 의도 YAML 편집", exact: true })
    .click();
  await page
    .getByRole("textbox", { name: "독립 설계 의도 YAML", exact: true })
    .fill("properties: [");
  await expect(run(page)).toBeDisabled();
  await page.getByRole("button", { name: "의도 검증 및 반영" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(
    page.getByRole("textbox", { name: "독립 설계 의도 YAML", exact: true }),
  ).toHaveValue("properties: [");
});

test("패널 너비와 집중 모드를 키보드로 변경하고 좁은 화면에서 서랍 초점을 복원한다", async ({
  page,
}) => {
  await open(page, "환불 예제 열기");
  const panel = page.getByRole("separator", { name: "탐색기 너비" });
  const value = Number(await panel.getAttribute("aria-valuenow"));
  await panel.focus();
  await page.keyboard.press("ArrowRight");
  await expect(panel).toHaveAttribute("aria-valuenow", String(value + 16));
  await page.getByRole("button", { name: "편집기 집중 모드" }).click();
  await expect(inspect(page)).toBeHidden();
  await page.getByRole("button", { name: "편집기 집중 모드" }).click();
  await expect(inspect(page)).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  const trigger = page
    .getByRole("navigation", { name: "작업 패널" })
    .getByRole("button", { name: "규칙 탐색기" });
  await trigger.focus();
  await page.keyboard.press("Enter");
  const explorer = page.getByRole("complementary", { name: "규칙 탐색기" });
  await expect(explorer.getByRole("button", { name: "닫기" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  await expect(explorer).toBeHidden();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
