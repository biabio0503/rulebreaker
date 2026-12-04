import { captureEvidence } from "./evidence";
import { test, expect } from "@playwright/test";

test("오프라인 초안의 두 해석을 비교하고 선택한 뒤에만 저장한다", async ({
  page,
  request,
}, info) => {
  const hosts = new Set<string>();
  const errors: string[] = [];
  page.on("request", (r) => hosts.add(new URL(r.url()).hostname));
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto("/");
  await page.getByRole("button", { name: "동아리 출석 열기" }).click();
  await page.getByRole("button", { name: "자연어 초안", exact: true }).click();
  const key = await page.getByLabel("활성 프로젝트").inputValue();
  const getHead = async () =>
    (await (await request.get("/api/v1/projects/" + key)).json()).head_id;
  const initial = await getHead();
  await page
    .getByLabel("규칙 문장")
    .fill("출석할 때마다 10점, 첫 출석에 보너스 20점");
  await page.getByRole("button", { name: "초안 생성" }).click();
  await expect(page.getByRole("radio")).toHaveCount(2);
  await expect(
    page.getByRole("button", { name: "선택한 초안을 편집기에 반영" }),
  ).toBeDisabled();
  await page.getByRole("button", { name: "두 해석 비교" }).click();
  await expect(page.getByText("첫 차이 · 5단계")).toBeVisible();
  await expect(page.getByText("member · 보상 60점")).toBeVisible();
  await expect(page.getByText("member · 보상 40점")).toBeVisible();
  await captureEvidence(page, info, 10, "interpretations");
  await page.getByLabel("해석 비교 경로").selectOption("regular");
  await page.getByRole("button", { name: "두 해석 비교" }).click();
  await expect(page.getByText("경로 일치", { exact: true })).toBeVisible();
  await page.getByRole("radio", { name: /평생 최초/ }).check();
  await page.getByText("원문 매핑과 후보 YAML").click();
  await expect(page.locator(".mapping").first()).toBeVisible();
  await page
    .getByRole("button", { name: "선택한 초안을 편집기에 반영" })
    .click();
  await expect(page.getByLabel("YAML 소스")).toHaveValue(
    /not lifetime_attended/,
  );
  expect(await getHead()).toBe(initial);
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  await expect.poll(getHead).not.toBe(initial);
  await page.getByRole("button", { name: "자연어 초안", exact: true }).click();
  await page.getByLabel("규칙 문장").fill("지원하지 않는 가상 문장");
  await page.getByRole("button", { name: "초안 생성" }).click();
  await expect(
    page.getByText(/지원 문형|지원하는|지원하지|지원되지|자유 문장/).first(),
  ).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(0);
  await page.getByRole("button", { name: "수동 편집으로 돌아가기" }).click();
  await expect(page.getByLabel("YAML 소스")).toBeVisible();
  await page.getByRole("button", { name: "자연어 초안", exact: true }).click();
  await expect(page.getByLabel("규칙 문장")).toHaveValue(
    "지원하지 않는 가상 문장",
  );
  expect([...hosts]).toEqual(["127.0.0.1"]);
  expect(errors).toEqual([]);
});
