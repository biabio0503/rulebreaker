import { test, expect } from "@playwright/test";
import { captureEvidence } from "./evidence";

test("빈 프로젝트의 매개변수와 실행 시나리오를 저장하고 이전 버전을 복제한다", async ({
  page,
  request,
}, info) => {
  const source = JSON.stringify({
    schema_version: 1,
    id: "service-points",
    actors: ["member"],
    state: { has_work: { type: "bool", initial: false } },
    reward: { min: 0, max: 200, initial: 0 },
    contribution: { visits: { min: 0, max: 20, initial: 0 } },
    actions: [
      {
        id: "work",
        effects: [
          { set: "has_work", value: true },
          { add_reward: 3 },
          { add_contribution: "visits", value: 1 },
        ],
      },
      { id: "bonus", guard: "has_work", effects: [{ add_reward: 2 }] },
    ],
    normal_actions: ["work"],
    context: ["has_work"],
    endpoint: "has_work",
    patch_allowlist: [{ action: "bonus", effect: 0, rewards: [0] }],
  });
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("사용자 정의 활동");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await page.getByLabel("YAML 소스").fill(source);
  await page.getByRole("button", { name: "폼", exact: true }).click();
  await page.getByRole("button", { name: "행동·효과", exact: true }).click();
  await page.getByLabel("매개변수 이름").fill("minutes");
  await page.getByRole("button", { name: "매개변수 추가" }).click();
  await page.getByLabel("minutes 타입").selectOption("int");
  await page.getByRole("button", { name: "폼 반영", exact: true }).click();
  await page.getByRole("button", { name: "시나리오 추가" }).click();
  await page.getByLabel("시나리오 ID", { exact: true }).fill("visit");
  await page
    .getByLabel("시나리오 목적")
    .fill("활동 1회의 점수와 기여를 보존한다.");
  await page.getByRole("button", { name: "단계 추가" }).click();
  await page.getByLabel("1단계 minutes").fill("5");
  await page.getByLabel("기대 보상", { exact: true }).fill("3");
  await page.getByLabel("visits 기대 기여").fill("1");
  await page.getByLabel("has_work 결과 확인").check();
  await page.getByLabel("has_work 기대 상태").selectOption("true");
  await captureEvidence(page, info, 14, "custom-golden");
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  const key = await page.getByLabel("활성 프로젝트").inputValue(),
    get = async (path: string) =>
      await (await request.get("/api/v1" + path)).json();
  await expect
    .poll(async () => (await get("/projects/" + key)).head_id)
    .toBeTruthy();
  const head = (await get("/projects/" + key)).head_id;
  const rev = await get("/revisions/" + head);
  expect(rev.goldens[0]).toMatchObject({
    id: "visit",
    actor: "member",
    expected: {
      reward: 3,
      allowed: [true],
      state: { has_work: true },
      contribution: { visits: 1 },
    },
    actions: [{ action: "work", actor: "member", params: { minutes: 5 } }],
  });
  await page.getByRole("button", { name: "Simulator", exact: true }).click();
  await page.getByLabel("실행 시나리오 불러오기").selectOption("visit");
  await page.getByRole("button", { name: "전체 실행", exact: true }).click();
  await expect(
    page.getByLabel("컨텍스트 검사기").getByText("3점", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByLabel("최대 깊이").fill("2");
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("cell", { name: "+2", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Rule Studio", exact: true }).click();
  await page.getByRole("button", { name: "visit 편집" }).click();
  page.once("dialog", (d) => d.accept());
  await page
    .getByRole("button", { name: "시나리오 제거", exact: true })
    .click();
  await page.getByRole("button", { name: "시나리오 제거 되돌리기" }).click();
  await expect(page.getByRole("button", { name: "visit 편집" })).toBeVisible();
  await page.getByRole("button", { name: "visit 편집" }).click();
  await page
    .getByLabel("시나리오 목적")
    .fill("두 번째 버전에서 기대 결과를 기록한다.");
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  await expect
    .poll(async () => (await get("/projects/" + key)).head_id)
    .not.toBe(head);
  await page.getByRole("button", { name: "Dashboard", exact: true }).click();
  await page.getByText("프로젝트 복제", { exact: true }).click();
  await page.getByLabel("복제할 버전").selectOption(head);
  await page.getByLabel("복제본 이름").fill("과거 버전에서 분기");
  await page.getByRole("button", { name: "선택한 버전 복제" }).click();
  await expect(
    page.getByRole("heading", { name: "Rule Studio", exact: true }),
  ).toBeVisible();
  const copy = await page.getByLabel("활성 프로젝트").inputValue();
  expect(copy).not.toBe(key);
  const clone = await get(
    "/revisions/" + (await get("/projects/" + copy)).head_id,
  );
  expect(clone.provenance.cloned_from).toBe(head);
  expect(clone.goldens).toEqual(rev.goldens);
  expect(clone.sha256).toBe(rev.sha256);
});
