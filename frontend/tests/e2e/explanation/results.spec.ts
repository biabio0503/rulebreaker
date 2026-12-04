import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import Ajv2020 from "ajv/dist/2020.js";
import schema from "../../../../docs/parallel/analysis-result.v1.schema.json" with { type: "json" };
import components from "../../../src/api/schemas.json" with { type: "json" };
import defect from "../../../../docs/parallel/fixtures/defect.json" with { type: "json" };
import cycle from "../../../../docs/parallel/fixtures/cycle.json" with { type: "json" };
import deadlock from "../../../../docs/parallel/fixtures/deadlock.json" with { type: "json" };
import unreachable from "../../../../docs/parallel/fixtures/unreachable.json" with { type: "json" };
import normal from "../../../../docs/parallel/fixtures/normal.json" with { type: "json" };

const ajv = new Ajv2020({ strict: false, validateFormats: false });
ajv.addSchema(components);
const validate = ajv.compile(schema);
const button = (page: Page, name: string) =>
  page.getByRole("button", { name, exact: true });
async function open(page: Page, source: string) {
  const res = await page.request.post("/api/v1/projects", {
    data: { name: "반례 조사", source },
  });
  expect(res.ok()).toBeTruthy();
  const p = await res.json();
  await page.goto("/#/" + p.id + "/studio");
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  return p;
}
test("두 판본의 실제 상태·실행 근거·재검증을 대조하고 보고서와 YAML 위치를 연다", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const p = await open(page, defect.input.source);
  await page.getByLabel("검증에 사용할 근거").selectOption("reference");
  await page.getByLabel("비교할 판본의 YAML").fill(defect.input.reference);
  await page.getByLabel("일치 필수 항목").fill("state.n");
  await button(page, "현재 규칙 검사").click();
  const result = page.getByRole("region", { name: "분석 결과" });
  await expect(result).toContainText("state.n");
  const attribution = result.getByRole("article");
  await expect(
    attribution.getByRole("heading", { name: "종점 차이를 해소한 규칙" }),
  ).toBeVisible();
  await expect(
    attribution.locator("ol").first().getByRole("button"),
  ).toHaveText(/candidate · actions.0.effects.0.value · 36행 12열/);
  await button(page, "다음 단계").click();
  await expect(
    page.getByRole("heading", { name: "1수 · 최초 위반 관측" }),
  ).toBeVisible();
  await expect(result).toContainText("대상 확인 불가");
  await expect(result.locator("tr.ex-changed").first()).toContainText(
    "state.n",
  );
  await page.getByText("기준 모델의 같은 단계", { exact: true }).click();
  await expect(result.locator("table:visible")).toHaveCount(2);
  await expect(button(page, "수별 실행 근거 불러오기")).toHaveCount(0);
  await expect(
    result
      .locator("details[open] code")
      .filter({ hasText: /^give\.effects\.0$/ }),
  ).toBeVisible();
  await expect(button(page, "give.effects.0")).toBeVisible();
  await button(page, "give.effects.0").click();
  await expect(page.getByLabel("살펴볼 규칙·변수")).toHaveValue(
    "give.effects.0",
  );
  await page.getByLabel("그래프 범위").selectOption("all");
  await page.getByLabel("살펴볼 규칙·변수").selectOption("action:give");
  await expect(page.getByRole("region", { name: "규칙 의존성" })).toContainText(
    "to != active_player",
  );
  await page.getByRole("button", { name: /규칙 작성 위치/ }).click();
  await expect(page.getByLabel("YAML 소스")).toBeFocused();
  await expect(
    page.getByRole("button", { name: /폼에서 .*열기/ }),
  ).toBeVisible();
  await button(page, "행동열 다시 재생").click();
  await expect(result.getByText("규칙에서 반례 재생 확인")).toBeVisible();
  async function exported(name: string, file: string) {
    const event = page.waitForEvent("download");
    await button(page, name).click();
    const path = info.outputPath(file);
    await (await event).saveAs(path);
    return readFile(path, "utf8");
  }
  const e = JSON.parse(
    await exported("공통 결과 JSON 내보내기", "packet.json"),
  );
  expect(validate(e), ajv.errorsText(validate.errors)).toBe(true);
  expect(e.finding_details[0].violation_step).toBe(1);
  expect(
    e.finding_details[0].reference_steps[0].execution.effects[0],
  ).toMatchObject({ fired: true, assignment: ["n", 1] });
  expect(e.candidate.revision_id).toBe(p.head_id);
  expect(e.candidate.source_sha256).toBe(defect.candidate.source_sha256);
  expect(e.reference.source_sha256).toBe(defect.reference.source_sha256);
  expect(
    e.finding_details[0].candidate_steps[0].execution.effects[0],
  ).toMatchObject({ fired: true, assignment: ["n", 2] });
  expect(e.finding_details[0].candidate_steps[0]).not.toHaveProperty("targets");
  const md = await exported("Markdown 보고서 내보내기", "analysis.md");
  for (const text of [
    e.analysis.candidate_hash,
    "give.effects.0",
    "종점 차이를 해소한 규칙",
    "state.n",
    "0 → 2",
    "0 → 1",
  ])
    expect(md).toContain(text);
  expect(md).not.toContain("recipient =");
  await page.getByLabel("그래프 범위").selectOption("related");
  await page
    .getByLabel("선택한 노드의 인접 규칙 그래프")
    .scrollIntoViewIfNeeded();
  await page.screenshot({ path: info.outputPath("graph.png") });
  await page.getByLabel("재생할 단계").scrollIntoViewIfNeeded();
  await page.screenshot({ path: info.outputPath("replay.png") });
  await button(page, "이전 단계").click();
  await expect(page.getByLabel("재생할 단계")).toHaveValue("0");
  await button(page, "처음부터 재생").click();
  await expect(page.getByLabel("재생할 단계")).toHaveValue("1");
  await page.route("**/semantic/replay", (route) => {
    const data = route.request().postDataJSON();
    data.receipt.sha256 = "0".repeat(64);
    return route.continue({ postData: JSON.stringify(data) });
  });
  await button(page, "행동열 다시 재생").click();
  await expect(result.getByRole("alert")).toHaveText(
    "현재 규칙에서 반례 기록과 다른 결과가 나왔습니다.",
  );
  await expect(result.getByText("규칙에서 반례 재생 확인")).toHaveCount(0);
  expect(errors).toEqual([]);
  const editor = page.getByLabel("YAML 소스");
  await editor.fill("# 편집본\n" + defect.input.source);
  await expect(result).toHaveCount(0);
  await button(page, "현재 규칙 검사").click();
  await expect(result).toBeVisible();
  await expect(button(page, "수별 실행 근거 불러오기")).toHaveCount(0);
  const draft = JSON.parse(
    await exported("공통 결과 JSON 내보내기", "draft.json"),
  );
  expect(draft.candidate).not.toHaveProperty("revision_id");
  expect(draft.candidate.source_sha256).not.toBe(e.candidate.source_sha256);
});
for (const [name, fixture, text] of [
  ["교착", deadlock, "선택 2개"],
  ["순환", cycle, "진입 1수, 순환 한 바퀴 2수"],
  ["도달 불가", unreachable, "도달 상태 2개"],
] as const) {
  test(name + "의 실제 그래프 근거와 재생", async ({ page }) => {
    await open(page, fixture.input.source);
    if (fixture.input.contract.mode === "intent") {
      await page.getByLabel("검증에 사용할 근거").selectOption("intent");
      await button(page, "설계 의도 YAML 편집").click();
      await page.getByLabel("독립 설계 의도 YAML").fill(
        JSON.stringify({
          properties:
            "properties" in fixture.input.contract
              ? fixture.input.contract.properties
              : [],
        }),
      );
      await button(page, "의도 검증 및 반영").click();
    }
    await button(page, "현재 규칙 검사").click();
    const region = page.getByRole("region", { name: "분석 결과" });
    await expect(region).toContainText(text);
    await button(page, "행동열 다시 재생").click();
    await expect(region).toContainText("규칙에서 반례 재생 확인");
    if (name === "순환") {
      await page.getByLabel("재생할 단계").selectOption("2");
      await expect(
        region.getByRole("heading", { name: "2수 · 순환 구간" }),
      ).toBeVisible();
    }
    if (name === "도달 불가") {
      await expect(button(page, "다음 단계")).toBeDisabled();
      await expect(region).not.toContainText("최초 위반 관측");
    }
  });
}
test("완결 검사와 깊이 제한의 미발견 판정을 구분한다", async ({ page }) => {
  await open(page, normal.input.source);
  await button(page, "현재 규칙 검사").click();
  const region = page.getByRole("region", { name: "분석 결과" });
  await expect(region).toContainText("도달 가능한 전체 범위에서 조건 충족");
  await expect(region.getByRole("article")).toHaveCount(0);
  await page.getByLabel("최대 행동 수").fill("0");
  await button(page, "현재 규칙 검사").click();
  await expect(region).toContainText("제한된 범위에서 미발견");
  await expect(region).toContainText("전체 탐색 전에 중단됨");
});
