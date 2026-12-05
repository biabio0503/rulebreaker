import { expect, test } from "@playwright/test";

test("계약 제안을 내보내고 명시적으로 채택한 뒤 반례를 검산한다", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const counter = { type: "int", min: 0, max: 3, initial: 0, scope: "shared" };
  const rules = {
    schema_version: 1,
    id: "counter",
    actors: ["P"],
    state: {
      west: counter,
      east: counter,
      marker: { type: "bool", initial: true, scope: "shared" },
    },
    invariants: ["marker"],
    reward: { min: 0, max: 1, initial: 0 },
    contribution: { unit: { min: 0, max: 1, initial: 0 } },
    normal_actions: [],
    actions: [
      ["send", "west", 1],
      ["deliver", "east", 2],
    ].map(([id, field, rate]) => ({
      id,
      guard: `${field} < 2`,
      effects: [{ set: field, value: `${field} + ${rate}` }],
    })),
    obligations: [
      {
        id: "unit_move",
        kind: "transition",
        action: "send",
        expect: "post_west == pre_west + 1",
      },
    ],
  };
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("계약 보강");
  await button("만들기").click();
  await button("YAML").click();
  await page.getByLabel("YAML 소스").fill(JSON.stringify(rules, null, 2));
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByText("계약 보강 제안", { exact: true }).click();
  await page.getByLabel("제안의 잠재 위험도 검사").check();
  await button("현재 계약 검토").click();
  await expect(page.getByText("채택 가능한 제안 1개")).toBeVisible();
  await expect(page.getByText("잠재 위험 · P · 1수 반례")).toBeVisible();
  await expect(page.getByLabel("검증에 사용할 근거")).toHaveValue("rules");
  const exported = page.waitForEvent("download");
  await button("검토 결과 내보내기").click();
  expect((await exported).suggestedFilename()).toBe("contract-review.json");
  await page.getByLabel("채택 이유").fill("두 행동의 단위가 같음");
  await button("deliver 계약 채택").click();
  await expect(page.getByLabel("검증에 사용할 근거")).toHaveValue("intent");
  const response = page.waitForResponse((r) =>
    r.url().includes("/semantic/result?"),
  );
  await button("현재 규칙 검사").click();
  const packet = await (await response).json();
  expect(packet.input.contract.include_rule_checks).toBe(true);
  expect(packet.analysis.coverage).toHaveProperty("invariant_0");
  expect(packet.analysis.witness.certainty).toBe("CONFIRMED");
  expect(packet.analysis.witness.moves[0].action).toBe("deliver");
  await button("행동열 다시 재생").click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
  await button("설계 의도 YAML 편집").click();
  await expect(page.getByLabel("독립 설계 의도 YAML")).toHaveValue(
    /include_rule_checks: true/,
  );
  await button("의도 검증 및 반영").click();
  await page.getByLabel("최대 행동 수").fill("12");
  await expect(button("최근 계약 채택 취소")).toBeDisabled();
  await page.getByLabel("최대 행동 수").fill("24");
  await button("최근 계약 채택 취소").click();
  await expect(page.getByLabel("검증에 사용할 근거")).toHaveValue("rules");
  const restored = page.waitForResponse((r) =>
    r.url().includes("/semantic/result?"),
  );
  await button("현재 규칙 검사").click();
  const original = await (await restored).json();
  expect(original.input.contract.properties).toEqual([]);
  expect(original.analysis.coverage).toHaveProperty("invariant_0");
  expect(original.analysis.findings).toEqual([]);
});
