import { captureEvidence } from "./evidence";
import { expect, test } from "@playwright/test";

test("실제 출석 시뮬레이션과 탐색, 재생, 귀속을 대조한다", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (e) => {
    if (e.type() === "error") errors.push(e.text());
  });
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  await page.getByRole("button", { name: "Simulator", exact: true }).click();
  await page.getByLabel("실행 시나리오 불러오기").selectOption("regular");
  await page.getByRole("button", { name: "전체 실행", exact: true }).click();
  await expect(
    page.getByLabel("컨텍스트 검사기").getByText("50점", { exact: true }),
  ).toBeVisible();
  await captureEvidence(page, info, 11, "simulator");
  await page.getByRole("button", { name: "초기화", exact: true }).click();
  await page.getByLabel("실행할 행동").selectOption("attend");
  await page.getByRole("button", { name: "한 단계 실행" }).click();
  await expect(page.getByText("거부", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("cell", { name: "+40", exact: true }),
  ).toBeVisible();
  await captureEvidence(page, info, 11, "hunter");
  await page.getByRole("button", { name: "1번 경로 재현" }).click();
  await expect(page.getByRole("heading", { name: "Rule Blame" })).toBeVisible();
  await page.getByRole("button", { name: "최소 재현", exact: true }).click();
  await expect(page.getByText("단일 삭제 최소", { exact: true })).toBeVisible();
  await captureEvidence(page, info, 11, "replay");
  await page
    .getByRole("button", { name: /^L[0-9]+$/ })
    .first()
    .click();
  await expect(page.getByLabel("YAML 소스")).toBeFocused();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByLabel("상태 한도").fill("1");
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("main").getByText("PARTIAL", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("예산 한도로 일부 경로만 조사했습니다."),
  ).toBeVisible();
  expect(errors).toEqual([]);
});

test("긴 유한 모델 탐색을 실제 작업 프로세스에서 취소한다", async ({
  page,
  request,
}) => {
  const source = JSON.stringify({
    schema_version: 1,
    id: "cancel-budget",
    actors: ["member"],
    state: { choice: { type: "int", min: 0, max: 2000, initial: 0 } },
    reward: { min: 0, max: 1000, initial: 0 },
    contribution: { work: { min: 0, max: 10, initial: 0 } },
    actions: [
      {
        id: "choose",
        params: { value: { type: "int", min: 0, max: 2000, initial: 0 } },
        effects: [{ set: "choice", value: "value" }, { add_reward: 1 }],
      },
    ],
    normal_actions: ["choose"],
  });
  const created = await request.post("/api/v1/projects", {
    data: { name: "취소 검증", source },
  });
  expect(created.status()).toBe(201);
  const project = await created.json();
  await page.goto("/#/" + project.id + "/hunter");
  await page.getByLabel("최대 깊이").fill("16");
  await page.getByLabel("시간 한도 (초)").fill("30");
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await page.getByRole("button", { name: "탐색 취소" }).click();
  await expect(
    page.getByRole("main").getByText("CANCELLED", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText("탐색이 취소되었습니다")).toBeVisible();
});
