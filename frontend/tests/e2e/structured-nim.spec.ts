import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { captureEvidence } from "./evidence";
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

const actors = ["A", "B"] as const;
const moves = actors.flatMap((owner) =>
  [1, 2].map((count) => ({ owner, count, action: owner + "_take_" + count })),
);
type Move = { actor: string; action: string };
async function verifyNim(page: Page, revision: string) {
  // This finite task oracle uses integer subtraction and alternating players.
  // It never reads the submitted DSL, product diagnostics or witness generator.
  const pending: { stones: number; turn: boolean; prefix: Move[] }[] = [
    { stones: 2, turn: false, prefix: [] },
  ];
  const seen = new Set<string>();
  while (pending.length) {
    const { stones, turn, prefix } = pending.pop()!;
    const key = JSON.stringify([stones, turn]);
    if (seen.has(key)) continue;
    seen.add(key);
    for (const actor of actors) {
      for (const choice of moves) {
        const allowed =
          actor === choice.owner &&
          actor === (turn ? "B" : "A") &&
          stones >= choice.count;
        const afterStones = allowed ? stones - choice.count : stones;
        const afterTurn = allowed ? !turn : turn;
        const path = [...prefix, { actor, action: choice.action }];
        const response = await page.request.post("/api/v1/simulate", {
          data: { revision_id: revision, moves: path },
        });
        expect(response.ok()).toBeTruthy();
        const data = await response.json();
        expect(data.steps.at(-1).allowed).toBe(allowed);
        for (const a of actors) {
          expect(data.initial[a]).toMatchObject({
            state: { stones: 2, turn: false },
            reward: 0,
            contribution: { work: 0 },
          });
          expect(data.final[a]).toMatchObject({
            state: { stones: afterStones, turn: afterTurn },
            reward: 0,
            contribution: { work: 0 },
          });
        }
        expect(data.outcomes ?? {}).toEqual(
          afterStones === 0
            ? afterTurn
              ? { A: "win", B: "loss" }
              : { A: "loss", B: "win" }
            : {},
        );
        if (allowed)
          pending.push({ stones: afterStones, turn: afterTurn, prefix: path });
      }
    }
  }
  expect(seen.size).toBe(4);
}

