import { test, expect } from "@playwright/test";

test("버림 원인과 대상을 이름으로 고르고 원래 enum 값으로 저장·실행한다", async ({
  page,
}) => {
  const source = `schema_version: 1
id: named-card-event
actors: [p1]
state: {eliminated: {type: bool, initial: false}}
reward: {min: 0, max: 1, initial: 0}
contribution: {plays: {min: 0, max: 1, initial: 0}}
actions:
  - id: discard
    params:
      cause: {type: enum, values: [specified, other], initial: specified, labels: {specified: EmberSeal}}
      card: {type: enum, values: [specified, other], initial: specified, labels: {specified: IvyBell}}
      forced: {type: bool, initial: false}
    effects:
      - {set: eliminated, value: "forced and cause == 'specified' and card == 'specified'"}
normal_actions: [discard]
`;

  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("버림 사건의 원문 역할");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await page.getByLabel("YAML 소스").fill(source);
  await page.getByRole("button", { name: "폼", exact: true }).click();
  await page.getByRole("button", { name: "행동·효과", exact: true }).click();
  await page.getByText("cause 표시 이름", { exact: true }).click();
  const causeLabel = page.getByLabel("cause · specified 표시 이름", {
    exact: true,
  });
  await expect(causeLabel).toHaveValue("EmberSeal");
  await causeLabel.fill("SilverSeal");
  await page.getByRole("button", { name: "폼 반영", exact: true }).click();

  await page.getByRole("button", { name: "시나리오 추가" }).click();
  await page.getByLabel("시나리오 목적").fill("다른 원인의 버림을 구분한다.");
  await page.getByRole("button", { name: "단계 추가" }).click();
  const cause = page.getByLabel("1단계 cause", { exact: true });
  const card = page.getByLabel("1단계 card", { exact: true });
  await expect(cause.locator('option[value="specified"]')).toHaveText(
    "SilverSeal",
  );
  await expect(card.locator('option[value="specified"]')).toHaveText("IvyBell");
  await cause.selectOption({ label: "other" });
  await card.selectOption({ label: "IvyBell" });
  await page.getByLabel("1단계 forced", { exact: true }).selectOption("true");
  const saved = page.waitForResponse(
    (r) => r.request().method() === "POST" && /\/revisions$/.test(r.url()),
  );
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  const revision = await (await saved).json();
  expect(revision.ast.actions[0].params.cause.labels.specified).toBe(
    "SilverSeal",
  );
  expect(revision.goldens[0].actions[0].params).toEqual({
    cause: "other",
    card: "specified",
    forced: true,
  });

  await page.getByRole("button", { name: "Simulator", exact: true }).click();
  await expect(
    page.getByText("실행된 행동이 없습니다", { exact: true }),
  ).toBeVisible();
  const dispatch = page.getByLabel("cause", { exact: true });
  await expect(dispatch.locator('option[value="specified"]')).toHaveText(
    "SilverSeal",
  );
  await dispatch.selectOption({ label: "SilverSeal" });
  await page
    .getByLabel("card", { exact: true })
    .selectOption({ label: "IvyBell" });
  await page.getByLabel("forced", { exact: true }).selectOption("true");
  const simulated = page.waitForResponse(
    (r) => r.request().method() === "POST" && /\/simulate$/.test(r.url()),
  );
  await page.getByRole("button", { name: "한 단계 실행", exact: true }).click();
  const response = await simulated;
  expect(response.ok()).toBe(true);
  const trace = await response.json();
  expect(trace.steps).toHaveLength(1);
  expect(trace.steps[0]).toMatchObject({
    allowed: true,
    move: { actor: "p1", action: "discard" },
  });
  expect(trace.final.p1.state.eliminated).toBe(true);
  expect(trace.steps[0].move.params).toEqual({
    cause: "specified",
    card: "specified",
    forced: true,
  });
});
