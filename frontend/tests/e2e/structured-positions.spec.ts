import { expect, test, type Page, type TestInfo } from "@playwright/test";
import {
  action,
  applyForm,
  button,
  condition,
  field,
  openBlank,
  save,
  setEffect,
} from "./authoring-controls";

type Attempt = { actor: string; action: string };
async function play(page: Page, id: string, moves: Attempt[]) {
  const response = await page.request.post("/api/v1/simulate", {
    data: { revision_id: id, moves },
  });
  expect(response.ok()).toBeTruthy();
  return response.json();
}
async function fileRoundTrip(page: Page, info: TestInfo, id: string) {
  const downloaded = page.waitForEvent("download");
  await button(page, "YAML 내보내기").click();
  const file = info.outputPath(id + ".yaml");
  await (await downloaded).saveAs(file);
  await page.getByLabel("YAML 가져오기", { exact: true }).setInputFiles(file);
  await button(page, "폼").click();
  await button(page, "기본").click();
  await page.getByLabel("규칙 ID", { exact: true }).fill(id + "-copy");
  await applyForm(page);
  return save(page);
}
async function resourceProperty(page: Page, root = page.locator(".rule-form")) {
  await root
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption("resource_conservation");
  await root
    .getByLabel("근거 문장", { exact: true })
    .fill("공급처 또는 한 명의 구매자가 카드를 소유하며 총합은 변하지 않는다.");
  await root
    .getByRole("listbox", { name: "합산할 자원" })
    .selectOption(["stock", "cards"]);
}

test("마지막 카드 구매를 빈 폼에서 작성하고 두 참가자의 소유권·비용·보존을 검증한다", async ({
  page,
}, info) => {
  test.setTimeout(90000);
  await openBlank(page, "purchase", ["A", "B"]);
  await field(page, "coins", "int", "actor", { initial: "3", max: "3" });
  await field(page, "cards", "int", "actor", { initial: "0", max: "1" });
  await field(page, "stock", "int", "shared", { initial: "1", max: "1" });
  await field(page, "turn", "enum", "shared", {
    values: ["A", "B"],
    initial: "A",
  });
  await action(page, "buy", null, true);
  await condition(page, "실행 조건 (guard)", [
    { left: "turn", op: "==", value: "active_player", variable: true },
    { left: "coins", op: ">=", value: "3" },
    { left: "stock", op: ">=", value: "1" },
  ]);
  await setEffect(page, 1, "coins", { variable: "coins", op: "-", integer: 3 });
  await setEffect(page, 2, "cards", { variable: "cards", op: "+", integer: 1 });
  await setEffect(page, 3, "stock", { variable: "stock", op: "-", integer: 1 });
  await setEffect(page, 4, "turn", { scalar: "B" });
  await button(page, "제약").click();
  await page.getByLabel("정상 행동 ID", { exact: true }).fill("buy");
  await condition(page, "행동 종료 조건", [
    { left: "stock", op: "==", value: "0" },
  ]);
  await button(page, "검증 조건").click();
  await button(page, "검증 조건 추가").click();
  await resourceProperty(page);
  await applyForm(page);
  const normal = await save(page);
  await page.getByText("규칙서 미리보기", { exact: true }).click();
  await expect(page.locator(".rulebook")).toContainText("stock");
  await expect(page.locator(".rulebook")).toContainText("자원 보존");
  const duplicate = await fileRoundTrip(page, info, "purchase");
  for (const revision of [normal, duplicate]) {
    for (const prefix of [[], [{ actor: "A", action: "buy" }]]) {
      for (const actor of ["A", "B"]) {
        const accepted = !prefix.length && actor === "A";
        const sold = prefix.length > 0 || accepted;
        const result = await play(page, revision.id, [
          ...prefix,
          { actor, action: "buy" },
        ]);
        expect(result.steps.at(-1).allowed).toBe(accepted);
        for (const owner of ["A", "B"]) {
          expect(result.initial[owner]).toMatchObject({
            state: { coins: 3, cards: 0, stock: 1, turn: "A" },
            reward: 0,
            contribution: { work: 0 },
          });
          expect(result.final[owner]).toMatchObject({
            state: {
              coins: sold && owner === "A" ? 0 : 3,
              cards: sold && owner === "A" ? 1 : 0,
              stock: sold ? 0 : 1,
              turn: sold ? "B" : "A",
            },
            reward: 0,
            contribution: { work: 0 },
          });
        }
      }
    }
  }
  await button(page, "폼").click();
  await button(page, "행동·효과").click();
  await page
    .getByRole("group", { name: "효과 3", exact: true })
    .getByRole("button", { name: "효과 제거" })
    .click();
  await applyForm(page);
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  const sem = page.getByText("규칙 검증 V2", { exact: true }).locator("..");
  await resourceProperty(page, sem);
  await button(page, "현재 규칙 검사").click();
  await expect(
    page.getByText("확정 결함", { exact: true }).first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "행동열 다시 재생" }).first().click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
});