test("님 한 더미를 빈 폼에서 작성해 모든 선택을 검사하고 수량 오류를 재생·수정한다", async ({
  page,
}, info) => {
  test.setTimeout(150_000);
  page.setDefaultTimeout(9000);
  const external: string[] = [];
  await page.context().route(/^https?:\/\//, async (route) => {
    const host = new URL(route.request().url()).hostname;
    if (host !== "127.0.0.1" && host !== "localhost") {
      external.push(host);
      await route.abort();
    } else await route.continue();
  });
  await openBlank(page, "nim-two", ["A", "B"]);
  await field(page, "stones", "int", "shared", { max: "2", initial: "2" });
  await field(page, "turn", "bool", "shared");
  await field(page, "last_actor", "enum", "shared", {
    values: ["A", "B"],
    initial: "A",
  });
  for (const [i, move] of moves.entries()) {
    await action(page, move.action, move.owner, i === 0);
    await condition(page, "실행 조건 (guard)", [
      { left: "turn", op: "==", value: move.owner === "A" ? "false" : "true" },
      { left: "stones", op: ">=", value: String(move.count) },
    ]);
    await setEffect(page, 1, "stones", {
      variable: "stones",
      op: "-",
      integer: move.count,
    });
    await setEffect(page, 2, "turn", {
      scalar: move.owner === "A" ? "true" : "false",
    });
    await setEffect(page, 3, "last_actor", { scalar: move.owner });
  }
  await button(page, "승패·종료").click();
  await button(page, "결과 조건 추가").click();
  await page.getByLabel("결과 ID", { exact: true }).fill("last_move_wins");
  await condition(page, "결과 조건", [
    { left: "stones", op: "==", value: "0" },
    { left: "active_player", op: "==", value: "last_actor", variable: true },
  ]);
  await button(page, "제약").click();
  await page
    .getByLabel("정상 행동 ID", { exact: true })
    .fill(moves.map((m) => m.action).join(", "));
  await condition(page, "행동 종료 조건", [
    { left: "stones", op: "==", value: "0" },
  ]);
  await button(page, "검증 조건").click();
  await button(page, "검증 조건 추가").click();
  await page.getByLabel("검증 조건 ID", { exact: true }).fill("can_finish");
  await page
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption("reachability");
  await page
    .getByLabel("근거 문장", { exact: true })
    .fill("돌이 모두 사라지는 정상 종료에 도달할 수 있다.");
  await condition(page, "성립해야 할 식", [
    { left: "stones", op: "==", value: "0" },
  ]);
  const normal = await applyForm(page);
  const normalRevision = await save(page);
  expect(normalRevision.ast.obligations).toMatchObject([
    { id: "can_finish", kind: "reachability" },
  ]);
  await verifyNim(page, normalRevision.id);
  await button(page, "Simulator").click();
  await page
    .getByRole("combobox", { name: "실행할 행동", exact: true })
    .selectOption("A_take_2");
  await button(page, "한 단계 실행").click();
  const outcome = page
    .locator(".kv")
    .filter({ has: page.getByText("게임 결과", { exact: true }) });
  await expect(outcome).toContainText("승리");
  await page
    .getByRole("combobox", { name: "참여자", exact: true })
    .selectOption("B");
  await expect(outcome).toContainText("패배");
  await button(page, "Rule Studio").click();
  await page.getByText("규칙서 미리보기", { exact: true }).click();
  const rulebook = page
    .locator("details")
    .filter({
      has: page.locator("summary").filter({ hasText: /^규칙서 미리보기$/ }),
    })
    .first();
  await expect(rulebook).toContainText("A_take_2");
  const takeTwo = rulebook.getByRole("article", {
    name: "A_take_2",
    exact: true,
  });
  await expect(takeTwo).toContainText("stones ≥ 2");
  await expect(takeTwo).toContainText("stones ← stones - 2");
  await expect(rulebook).toContainText("last_move_wins · 승리");
  await expect(rulebook).toContainText(
    "돌이 모두 사라지는 정상 종료에 도달할 수 있다.",
  );
  await rulebook.scrollIntoViewIfNeeded();
  await captureEvidence(page, info, 23, "nim-rulebook");
  const download = page.waitForEvent("download");
  await button(page, "YAML 내보내기").click();
  const file = info.outputPath("nim.yaml");
  await (await download).saveAs(file);
  expect(await readFile(file, "utf8")).toBe(normal);
  await page.getByLabel("YAML 가져오기", { exact: true }).setInputFiles(file);
  await button(page, "폼").click();
  // A harmless new identifier forces a fresh serialization and revision.
  await button(page, "기본").click();
  await page.getByLabel("규칙 ID", { exact: true }).fill("nim-roundtrip");
  await applyForm(page);
  const roundtrip = await save(page);
  await verifyNim(page, roundtrip.id);
  const editor = page.getByLabel("YAML 소스");
  const original = await editor.inputValue();
  const altered = original.replace("stones - 2", "stones - 1");
  expect(altered).not.toBe(original);
  await editor.fill(altered);
  const faulty = await save(page);
  expect(faulty.parent_id).toBe(roundtrip.id);
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  const applyTakeTwoContract = async () => {
    await page.getByLabel("검증에 사용할 근거").selectOption("intent");
    await button(page, "설계 의도 YAML 편집").click();
    await page.getByLabel("독립 설계 의도 YAML").fill(
      JSON.stringify({
        properties: [
          {
            id: "take_two",
            kind: "transition",
            action: "A_take_2",
            actor: "A",
            when: "pre_stones >= 2 and not pre_turn",
            expect: "post_stones == pre_stones - 2",
            source: "A는 자신의 차례에 돌 두 개를 가져간다.",
          },
        ],
      }),
    );
    await button(page, "의도 검증 및 반영").click();
  };
  await applyTakeTwoContract();
  await button(page, "현재 규칙 검사").click();
  await expect(
    page.getByText("확정 결함", { exact: true }).first(),
  ).toBeVisible();
  const cause = page
    .getByRole("button", {
      name: /candidate · actions\.\d+\.effects\.\d+.* · \d+행/,
    })
    .first();
  await cause.click();
  await expect(editor).toBeFocused();
  await page.getByRole("button", { name: "행동열 다시 재생" }).first().click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
  await page.getByText("규칙에서 반례 재생 확인").scrollIntoViewIfNeeded();
  await captureEvidence(page, info, 23, "nim-replay");
  await editor.fill(original);
  const repaired = await save(page);
  expect(repaired.parent_id).toBe(faulty.id);
  await verifyNim(page, repaired.id);
  if (!(await button(page, "현재 규칙 검사").isVisible()))
    await page.getByText("규칙 검증 V2", { exact: true }).click();
  await applyTakeTwoContract();
  await button(page, "현재 규칙 검사").click();
  await expect(
    page.getByText("도달 가능한 전체 범위에서 조건 충족"),
  ).toBeVisible();
  const report = page.waitForEvent("download");
  await button(page, "검증 보고서 내보내기").click();
  const reportPath = info.outputPath("nim-verification.json");
  await (await report).saveAs(reportPath);
  const exported = JSON.parse(await readFile(reportPath, "utf8"));
  expect(exported.format).toBe("rulebreak.semantic-report.v1");
  expect(exported.editor_base_revision_id).toBe(repaired.id);
  expect(exported.analysis.status).toBe("PROVEN");
  expect(exported.analysis.candidate_hash).toBe(repaired.sha256);
  await button(page, "Version History").click();
  await page.getByLabel("비교할 버전").selectOption(normalRevision.id);
  page.once("dialog", (d) => d.accept());
  const restored = page.waitForResponse(
    (r) => r.url().endsWith("/restore") && r.ok(),
  );
  await button(page, "선택한 버전 복원").click();
  const previous = await (await restored).json();
  expect(previous.parent_id).toBe(repaired.id);
  expect(previous.sha256).toBe(normalRevision.sha256);
  await verifyNim(page, previous.id);
  expect(external).toEqual([]);
});
