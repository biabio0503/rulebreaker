import { expect, test, type Page } from "@playwright/test";
import { captureEvidence } from "./evidence";

async function searchClub(page: Page) {
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("cell", { name: "+40", exact: true }),
  ).toBeVisible();
}
test("그래프 원본을 수동 편집하고 버전을 비교한 후 원본을 복원한다", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (e) => {
    if (e.type() === "error") errors.push(e.text());
  });
  await searchClub(page);
  await page.getByRole("button", { name: "Rule Graph", exact: true }).click();
  await page.getByLabel("규칙 노드").selectOption("attend.effects.1");
  await page.getByLabel("강조할 경로").selectOption("alternative");
  await expect(
    page
      .getByLabel("컨텍스트 검사기")
      .getByText("경로에서 실행됨", { exact: true }),
  ).toBeVisible();
  await page.getByLabel("간선 유형").selectOption("read");
  // The club bonus checks attendance and adds to the actor's previous reward.
  for (const source of ["state:attended_in_membership", "reward"]) {
    await expect(
      page.getByRole("button", {
        name: `읽기 ${source} → attend.effects.1`,
        exact: true,
      }),
    ).toBeVisible();
  }
  await expect(page.getByText("2개 관계", { exact: true })).toBeVisible();
  await page.getByLabel("간선 유형").selectOption("all");
  await captureEvidence(page, info, 12, "graph");
  await page.getByRole("button", { name: "원본 위치 열기" }).click();
  await expect(page.getByLabel("YAML 소스")).toBeFocused();
  const editor = page.getByLabel("YAML 소스");
  const original = await editor.inputValue();
  await editor.fill(original.replace("id: club-attendance", "id: club-edited"));
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.ok() &&
      r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "버전 저장" }).click();
  expect((await (await saved).json()).source).toContain("club-edited");
  await page
    .getByRole("button", { name: "Version History", exact: true })
    .click();
  await page.getByLabel("비교할 버전").selectOption({ index: 1 });
  await expect(
    page.getByRole("heading", { name: "변경된 규칙" }),
  ).toBeVisible();
  await expect(
    page
      .getByLabel("컨텍스트 검사기")
      .locator("code.provenance-value")
      .filter({ hasText: "club-attendance" }),
  ).toBeVisible();
  await captureEvidence(page, info, 12, "history");
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "선택한 버전 복원" }).click();
  await expect(page.getByRole("option", { name: /v3 / })).toHaveCount(1);
  await page.reload();
  await expect(page.getByRole("option", { name: /v3 / })).toHaveCount(1);
  expect(errors).toEqual([]);
});

test("다른 편집 창에서 버전이 바뀌면 기존 편집의 저장을 거절하고 작성한 YAML을 유지한다", async ({
  page,
  request,
}) => {
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  const editor = page.getByLabel("YAML 소스");
  await expect(editor).toHaveValue(/club-attendance/);
  const project = await page.getByLabel("활성 프로젝트").inputValue();
  const current = async () =>
    (await (await request.get(`/api/v1/projects/${project}`)).json()).head_id;
  const base = await current();
  const edit = (await editor.inputValue()).replace(
    "id: club-attendance",
    "id: attendance-edited",
  );
  await editor.fill(edit);
  const restored = await request.post(`/api/v1/revisions/${base}/restore`, {
    data: { parent_id: base },
  });
  expect(restored.status()).toBe(201);
  const head = (await restored.json()).id;
  const conflict = page.waitForResponse(
    (r) => r.url().endsWith("/revisions") && r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "버전 저장" }).click();
  expect((await conflict).status()).toBe(409);
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(editor).toHaveValue(edit);
  expect(await current()).toBe(head);
});
