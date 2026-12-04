import { test, expect } from "@playwright/test";
import { captureEvidence } from "./evidence";

test("사용자가 초과 이동 규칙을 선택한 뒤에만 해당 해석을 편집할 수 있다", async ({
  page,
}, info) => {
  await page.goto("/");
  const icon = await page.locator('link[rel="icon"]').getAttribute("href");
  expect(icon).toBeTruthy();
  const iconResponse = await page.request.get(new URL(icon!, page.url()).href);
  expect(iconResponse.ok()).toBe(true);
  expect(iconResponse.headers()["content-type"]).toContain("image/svg+xml");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("경계 선택 검증");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "자연어 초안", exact: true }).click();
  const raw =
    "말은 0번 칸에서 출발한다. 3번 칸이 도착점이다. 한 번에 2칸 전진한다. 도착점에 도달하면 게임이 끝난다.";
  const original = page.getByLabel("규칙 문장");
  await original.fill(raw);
  await page.getByRole("button", { name: "초안 생성" }).click();
  await expect(
    page.getByText("말이 도착점을 넘는 수를 선택하면 어떻게 되나요?"),
  ).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(0);
  const answer = "도착점을 넘어가면 도착점에 멈춘다.";
  await page
    .getByRole("button", { name: answer, exact: true })
    .scrollIntoViewIfNeeded();
  await captureEvidence(page, info, 21, "track-clarification");
  await page.getByRole("button", { name: answer, exact: true }).click();
  await expect(original).toHaveValue(raw + "\n" + answer);
  await page.getByRole("button", { name: "초안 생성" }).click();
  await page.getByRole("radio").check();
  await page
    .getByRole("button", { name: "선택한 초안을 편집기에 반영" })
    .click();
  await expect(page.getByLabel("YAML 소스")).toHaveValue(/advance_2_stop/);
});

test("자연어로 시작한 국면의 기준 행동과 변경된 규칙을 재생한다", async ({
  page,
}, info) => {
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("돌 가져가기 검증");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "자연어 초안", exact: true }).click();
  await page
    .getByLabel("규칙 문장")
    .fill(
      "공용 창고에는 돌 7개가 있다. 한 번에 돌을 1개 또는 3개 가져간다. 남은 돌보다 많이 가져갈 수 없다. 마지막 돌을 가져가면 게임이 끝난다.",
    );
  await page.getByRole("button", { name: "초안 생성" }).click();
  await page.getByRole("radio").first().check();
  await page
    .getByRole("button", { name: "선택한 초안을 편집기에 반영" })
    .click();
  const editor = page.getByLabel("YAML 소스");
  const reference = await editor.inputValue();
  expect(reference).toContain("pile_1 - 3");
  await editor.fill(reference.replace("pile_1 - 3", "pile_1 - 2"));
  await page.getByText("보드게임 의미 검증", { exact: true }).click();
  await page.getByLabel("분석 모드").selectOption("reference");
  await page.getByLabel("정상 기준 YAML").fill(reference);
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(page.getByText("확인된 차이", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "반례 재생", exact: true })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "상태 변화", exact: true }).first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "수정 후보 찾기" }).click();
  await expect(page.getByText(/사용자 보호 시나리오 미제공/)).toBeVisible();
  await page
    .getByRole("button", { name: "편집기에 수정 적용" })
    .first()
    .scrollIntoViewIfNeeded();
  await captureEvidence(page, info, 18, "board-repair");
  await page
    .getByRole("button", { name: "편집기에 수정 적용" })
    .first()
    .click();
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(
    page.getByText("도달 가능한 전체 상태에서 일치", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "버전 저장" }).click();
  await expect(page.getByRole("button", { name: "버전 저장" })).toBeDisabled();
  await page.getByText("보드게임 의미 검증", { exact: true }).click();
  await page.getByLabel("분석 모드").selectOption("finish");
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(
    page.getByText("모든 도달 국면에서 종료 경로 확인"),
  ).toBeVisible();
  await page.getByLabel("분석 모드").selectOption("intent");
  await page.getByLabel("조건 종류").selectOption("response");
  await page.getByLabel("응답 기한 (허용된 수)").fill("1");
  await page.getByLabel("기대 조건").fill("pile_1 == 0");
  await page.getByRole("button", { name: "보드게임 분석 실행" }).click();
  await expect(page.getByText("확인된 차이", { exact: true })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /기한 내 응답/ }),
  ).toBeVisible();
  const observed = page.getByRole("table", { name: "위반 시 관측값" });
  await expect(
    observed.getByRole("row", { name: "경과한 수 1" }),
  ).toBeVisible();
  await expect(
    observed.getByRole("row", { name: "응답 기한 1" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
