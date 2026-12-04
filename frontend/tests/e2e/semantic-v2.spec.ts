import { stoneRules } from "./stone-rules";
import { expect, test } from "@playwright/test";
import type { Schemas } from "../../src/api/client";

test("필드와 주체 이름이 다른 두 판본의 초기 차이를 재생한다", async ({
  request,
}) => {
  const input = {
    source: stoneRules
      .replaceAll("player", "seat")
      .replaceAll("pile_1", "stones")
      .replace("initial: 7", "initial: 6"),
    reference: stoneRules,
    contract: {
      mode: "reference",
      state_observation_mode: "all",
      bounds: { depth: 0, states: 16, transitions: 100, seconds: 3 },
      alignment: { actors: { player: "seat" }, fields: { pile_1: "stones" } },
    },
  } satisfies Schemas["SemanticInput"];
  const response = await request.post("/api/v1/semantic/result", {
    data: input,
  });
  expect(response.ok()).toBe(true);
  const report: Schemas["AnalysisPacket"] = await response.json();
  const observation = report.analysis.state_observations?.find(
    (row) => row.basis === "initial",
  );
  expect(observation).toMatchObject({
    field: "pile_1",
    candidate_field: "stones",
    actor: "seat",
    reference_actor: "player",
    candidate_after: 6,
    reference_after: 7,
    moves: [],
  });
  const data = {
    ...input,
    candidate_hash: report.analysis.candidate_hash,
    reference_hash: report.analysis.reference_hash,
    observation,
  };
  const replay = (body: typeof data) =>
    request.post("/api/v1/semantic/observation-replay", { data: body });
  expect(await (await replay(data)).json()).toEqual({
    matched: true,
    candidate: [{ before: 6, after: 6, allowed: null }],
    reference: [{ before: 7, after: 7, allowed: null }],
  });
  expect(
    (await replay({ ...data, candidate_hash: "0".repeat(64) })).status(),
  ).toBe(409);
  expect(
    (
      await replay({
        ...data,
        observation: { ...observation!, candidate_field: "missing" },
      })
    ).status(),
  ).toBe(422);
  expect(
    await (
      await replay({
        ...data,
        observation: { ...observation!, candidate_after: 5 },
      })
    ).json(),
  ).toMatchObject({ matched: false });
  const path = (actions: string[], actor: string) =>
    actions.map((action) => ({ actor, action }));
  const valid = ["take_three", "take_one", "take_one", "take_one"];
  const attempt = async (
    actions: string[],
    depth: number,
    changes: Partial<NonNullable<typeof observation>> = {},
  ) =>
    replay({
      ...data,
      contract: {
        ...data.contract,
        bounds: { ...data.contract.bounds, depth },
      },
      observation: {
        ...observation!,
        basis: "effect",
        candidate_before: 1,
        reference_before: 2,
        candidate_after: 0,
        reference_after: 1,
        candidate_allowed: true,
        reference_allowed: true,
        moves: path(actions, "seat"),
        reference_moves: path(actions, "player"),
        ...changes,
      },
    });
  expect(await (await attempt(valid, 4)).json()).toMatchObject({
    matched: true,
  });
  expect((await attempt(valid, 3)).status()).toBe(422);
  expect(
    (
      await attempt(valid, 4, {
        reference_moves: path(
          valid.map(() => "take_one"),
          "player",
        ),
      })
    ).status(),
  ).toBe(422);
  expect(
    (
      await attempt(valid, 4, {
        moves: path(valid, "seat").map((m) => ({
          ...m,
          params: { amount: 2 },
        })),
      })
    ).status(),
  ).toBe(422);
  expect(
    await (await attempt(valid, 4, { context: { pile_1: 6 } })).json(),
  ).toMatchObject({ matched: false });
  expect(
    await (
      await attempt(
        ["take_three", "take_one", "take_one", "take_three", "take_one"],
        5,
      )
    ).json(),
  ).toMatchObject({ matched: false });
  expect(
    await (
      await attempt(Array<string>(7).fill("take_one"), 7, {
        basis: "permission",
        candidate_before: 0,
        reference_before: 1,
        candidate_after: 0,
        reference_after: 0,
        candidate_allowed: false,
      })
    ).json(),
  ).toMatchObject({ matched: false });
});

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
  await expect(page.getByLabel("추가 상태 관찰")).toHaveValue("focused");
  await page.getByLabel("비교할 판본의 YAML").fill(reference);
  const check = page.getByRole("button", { name: "현재 규칙 검사" });
  await check.click();
  const observed = page.getByRole("region", {
    name: "추가로 관찰된 상태 차이",
  });
  await expect(observed).toContainText("pile_1");
  await expect(observed).toContainText("take_three");
  await observed
    .getByRole("button", { name: "두 판본에서 관찰 수순 재생" })
    .click();
  await expect(observed.getByRole("status")).toHaveText(
    "두 판본에서 기록한 수순으로 상태값과 허용·거부 결과를 재현했습니다.",
  );
  await expect(
    observed.getByRole("table", { name: "재생한 두 판본의 상태 변화" }),
  ).toContainText("7 → 5");
  await expect(
    observed.getByRole("table", { name: "재생한 두 판본의 상태 변화" }),
  ).toContainText("7 → 4");
  await expect(
    page.getByText("설계 의도 확인 필요", { exact: true }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "보호 조건으로 수정 탐색" }),
  ).toHaveCount(0);
  await page.getByLabel("일치 필수 항목").fill("*");
  await check.click();
  await expect(observed).toHaveCount(0);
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
