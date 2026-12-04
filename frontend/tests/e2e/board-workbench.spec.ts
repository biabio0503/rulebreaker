import { stoneRules } from "./stone-rules";
import { test, expect } from "@playwright/test";

test("YAML로 작성한 국면의 기준 행동과 변경된 규칙을 재생한다", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("돌 가져가기 검증");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  const editor = page.getByLabel("YAML 소스");
  const reference = stoneRules;
  expect(reference).toContain("pile_1 - 3");
  await editor.fill(reference.replace("pile_1 - 3", "pile_1 - 2"));
  await page.getByText("보드게임 의미 검증", { exact: true }).click();
  await page.getByLabel("분석 모드").selectOption("reference");
  await page.getByLabel("정상 기준 YAML").fill(reference);
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(page.getByText("확인된 차이", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "반례 재생", exact: true })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "상태 변화", exact: true }).first(),
  ).toBeVisible();
  await editor.fill(reference);
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(
    page.getByText("도달 가능한 전체 상태에서 일치", { exact: true }),
  ).toBeVisible();
  const saving = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" &&
      response.url().endsWith("/revisions") &&
      response.ok(),
  );
  await page.getByRole("button", { name: "버전 저장" }).click();
  const saved = await (await saving).json();
  expect(saved.source).toBe(await editor.inputValue());
  await expect(page.getByRole("button", { name: "버전 저장" })).toBeDisabled();
  // An acknowledged local save preserves the current editor and its comparison inputs.
  const boardSummary = page.getByText("보드게임 의미 검증", { exact: true });
  if (!(await boardSummary.evaluate((el) => el.closest("details")?.open))) {
    await boardSummary.click();
  }
  await expect(page.getByLabel("분석 모드")).toHaveValue("reference");
  await expect(page.getByLabel("정상 기준 YAML")).toHaveValue(reference);
  await page.getByLabel("분석 모드").selectOption("finish");
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(
    page.getByText("모든 도달 국면에서 종료 경로 확인"),
  ).toBeVisible();
  await page.getByLabel("분석 모드").selectOption("intent");
  await page.getByLabel("조건 종류").selectOption("response");
  await page.getByLabel("응답 기한 (허용된 수)").fill("1");
  await page.getByLabel("기대 조건").fill("pile_1 == 0");
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(page.getByText("확인된 차이", { exact: true })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /기한 내 응답/ }),
  ).toBeVisible();
  const observed = page.getByRole("table", { name: "위반 시 관측값" });
  await expect(
    observed.getByRole("row", { name: "경과한 수 1" }),
  ).toBeVisible();
  await expect(
    observed.getByRole("row", { name: "응답 기한 1" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
