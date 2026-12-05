import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { parse } from "yaml";
import type { Revision, Schemas } from "../../src/api/client";
import { button, save } from "./authoring-controls";

async function newProject(page: Page) {
  await page.goto("/");
  await button(page, "새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("구성 요소 입력 확인");
  await button(page, "만들기").click();
  await button(page, "기본").click();
}

const component = (page: Page, number: number) =>
  page.getByRole("textbox", { name: "구성 요소 " + number, exact: true });
const yaml = (page: Page) =>
  page.getByRole("textbox", { name: "YAML 소스", exact: true });
const run = (page: Page) => button(page, "분석 실행");

async function analyze(page: Page): Promise<Schemas["AnalysisPacket"]> {
  const received = page.waitForResponse(
    (reply) =>
      reply.url().includes("/semantic/result?") &&
      reply.request().method() === "POST",
  );
  await run(page).click();
  const reply = await received;
  expect(reply.ok()).toBe(true);
  return reply.json();
}

test("빈 구성 요소에 포커스를 보내고 한글 조합을 완료한 원문으로 내보내기·저장·분석한다", async ({
  page,
}, info) => {
  await newProject(page);
  await button(page, "구성 요소 추가").click();
  const input = component(page, 1);
  await expect(input).toBeFocused();
  await expect(input).toHaveValue("");
  await expect(page.getByRole("alert")).toHaveCount(0);
  const evidence = process.env.RULEBREAK_PHASE16_SCREENS;
  if (evidence && info.project.name === "desktop-1440")
    await page.screenshot({
      path: resolve(evidence, "component-add-after.png"),
    });

  // Chromium's IME protocol drives trusted composition/input events in the focused field.
  const ime = await page.context().newCDPSession(page);
  await ime.send("Input.imeSetComposition", {
    text: "ㅁ",
    selectionStart: 1,
    selectionEnd: 1,
  });
  await expect(input).toHaveValue("ㅁ");
  await ime.send("Input.dispatchKeyEvent", {
    type: "rawKeyDown",
    key: "Enter",
    code: "Enter",
    windowsVirtualKeyCode: 229,
  });
  await ime.send("Input.dispatchKeyEvent", {
    type: "keyUp",
    key: "Enter",
    code: "Enter",
    windowsVirtualKeyCode: 229,
  });
  await expect(input).toBeFocused();
  await expect(button(page, "YAML 내보내기")).toBeDisabled();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await ime.send("Input.imeSetComposition", {
    text: "말",
    selectionStart: 1,
    selectionEnd: 1,
  });
  await ime.send("Input.insertText", { text: "말" });
  await ime.detach();
  await expect(input).toHaveValue("말");
  await button(page, "YAML").click();
  const raw = await yaml(page).inputValue();
  expect(parse(raw).game.components).toEqual(["말"]);
  const downloaded = page.waitForEvent("download");
  await button(page, "YAML 내보내기").click();
  const exported = info.outputPath("rules.yaml");
  await (await downloaded).saveAs(exported);
  expect(await readFile(exported, "utf8")).toBe(raw);
  const revision: Revision = await save(page);
  expect(revision.source).toBe(raw);
  expect((await analyze(page)).input.source).toBe(raw);
  await page.reload();
  await button(page, "폼").click();
  await button(page, "기본").click();
  await expect(component(page, 1)).toHaveValue("말");
});

test("연속 추가한 선택 항목은 이름이 있는 것만 유지하고 탭 왕복 시 기존 값을 보존한다", async ({
  page,
}) => {
  await newProject(page);
  const add = button(page, "구성 요소 추가");
  await button(page, "YAML").click();
  const before = await yaml(page).inputValue();
  await button(page, "폼").click();
  await add.click();
  await component(page, 1).press("Tab");
  await button(page, "YAML").click();
  expect(await yaml(page).inputValue()).toBe(before);
  await button(page, "폼").click();
  await add.click();
  await component(page, 1).fill("주사위");
  await add.click();
  await expect(component(page, 2)).toBeFocused();
  await add.click();
  await expect(component(page, 2)).toBeFocused();
  await expect(component(page, 3)).toHaveCount(0);
  await component(page, 2).fill("점수판");
  await add.click();
  await expect(component(page, 3)).toBeFocused();
  await button(page, "구성 요소 제거").last().click();
  await expect(component(page, 3)).toHaveCount(0);
  await add.click();
  await expect(component(page, 3)).toBeFocused();
  await button(page, "상태·기여").click();
  await button(page, "기본").click();
  await expect(component(page, 3)).toHaveCount(0);
  await expect(component(page, 1)).toHaveValue("주사위");
  await expect(component(page, 2)).toHaveValue("점수판");
  await button(page, "YAML").click();
  expect(parse(await yaml(page).inputValue()).game.components).toEqual([
    "주사위",
    "점수판",
  ]);
});

test("기존 이름의 빈 편집은 확정할 때 안내하고 이전 판본·분석과 구분한다", async ({
  page,
}) => {
  await newProject(page);
  await button(page, "구성 요소 추가").click();
  const input = component(page, 1);
  await input.fill("기존 말");
  await input.press("Tab");
  const first: Revision = await save(page);
  const previous = await analyze(page);
  expect(previous.input.source).toBe(first.source);
  await input.fill("");
  await expect(page.getByRole("alert")).toHaveCount(0);
  await input.fill("다른 말");
  await expect(page.getByRole("alert")).toHaveCount(0);
  await input.fill("");
  await input.press("Tab");
  const guidance = page.getByText("구성 요소 1의 이름을 입력해 주세요.", {
    exact: true,
  });
  await expect(guidance).toBeVisible();
  await expect(input).toHaveAttribute("aria-invalid", "true");
  const issue = page.getByRole("alert").filter({ has: guidance });
  await issue.getByText("오류 상세", { exact: true }).click();
  await expect(issue).toContainText("game → components → 0");
  await expect(issue).toContainText("String should have at least 1 character");
  await expect(
    page.getByRole("complementary", { name: "분석 검사기" }),
  ).toContainText("이전 입력의 결과");
  await expect(run(page)).toBeDisabled();
  await expect(button(page, "버전 저장")).toBeDisabled();
  await expect(button(page, "YAML 내보내기")).toBeDisabled();
  const stored = await page.request.get("/api/v1/revisions/" + first.id);
  expect((await stored.json()).source).toBe(first.source);
  await input.fill("새 말");
  await input.press("Tab");
  await expect(guidance).toHaveCount(0);
  const updated: Revision = await save(page);
  expect(updated.parent_id).toBe(first.id);
  expect(updated.ast.game?.components).toEqual(["새 말"]);
  expect((await analyze(page)).input.source).toBe(updated.source);
});

test("상태·행동·효과·불변식과 독립 계약의 입력을 실제 분석에 사용한다", async ({
  page,
}) => {
  await newProject(page);
  await page.getByLabel("게임 이름", { exact: true }).fill("준비 확인");
  await button(page, "상태·기여").click();
  await expect(run(page)).toBeEnabled();
  await expect(button(page, "버전 저장")).toBeEnabled();
  await expect(button(page, "YAML 내보내기")).toBeEnabled();
  const stateName = page.getByLabel("상태 이름", { exact: true });
  await stateName.fill("ready");
  await expect(run(page)).toBeDisabled();
  await expect(button(page, "버전 저장")).toBeDisabled();
  await expect(button(page, "YAML 내보내기")).toBeDisabled();
  // Cancel navigation and keep the uncommitted name in its original field.
  page.once("dialog", (dialog) => dialog.dismiss());
  await button(page, "행동·효과").click();
  await expect(stateName).toHaveValue("ready");
  page.once("dialog", (dialog) => dialog.dismiss());
  await button(page, "YAML").click();
  await expect(stateName).toHaveValue("ready");
  await button(page, "상태 추가").click();
  await button(page, "행동·효과").click();
  await page.getByLabel("행동 이름", { exact: true }).fill("mark");
  await button(page, "행동 추가").click();
  await button(page, "효과 추가").click();
  await button(page, "제약").click();
  await button(page, "불변식 추가").click();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await button(page, "YAML").click();
  const source = await yaml(page).inputValue();
  const model = parse(source);
  expect(model.state.ready.type).toBe("bool");
  expect(model.actions).toContainEqual(
    expect.objectContaining({ id: "mark", effects: [expect.any(Object)] }),
  );
  expect(model.invariants).toEqual([true]);
  await button(page, "설계 계약").click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  await expect(run(page)).toBeDisabled();
  await page.getByLabel("근거 문장").fill("초기 상태는 준비 전이다.");
  await page.getByLabel("성립해야 할 식", { exact: true }).fill("not ready");
  const result = await analyze(page);
  expect(result.input.source).toBe(source);
  expect(result.input.contract.properties).toContainEqual(
    expect.objectContaining({
      source: "초기 상태는 준비 전이다.",
      expect: "not ready",
    }),
  );
});

test("새 검증 조건은 작성 안내를 표시하고 명시적 검증에서 필수 값을 알린다", async ({
  page,
}) => {
  await newProject(page);
  await button(page, "검증 조건").click();
  await button(page, "검증 조건 추가").click();
  await expect(
    page.getByRole("status").filter({ hasText: "새 검증 조건의 근거 문장" }),
  ).toBeVisible();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await expect(button(page, "YAML 내보내기")).toBeDisabled();
  await button(page, "폼 반영").click();
  await expect(page.getByText("규칙 검증을 완료할 수 없습니다.")).toBeVisible();
  await expect(page.getByRole("alert")).toContainText("근거 문장");
  await page.getByLabel("근거 문장", { exact: true }).fill("규칙 검증 근거");
  await page.getByLabel("성립해야 할 식", { exact: true }).fill("true");
  await expect(button(page, "YAML 내보내기")).toBeEnabled();
  await expect(page.getByRole("alert")).toHaveCount(0);
});