const pieces = ["queen", "rook", "bishop", "knight"];
test("체스 승격에서 네 표준 선택과 룩 전용 연습 판본의 예외를 구별한다", async ({
  page,
}, info) => {
  test.setTimeout(90000);
  await openBlank(page, "promotion", ["white", "black"]);
  await page
    .getByLabel("게임 설명", { exact: true })
    .fill(
      "백 킹 c3, 흑 킹 h6, 백 폰 a7. 백이 빈 a8로 전진해 승격하는 한 수만 다룬다.",
    );
  await field(page, "piece", "enum", "shared", {
    values: ["pawn", ...pieces],
    initial: "pawn",
  });
  for (const [i, piece] of pieces.entries()) {
    await action(page, piece, "white", i === 0);
    await condition(page, "실행 조건 (guard)", [
      { left: "piece", op: "==", value: "pawn" },
    ]);
    await setEffect(page, 1, "piece", { scalar: piece });
  }
  await button(page, "제약").click();
  await page
    .getByLabel("정상 행동 ID", { exact: true })
    .fill(pieces.join(", "));
  await condition(page, "행동 종료 조건", [
    { left: "piece", op: "!=", value: "pawn" },
  ]);
  await button(page, "검증 조건").click();
  await button(page, "검증 조건 추가").click();
  await page
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption("permission");
  await page
    .getByLabel("근거 문장", { exact: true })
    .fill("표준 규칙에서 백은 나이트로 승격할 수 있다.");
  await page.getByLabel("검사할 참여자").selectOption("white");
  await page.getByLabel("검사할 행동").selectOption("knight");
  await condition(page, "적용할 때", [
    { left: "piece", op: "==", value: "pawn" },
  ]);
  await condition(page, "성립해야 할 식", [
    { left: "piece", op: "==", value: "pawn" },
  ]);
  await applyForm(page);
  const normal = await save(page);
  await page.getByText("규칙서 미리보기", { exact: true }).click();
  await expect(page.locator(".rulebook")).toContainText("a7");
  await expect(page.locator(".rulebook")).toContainText("knight");
  const copy = await fileRoundTrip(page, info, "promotion");
  for (const r of [normal, copy]) {
    for (const piece of ["pawn", ...pieces]) {
      const prefix =
        piece === "pawn" ? [] : [{ actor: "white", action: piece }];
      for (const actor of ["white", "black"]) {
        for (const choice of pieces) {
          const accepted = actor === "white" && piece === "pawn";
          const view = await play(page, r.id, [
            ...prefix,
            { actor, action: choice },
          ]);
          expect(view.steps.at(-1).allowed).toBe(accepted);
          for (const owner of ["white", "black"]) {
            expect(view.initial[owner].state.piece).toBe("pawn");
            expect(view.final[owner].state.piece).toBe(
              accepted ? choice : piece,
            );
          }
        }
      }
    }
  }
  await button(page, "폼").click();
  await button(page, "행동·효과").click();
  for (const [i, id] of pieces.entries()) {
    if (id === "rook") continue;
    await page.getByLabel("행동 선택").selectOption(String(i));
    // All non-rook moves are unavailable before the modeled position terminates.
    await condition(page, "실행 조건 (guard)", [
      { left: "piece", op: "!=", value: "pawn" },
    ]);
  }
  await button(page, "검증 조건").click();
  await page
    .getByLabel("근거 문장", { exact: true })
    .fill("연습 판본은 룩으로만 승격하도록 제한한다.");
  await condition(page, "성립해야 할 식", [
    { left: "piece", op: "!=", value: "pawn" },
  ]);
  await applyForm(page);
  const training = await save(page);
  for (const actor of ["white", "black"])
    for (const piece of pieces) {
      const result = await play(page, training.id, [{ actor, action: piece }]);
      expect(result.steps[0].allowed).toBe(
        actor === "white" && piece === "rook",
      );
    }
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await button(page, "현재 규칙 검사").click();
  await expect(
    page.getByText("도달 가능한 전체 범위에서 조건 충족"),
  ).toBeVisible();
});
