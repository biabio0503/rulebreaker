import { stoneRules } from "./stone-rules";
import { expect, test } from "@playwright/test";

test("규칙 판본의 차이를 재현하고 수동 편집 후 다시 검사한다", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("판본 확인");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  const editor = page.getByLabel("YAML 소스");
  const reference = stoneRules;
  expect(reference).toContain("pile_1 - 3");
  await editor.fill(reference.replace("pile_1 - 3", "pile_1 - 2"));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("reference");
  await page.getByLabel("비교할 판본의 YAML").fill(reference);
  const check = page.getByRole("button", { name: "현재 규칙 검사" });
  await check.click();
  await expect(
    page.getByText("설계 의도 확인 필요", { exact: true }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "보호 조건으로 수정 탐색" }),
  ).toHaveCount(0);
  await page.getByLabel("일치 필수 항목").fill("*");
  await check.click();
  await expect(
    page.getByText("확정 결함", { exact: true }).first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "행동열 다시 재생" }).first().click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
  await editor.fill(reference);
  await check.click();
  await expect(
    page.getByText("도달 가능한 전체 범위에서 조건 충족"),
  ).toBeVisible();
  await expect(
    page.getByText("검증 범위 · 도달 가능한 상태 전체를 검사함"),
  ).toBeVisible();
  await page.getByRole("button", { name: "버전 저장" }).click();
  await expect(page.getByRole("button", { name: "버전 저장" })).toBeDisabled();
});
