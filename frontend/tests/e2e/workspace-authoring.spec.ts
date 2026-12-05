import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("작업 공간에서 폼과 원문을 왕복하고 파일 오류와 판본 충돌에서 내 편집을 복구한다", async ({
  page,
  request,
}, info) => {
  const created = await request.post("/api/v1/projects", {
    data: { name: "판본 충돌 및 원문 보존" },
  });
  expect(created.ok()).toBe(true);
  const { id } = await created.json();
  await page.goto("/#/" + id + "/workspace");
  const badge = page.locator(".rb-toolbar .rb-revision");
  await expect(badge).toHaveText("첫 저장 전");
  const source =
    "# 편집기 왕복 검사\n" +
    readFileSync(
      resolve(info.config.rootDir, "../../src/screens/take-example.yaml"),
      "utf8",
    );
  const importer = page.getByLabel("YAML 가져오기", { exact: true });
  await importer.setInputFiles({
    name: "stones.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(source),
  });
  const yaml = page.getByRole("textbox", { name: "YAML 소스", exact: true });
  await expect(yaml).toHaveValue(source);
  const explorer = page.getByRole("complementary", { name: "규칙 탐색기" });
  await explorer.getByRole("button", { name: "take", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "take", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "폼", exact: true }).click();
  await expect(page.getByLabel("행동 ID", { exact: true })).toHaveValue("take");
  await page.getByLabel("행동 설명", { exact: true }).fill("돌을 가져갑니다");
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await expect(yaml).toHaveValue(/돌을 가져갑니다/);
  const draft = await yaml.inputValue();
  expect(draft.startsWith("# 편집기 왕복 검사")).toBe(true);
  await importer.setInputFiles({
    name: "broken.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from("state: ["),
  });
  await expect(
    page.getByRole("region", { name: "가져오기 실패" }),
  ).toBeVisible();
  await expect(yaml).toHaveValue(draft);
  await page.getByRole("button", { name: "닫기", exact: true }).click();
  const save = page.getByRole("button", { name: "버전 저장", exact: true });
  const firstSave = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.request().method() === "POST" &&
      r.ok(),
  );
  await save.click();
  const revision = await (await firstSave).json();
  await expect(badge).toHaveText("판본 " + revision.id.slice(0, 8));
  await expect(badge).toHaveAttribute("title", revision.id);
  await expect(save).toBeDisabled();
  const other = await request.post("/api/v1/projects/" + id + "/revisions", {
    data: {
      parent_id: revision.id,
      source: draft + "\n# 다른 창",
      goldens: [],
    },
  });
  expect(other.ok()).toBe(true);
  const parent = await other.json();
  const local = draft + "\n# 내 창";
  await yaml.fill(local);
  await save.click();
  const conflict = page.getByRole("region", { name: "버전 충돌" });
  await expect(conflict).toBeVisible();
  await expect(yaml).toHaveValue(local);
  await conflict
    .getByText("최신 버전 원문 및 보호 수순", { exact: true })
    .click();
  await expect(conflict.getByText(/# 다른 창/)).toBeVisible();
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.request().method() === "POST" &&
      r.ok(),
  );
  await conflict
    .getByRole("button", { name: "현재 편집본을 최신 버전 다음에 저장" })
    .click();
  const next = await (await saved).json();
  await expect(badge).toHaveAttribute("title", next.id);
  expect(next).toMatchObject({
    source: local,
    parent_id: parent.id,
  });
});

test("YAML 오류를 고친 뒤 현재 원문으로 다시 검증하고 탐색기와 검색을 복구한다", async ({
  page,
  request,
}) => {
  const created = await request.post("/api/v1/projects", {
    data: { name: "원문 오류 복구", example_id: "connect-four-endgame" },
  });
  const { id } = await created.json();
  await page.goto("/#/" + id + "/workspace");
  const yaml = page.getByLabel("YAML 소스", { exact: true });
  const original = await yaml.inputValue();
  const explorer = page.getByRole("complementary", { name: "규칙 탐색기" });
  const first = explorer.locator(".rb-tree-item").first();
  await expect(first).toBeEnabled();
  await yaml.fill("actions: [");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(first).toBeDisabled();
  await expect(
    page.getByRole("button", { name: "폼", exact: true }),
  ).toBeDisabled();
  await expect(yaml).toHaveValue("actions: [");
  await yaml.fill(original);
  await expect(first).toBeEnabled();
  await page.getByRole("button", { name: "원문 검색", exact: true }).click();
  await page.getByLabel("원문 검색어").fill("schema_version");
  await page.getByRole("button", { name: "다음 일치 항목" }).click();
  expect(
    await yaml.evaluate((el: HTMLTextAreaElement) =>
      el.value.slice(el.selectionStart, el.selectionEnd),
    ),
  ).toBe("schema_version");
});

test("가져온 파일 검증이 늦어져도 중간에 편집한 원문을 유지한다", async ({
  page,
  request,
}) => {
  const created = await request.post("/api/v1/projects", {
    data: { name: "가져오기 경쟁", example_id: "club-attendance" },
  });
  const { id } = await created.json();
  await page.goto("/#/" + id + "/workspace");
  const yaml = page.getByLabel("YAML 소스", { exact: true });
  const original = await yaml.inputValue();
  const upload = original + "\n# delayed-import";
  const edited = original + "\n# 입력 계속";
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  let seen = 0;
  await page.route("**/validate", async (route) => {
    if (route.request().postDataJSON()?.source === upload) {
      seen++;
      await gate;
    }
    await route.continue();
  });
  const importer = page.getByLabel("YAML 가져오기", { exact: true });
  await importer.setInputFiles({
    name: "queued.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(upload),
  });
  try {
    await expect.poll(() => seen).toBe(1);
    await yaml.fill(edited);
  } finally {
    release();
  }
  await expect(page.getByRole("alert")).toHaveText(
    /파일을 읽는 동안 규칙이 변경/,
  );
  await expect(yaml).toHaveValue(edited);
  const next = original + "\n# accepted-import";
  let accepted = 0;
  page.on("request", (request) => {
    if (
      request.url().endsWith("/validate") &&
      request.postDataJSON()?.source === next
    )
      accepted++;
  });
  page.once("dialog", (dialog) => dialog.accept());
  await importer.setInputFiles({
    name: "accepted.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(next),
  });
  await expect(yaml).toHaveValue(next);
  await expect(
    page.getByRole("button", { name: "버전 저장", exact: true }),
  ).toBeEnabled();
  expect(accepted).toBe(1);
});
