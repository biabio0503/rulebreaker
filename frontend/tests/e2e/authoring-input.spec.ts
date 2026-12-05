import { test, expect, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";

const advanced = `# designer note
schema_version: 1
id: imported
actors: [north, south]
state:
  stock: {type: int, scope: shared, min: 0, max: 2, initial: 2}
  gate: {type: enum, initial: open, values: [open, shut], labels: {open: "열림", shut: "닫힘"}}
reward: {initial: 0, min: 0, max: 3}
contribution: {visits: {initial: 0, min: 0, max: 3}}
actions:
  - id: buy
    guard: stock > 0
    params:
      side: {type: enum, values: [right, left], initial: right, labels: {left: "왼쪽"}}
    effects:
      - {set: stock, value: stock - 1}
      - {add_reward: 1, if: "side == 'right'"}
obligations:
  - {id: supply, kind: invariant, source: finite supply, expect: stock >= 0}
patch_allowlist:
  - {action: buy, effect: 1, guards: [stock > 0], rewards: [0, 1]}
normal_actions: [buy]
normal_paths: [[buy]]
context: [stock]
terminal: stock == 0
`;

async function blank(page: Page) {
  await page.goto("/#//dashboard");
  await page.getByRole("button", { name: "새 프로젝트" }).click();
  await page.getByLabel("프로젝트 이름").fill("입력 보존 검사");
  await page.getByRole("button", { name: "만들기", exact: true }).click();
  await page.getByRole("button", { name: "YAML", exact: true }).click();
}

test("구문·참조·타입 오류와 이모지 뒤의 정확한 위치를 표시하고 마지막 유효한 모델과 오류 원문을 보존한다", async ({
  page,
}) => {
  await blank(page);
  const editor = page.getByLabel("YAML 소스");
  const save = page.getByRole("button", { name: "버전 저장", exact: true });
  const form = page.getByRole("button", { name: "폼", exact: true });
  await editor.fill(advanced);
  await expect(save).toBeEnabled();
  for (const broken of [
    advanced.replace("actors: [north, south]", "actors: [north, south"),
    advanced.replace("guard: stock > 0", "guard: missing_field > 0"),
    advanced.replace("value: stock - 1", "value: true"),
    advanced.replace("value: stock - 1", "value: stock * 2"),
    advanced.replace("    guard: stock > 0", "    invalid_action_key: true"),
    advanced.replace(
      "id: imported",
      "id: imported\ngame: {name: '🎲', unexpected: 42}",
    ),
  ]) {
    await editor.fill(broken);
    await expect(page.getByRole("alert")).toBeVisible();
    await expect(save).toBeDisabled();
    await page.getByRole("button", { name: /오류 위치로 이동/ }).click();
    await expect(editor).toBeFocused();
    if (broken.includes("unexpected: 42")) {
      expect(
        await editor.evaluate((el: HTMLTextAreaElement) =>
          el.value.slice(el.selectionStart, el.selectionEnd),
        ),
      ).toBe("42}");
    }
    await expect(editor).toHaveValue(broken);
    const snapshot = page.getByText("마지막 정상 모델 확인", { exact: true });
    await snapshot.click();
    const last = snapshot.locator("..");
    const book = last.getByText("규칙서 미리보기", { exact: true });
    if (!(await last.getByRole("heading", { name: "imported" }).isVisible()))
      await book.click();
    await expect(
      last.getByRole("heading", { name: "imported", exact: true }),
    ).toBeVisible();
    await expect(last).toContainText("stock");
    await expect(editor).toHaveValue(broken);
    await snapshot.click();
    await editor.fill(advanced);
    await expect(save).toBeEnabled();
    await form.click();
    await expect(page.getByLabel("규칙 ID", { exact: true })).toHaveValue(
      "imported",
    );
    await page.getByRole("button", { name: "YAML", exact: true }).click();
  }
});

test("고급 YAML의 조건부 효과와 범위가 폼에서 무관한 필드를 편집하고 파일을 왕복한 뒤에도 작동한다", async ({
  page,
}, info) => {
  await blank(page);
  const importFile = page.getByLabel("YAML 가져오기", { exact: true });
  page.on("dialog", (d) => d.accept());
  await importFile.setInputFiles({
    name: "advanced.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(advanced),
  });
  const form = page.getByRole("button", { name: "폼", exact: true });
  const imported = page.getByLabel("YAML 소스");
  await expect(imported).toHaveValue(advanced);
  await imported.focus();
  await imported.evaluate((el: HTMLTextAreaElement) =>
    el.setSelectionRange(0, 0),
  );
  await imported.pressSequentially("# note");
  await imported.press("ControlOrMeta+z");
  // A few keystrokes may form separate undo entries. Stop at this file's initial text.
  for (
    let attempts = 0;
    attempts < 6 && (await imported.inputValue()) !== advanced;
    attempts++
  )
    await imported.press("ControlOrMeta+z");
  await expect(imported).toHaveValue(advanced);
  await imported.press("ControlOrMeta+z");
  await expect(imported).toHaveValue(advanced);
  await expect(page.getByRole("button", { name: "버전 저장" })).toBeEnabled();
  await form.click();
  await expect(page.getByText(/YAML 전용 항목/)).toContainText(
    "patch_allowlist",
  );
  await page.getByLabel("규칙 ID", { exact: true }).fill("renamed");
  await page.getByRole("button", { name: "폼 반영", exact: true }).click();
  const dl = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "YAML 내보내기", exact: true })
    .click();
  const path = info.outputPath("renamed.yaml");
  await (await dl).saveAs(path);
  const exported = await readFile(path, "utf8");
  expect(exported).toContain("# designer note");
  await page.getByRole("button", { name: "YAML", exact: true }).click();
  await expect(page.getByLabel("YAML 소스")).toHaveValue(exported);
  // Re-import from disk through the file input, then inspect the compiled remote model.
  await importFile.setInputFiles(path);
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.request().method() === "POST" &&
      r.ok(),
  );
  await page.getByRole("button", { name: "버전 저장", exact: true }).click();
  const revision = await (await saved).json();
  expect(revision.ast.id).toBe("renamed");
  expect(revision.ast.state.gate.labels).toEqual({
    open: "열림",
    shut: "닫힘",
  });
  expect(revision.ast.actions[0].params.side.labels).toEqual({ left: "왼쪽" });
  expect(revision.ast.normal_paths).toEqual([["buy"]]);
  expect(revision.ast.context).toEqual(["stock"]);
  expect(revision.ast.patch_allowlist).toMatchObject([
    { action: "buy", effect: 1, guards: ["stock > 0"], rewards: [0, 1] },
  ]);
  expect(revision.ast.obligations).toMatchObject([
    {
      id: "supply",
      kind: "invariant",
      source: "finite supply",
      expect: "stock >= 0",
    },
  ]);
  const choices = ["left", "right"];
  for (const first of choices) {
    for (const second of choices) {
      const path = [
        { actor: "north", action: "buy", params: { side: first } },
        { actor: "south", action: "buy", params: { side: second } },
        { actor: "north", action: "buy", params: { side: "right" } },
      ];
      const response = await page.request.post("/api/v1/simulate", {
        data: { revision_id: revision.id, moves: path },
      });
      expect(response.ok()).toBeTruthy();
      const sim = await response.json();
      expect(sim.steps.map((s: { allowed: boolean }) => s.allowed)).toEqual([
        true,
        true,
        false,
      ]);
      expect(sim.steps[2].reason).toBe("TERMINAL");
      for (const [actor, side] of [
        ["north", first],
        ["south", second],
      ] as const) {
        expect(sim.initial[actor]).toMatchObject({
          state: { stock: 2, gate: "open" },
          reward: 0,
          contribution: { visits: 0 },
        });
        expect(sim.final[actor]).toMatchObject({
          state: { stock: 0, gate: "open" },
          reward: Number(side === "right"),
          contribution: { visits: 0 },
        });
      }
    }
  }
});
