import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { test, expect } from "@playwright/test";

test("오델로 후반 규칙을 입력하고 강제 패스 뒤의 돌 개수 오류를 재현한다", async ({
  page,
}, info) => {
  const root = resolve(info.config.rootDir, "../../../benchmarks");
  const source = readFileSync(
    resolve(root, "mutations/d80a6099ff0bae8c.yaml"),
    "utf8",
  );
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("오델로 후반 규칙 검토");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "자연어 초안", exact: true }).click();
  await page
    .getByLabel("규칙 문장")
    .fill(
      "In Othello, pass when you have no legal placement and your opponent can still play.",
    );
  await page.getByRole("button", { name: "초안 생성" }).click();
  await expect(
    page.getByText(/지원 문형|지원하는|지원하지|지원되지|자유 문장/).first(),
  ).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(0);
  await page.getByRole("button", { name: "수동 편집으로 돌아가기" }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  const editor = page.getByLabel("YAML 소스");
  await editor.fill("state: [");
  await page.getByRole("button", { name: "검증", exact: true }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.getByRole("button", { name: "버전 저장" })).toBeDisabled();
  await editor.fill(source);
  await page.getByRole("button", { name: "검증", exact: true }).click();
  await page.getByRole("button", { name: "폼", exact: true }).click();
  await expect(page.getByLabel("규칙 ID", { exact: true })).toHaveValue(
    "position",
  );
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await page.getByRole("button", { name: "버전 저장" }).click();
  await expect(page.getByRole("button", { name: "버전 저장" })).toBeDisabled();

  await page.getByRole("button", { name: "Simulator", exact: true }).click();
  for (const id of ["white_pass_0", "black_a1_1"]) {
    await page.getByLabel("실행할 행동").selectOption(id);
    await page.getByRole("button", { name: "대기열 추가" }).click();
  }
  await page.getByRole("button", { name: "전체 실행" }).click();
  const turn = page.getByRole("button", { name: /black_a1_1.*허용/ });
  await expect(turn).toBeVisible();
  await turn.click();
  await expect(page.getByRole("heading", { name: "상태 변화" })).toBeVisible();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByLabel("최대 깊이").fill("6");
  await page.getByRole("button", { name: "탐색 시작" }).click();
  await expect(
    page.getByText(/white_pass_0 → black_a1_1/).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "불변식 위반" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  if (process.env.RULEBREAK_BOARD_EVIDENCE === "1") {
    await page.screenshot({
      path: resolve(root, `reports/hunter-${page.viewportSize()?.width}.png`),
    });
  }
  const violation = page.locator("section.panel").filter({
    has: page.getByRole("heading", { name: "불변식 위반", exact: true }),
  });
  await violation.getByRole("button", { name: "상태 변화 재생" }).click();
  for (const [field, delta] of [
    ["black", "30 → 36"],
    ["white", "31 → 27"],
    ["empty", "3 → 2"],
  ] as const) {
    await expect(
      violation
        .locator(".kv")
        .filter({ has: page.getByText(field, { exact: true }) }),
    ).toContainText(delta);
  }
  expect(errors).toEqual([]);
});

test("커넥트 포에서 차례를 잃은 경로를 Hunter 경고에서 직접 재생한다", async ({
  page,
}, info) => {
  const root = resolve(info.config.rootDir, "../../../benchmarks");
  const source = readFileSync(
    resolve(root, "mutations/8f36c02d1cf94f34.yaml"),
    "utf8",
  );
  await page.goto("/");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("커넥트 포 차례");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await page.getByLabel("YAML 소스").fill(source);
  await page.getByRole("button", { name: "버전 저장" }).click();
  await page
    .getByRole("button", { name: "Exploit Hunter", exact: true })
    .click();
  await page.getByLabel("최대 깊이").fill("6");
  await page.getByRole("button", { name: "탐색 시작" }).click();
  const warning = page
    .locator("section")
    .filter({
      has: page.getByRole("heading", { name: "게임 진행 경고", exact: true }),
    })
    .last();
  await expect(warning.getByText("교착 상태", { exact: true })).toBeVisible();
  await expect(warning.getByText("red_g5", { exact: true })).toBeVisible();
  await warning.getByRole("button", { name: "상태 변화 재생" }).click();
  await expect(
    warning.getByRole("button", { name: /red_g5.*허용/ }),
  ).toBeVisible();
  await expect(
    warning
      .locator(".kv")
      .filter({ has: page.getByText("turn", { exact: true }) }),
  ).toContainText("1 → 0");
  await expect(
    warning
      .locator(".kv")
      .filter({ has: page.getByText("g5", { exact: true }) }),
  ).toContainText("0 → 1");
});
