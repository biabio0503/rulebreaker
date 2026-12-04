import { readFile } from "node:fs/promises";
import { expect, test, type Page, type TestInfo } from "@playwright/test";
import {
  action,
  applyForm,
  button,
  field,
  openBlank,
  save,
  setEffect,
} from "./authoring-controls";

async function finishRule(page: Page, name: string, result: string) {
  await button(page, "결과 조건 추가").click();
  const group = page.locator(".rule-form fieldset").last();
  await group.getByLabel("결과 ID").fill(name);
  await group
    .getByRole("combobox", { name: "게임 결과", exact: true })
    .selectOption(result);
  await group.getByText("결과 조건 조합", { exact: true }).click();
  await group
    .getByRole("combobox", { name: "왼쪽 변수", exact: true })
    .selectOption("position");
  await group
    .getByRole("combobox", { name: "비교", exact: true })
    .selectOption(">=");
  await group
    .getByRole("spinbutton", { name: "오른쪽 값", exact: true })
    .fill("2");
  await group.getByRole("button", { name: "조건 사용", exact: true }).click();
}

async function raceOnce(
  page: Page,
  info: TestInfo,
  name: string,
  north: string,
  south: string,
) {
  await button(page, "Simulator").click();
  await page
    .getByRole("combobox", { name: "참여자", exact: true })
    .selectOption("north");
  await button(page, "한 단계 실행").click();
  const view = page
    .locator(".kv")
    .filter({ has: page.getByText("게임 결과", { exact: true }) });
  const label: Record<string, string> = {
    win: "승리",
    loss: "패배",
    draw: "무승부",
  };
  await expect(view).toContainText(label[north]!);
  await page
    .getByRole("combobox", { name: "참여자", exact: true })
    .selectOption("south");
  await expect(view).toContainText(label[south]!);
  const got = page.waitForEvent("download");
  await button(page, "실행 기록 내보내기").click();
  const path = info.outputPath(name + ".json");
  await (await got).saveAs(path);
  const trace = JSON.parse(await readFile(path, "utf8")).simulation;
  expect(trace.initial).toMatchObject({
    north: { state: { position: 1 }, reward: 3, contribution: { work: 2 } },
    south: { state: { position: 0 }, reward: 0, contribution: { work: 0 } },
  });
  expect(trace.final.north.state.position).toBe(2);
  expect(trace.final.south.state.position).toBe(0);
  expect(trace.outcomes).toEqual({ north, south });
  await button(page, "한 단계 실행").click();
  await expect(
    page.getByText("TERMINAL", { exact: true }).first(),
  ).toBeVisible();
  await button(page, "Rule Studio").click();
  await button(page, "폼").click();
}

test("새 프로젝트에서 역할·서로 다른 배치·승패 우선순위를 작성해 왕복·재생한다", async ({
  page,
}, info) => {
  test.setTimeout(90000);
  await openBlank(page, "handicap-race", ["north", "south"]);
  await page.getByLabel("게임 이름", { exact: true }).fill("두 주자의 경주");
  await page
    .getByLabel("게임 설명", { exact: true })
    .fill("먼저 두 칸에 도착한 참여자가 경주를 끝낸다.");
  await page.getByLabel("규칙 버전", { exact: true }).fill("v2");
  await page.getByLabel("north 역할", { exact: true }).fill("선발 주자");
  await page.getByLabel("south 역할", { exact: true }).fill("추격 주자");
  await button(page, "구성 요소 추가").click();
  await page.getByLabel("구성 요소 1", { exact: true }).fill("경주 말 두 개");
  await field(page, "position", "int", "actor", { initial: "0", max: "3" });
  await button(page, "초기 배치").click();
  const north = page.getByRole("group", { name: "north", exact: true });
  await north.getByLabel("초기 보상 지정", { exact: true }).check();
  await north.getByLabel("north 초기 보상", { exact: true }).fill("3");
  await north.getByLabel("north position 초기값 지정", { exact: true }).check();
  await north.getByLabel("north position 초기값", { exact: true }).fill("1");
  await north.getByLabel("north work 기여 지정", { exact: true }).check();
  await north.getByLabel("north work 초기 기여", { exact: true }).fill("2");
  await action(page, "advance", null, true);
  await page
    .getByLabel("행동 설명", { exact: true })
    .fill("자기 말을 앞으로 한 칸 옮긴다.");
  await setEffect(page, 1, "position", {
    variable: "position",
    op: "+",
    integer: 1,
  });
  await button(page, "제약").click();
  await page.getByLabel("정상 행동 ID", { exact: true }).fill("advance");
  await button(page, "승패·종료").click();
  await finishRule(page, "first_place", "win");
  await finishRule(page, "tie", "draw");
  await applyForm(page);
  const downloaded = page.waitForEvent("download");
  await button(page, "YAML 내보내기").click();
  const file = info.outputPath("race.yaml");
  await (await downloaded).saveAs(file);
  await page.getByLabel("YAML 가져오기", { exact: true }).setInputFiles(file);
  await button(page, "폼").click();
  await button(page, "기본").click();
  await expect(page.getByLabel("게임 이름", { exact: true })).toHaveValue(
    "두 주자의 경주",
  );
  await expect(page.getByLabel("south 역할", { exact: true })).toHaveValue(
    "추격 주자",
  );
  const summary = page.getByText("규칙서 미리보기", { exact: true });
  await summary.click();
  const book = summary.locator("..");
  for (const value of [
    "먼저 두 칸",
    "v2",
    "선발 주자",
    "추격 주자",
    "경주 말 두 개",
    "자기 말을 앞으로 한 칸",
    "first_place",
    "tie",
  ])
    await expect(book).toContainText(value);
  await save(page);
  await raceOnce(page, info, "win-first", "win", "loss");
  await button(page, "승패·종료").click();
  await page
    .getByRole("group", { name: "우선순위 2 · tie", exact: true })
    .getByRole("button", { name: "우선순위 올리기" })
    .click();
  await applyForm(page);
  await save(page);
  await raceOnce(page, info, "draw-first", "draw", "draw");
  await button(page, "승패·종료").click();
  await page
    .getByRole("group", { name: "우선순위 1 · tie", exact: true })
    .getByRole("combobox", { name: "게임 결과", exact: true })
    .selectOption("loss");
  await applyForm(page);
  await save(page);
  await raceOnce(page, info, "loss-first", "loss", "win");
});
