import { expect, test } from "@playwright/test";

test("차례·라운드 틀을 되돌리고 복구한 뒤 두 라운드의 모든 넘기기와 종료를 재생한다", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("두 라운드");
  await button("만들기").click();
  await page.getByLabel("참여자 ID (쉼표 구분)").fill("A, B");
  await button("턴·라운드").click();
  await page.getByLabel("시작 플레이어").selectOption("B");
  await page.getByLabel("차례당 행동 수").fill("1");
  await page.getByLabel("마지막 라운드").fill("2");
  await page
    .getByRole("checkbox", { name: "participate", exact: true })
    .check();
  await button("차례·라운드 규칙 생성").click();
  await expect(button("차례·라운드 규칙 생성")).toBeDisabled();
  await button("실행 취소").click();
  await expect(button("차례·라운드 규칙 생성")).toBeEnabled();
  await button("다시 실행").click();
  await expect(button("차례·라운드 규칙 생성")).toBeDisabled();
  const pending = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.request().method() === "POST" &&
      r.ok(),
  );
  await button("버전 저장").click();
  const revision = await (await pending).json();
  const choice = [
    ["A", "participate", false],
    ["B", "participate", true],
    ["B", "participate", false],
    ["A", "pass_1", false],
    ["B", "pass_2", true],
    ["A", "participate", true],
    ["A", "pass_1", true],
    ["B", "participate", true],
    ["B", "pass_2", true],
    ["A", "participate", true],
    ["A", "pass_1", true],
    ["B", "participate", false],
    ["A", "pass_1", false],
  ] as const;
  const response = await page.request.post("/api/v1/simulate", {
    data: {
      revision_id: revision.id,
      moves: choice.map(([actor, action]) => ({ actor, action })),
    },
  });
  expect(response.ok()).toBeTruthy();
  const result = await response.json();
  expect(result.steps.map((s: { allowed: boolean }) => s.allowed)).toEqual(
    choice.map((x) => x[2]),
  );
  expect(
    result.steps.slice(-2).map((s: { reason: string }) => s.reason),
  ).toEqual(["TERMINAL", "TERMINAL"]);
  for (const a of ["A", "B"]) {
    expect(result.initial[a].state).toMatchObject({
      turn_player: "B",
      turn_actions_left: 1,
      round_number: 1,
    });
    expect(result.final[a].state).toMatchObject({
      turn_player: "B",
      turn_actions_left: 1,
      round_number: 3,
    });
  }
});
