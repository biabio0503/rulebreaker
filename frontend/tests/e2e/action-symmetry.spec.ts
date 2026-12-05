import { expect, test } from "@playwright/test";

test("입력 규칙만으로 유사 행동의 허용 차이를 찾아 다시 재생한다", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const rules = {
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
  };
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("대칭성 검증");
  await button("만들기").click();
  await button("YAML").click();
  await page.getByLabel("YAML 소스").fill(JSON.stringify(rules, null, 2));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  const option = page.getByLabel("유사 행동의 가드·효과 차이 검사");
  await expect(option).not.toBeChecked();
  await option.check();
  await button("현재 규칙 검사").click();
  await expect(
    page.getByText("잠재적 위험", { exact: true }).first(),
  ).toBeVisible();
  await page.getByText("행동 대칭성 · 추정 속성 1개").click();
  await expect(page.getByText(/모든 추정 속성의 실행 차이 확인/)).toBeVisible();
  await button("행동열 다시 재생").click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
});
