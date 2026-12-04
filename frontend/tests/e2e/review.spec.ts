import { expect, test, type Page } from "@playwright/test";
import { captureEvidence } from "./evidence";

async function searchClub(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByRole("cell", { name: "+40", exact: true }),
  ).toBeVisible();
}
async function generate(page: Page) {
  await page.getByRole("button", { name: "Patch Lab", exact: true }).click();
  await page.getByRole("button", { name: "후보 생성", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "후보 1 선택", exact: true }),
  ).toBeVisible();
}
async function verifyCandidate(page: Page, n: number, verdict: string) {
  await page
    .getByRole("button", { name: `후보 ${n} 선택`, exact: true })
    .click();
  await page.getByRole("button", { name: "선택한 후보 검증" }).click();
  await expect(
    page.getByRole("heading", { name: `검증 결과 · ${verdict}` }),
  ).toBeVisible();
}

test("그래프 원본, 실패 후보, 정상 보존 패치 적용과 원본 복원", async ({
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
  await expect(page.getByText("1개 관계", { exact: true })).toBeVisible();
  await page.getByLabel("간선 유형").selectOption("all");
  await captureEvidence(page, info, 12, "graph");
  await page.getByRole("button", { name: "원본 위치 열기" }).click();
  await expect(page.getByLabel("YAML 소스")).toBeFocused();
  await generate(page);
  await page.getByText("후보 분포 보기").click();
  await expect(
    page.getByRole("group", { name: "잔여 보상 격차와 정상 보상 손실 분포" }),
  ).toBeVisible();
  await page.getByText("후보 분포 보기").click();
  await captureEvidence(page, info, 12, "patch");
  await verifyCandidate(page, 2, "FAIL");
  await expect(
    page.getByRole("button", { name: "검증한 패치 적용" }),
  ).toBeDisabled();
  await page.getByRole("button", { name: "Patch Lab", exact: true }).click();
  await verifyCandidate(page, 1, "PASS");
  await expect(
    page.getByRole("cell", { name: "격차 해소", exact: true }),
  ).toHaveCount(4);
  await page.getByText(/후보 SHA-256/).click();
  await expect(
    page.getByText("지정한 탐색 범위 안에서 검증을 통과했습니다."),
  ).toBeVisible();
  await page.getByText(/후보 SHA-256/).click();
  await captureEvidence(page, info, 12, "verify");
  page.once("dialog", (d) => d.dismiss());
  await page.getByRole("button", { name: "검증한 패치 적용" }).click();
  await expect(
    page.getByRole("heading", { name: "검증 결과 · PASS" }),
  ).toBeVisible();
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "검증한 패치 적용" }).click();
  await expect(
    page.getByRole("heading", { name: "Version History", exact: true }),
  ).toBeVisible();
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

test("기준 버전이 변경된 뒤 이전 PASS 적용은 충돌로 표시한다", async ({
  page,
  request,
}) => {
  await searchClub(page);
  await generate(page);
  await verifyCandidate(page, 1, "PASS");
  const projectId = new URL(page.url()).hash.split("/")[1];
  const project = await (
    await request.get(`/api/v1/projects/${projectId}`)
  ).json();
  const response = await request.post(
    `/api/v1/revisions/${project.head_id}/restore`,
    { data: { parent_id: project.head_id } },
  );
  expect(response.status()).toBe(201);
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "검증한 패치 적용" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  const after = await (
    await request.get(`/api/v1/projects/${projectId}`)
  ).json();
  expect(after.head_id).toBe((await response.json()).id);
  await page.getByRole("button", { name: "현재 버전 불러오기" }).click();
  await expect(
    page.getByRole("heading", { name: "Version History", exact: true }),
  ).toBeVisible();
});
