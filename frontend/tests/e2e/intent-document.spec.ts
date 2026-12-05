import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

const source = `schema_version: 1
id: stock-trial
actors: [P]
state:
  stock: {type: int, min: 0, max: 1, initial: 1, scope: shared}
contribution:
  work: {min: 0, max: 1, initial: 0}
reward: {min: 0, max: 1, initial: 0}
actions:
  - id: take
    guard: stock > 0
    effects: [{set: stock, value: stock - 1}]
normal_actions: [take]
`;
test("독립 설계 의도의 문자열을 보존하고 버전 저장 후 같은 반례와 보고서를 다시 확인한다", async ({
  page,
}, info) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("지역 창고");
  await button("만들기").click();
  await button("YAML").click();
  await page.getByLabel("YAML 소스").fill(source);
  await expect(button("버전 저장")).toBeEnabled();
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  await expect(button("설계 의도 내보내기")).toBeDisabled();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await page.getByLabel("근거 문장", { exact: true }).fill("재고를 확인한다");
  await page
    .getByLabel("성립해야 할 식", { exact: true })
    .fill("unknown_field == 1");
  const downloads: string[] = [];
  page.on("download", (file) => downloads.push(file.suggestedFilename()));
  await button("설계 의도 내보내기").click();
  const invalid = page.getByRole("alert");
  await expect(invalid).toContainText("계약 1의 성립해야 할 식");
  await invalid.getByText("기술 상세").click();
  await expect(invalid).toContainText("unknown_field");
  await expect(invalid).toContainText("properties → 0 → expect");
  expect(downloads).toEqual([]);
  await page.getByLabel("성립해야 할 식", { exact: true }).fill("stock == 1");
  await expect(invalid).toHaveCount(0);
  await page
    .getByRole("combobox", { name: "검사 속성", exact: true })
    .selectOption("resource_conservation");
  await page.getByLabel("합산할 자원").selectOption("stock");
  const weight = page.getByLabel("stock 가중치");
  await weight.fill("");
  await expect(weight).toHaveValue("");
  await expect(button("현재 규칙 검사")).toBeDisabled();
  await expect(button("설계 의도 내보내기")).toBeDisabled();
  await weight.press("Tab");
  await expect(weight).toHaveAttribute("aria-invalid", "true");
  await weight.fill("0");
  await expect(weight).toHaveValue("0");
  await expect(button("현재 규칙 검사")).toBeEnabled();
  await expect(button("설계 의도 내보내기")).toBeEnabled();
  await button("설계 의도 YAML 편집").click();
  await page
    .getByLabel("독립 설계 의도 YAML")
    .fill(
      "properties:\n  - id: 'yes'\n    source: 'on'\n    kind: invariant\n    expect: stock == 1\n",
    );
  await button("의도 검증 및 반영").click();
  const download = async (label: string, ext: string) => {
    const pending = page.waitForEvent("download");
    await button(label).click();
    const path = info.outputPath("evidence." + ext);
    await (await pending).saveAs(path);
    return readFile(path, "utf8");
  };
  const intent = await download("설계 의도 내보내기", "yaml");
  const imported = await page.request.post("/api/v1/semantic/intent-file", {
    data: { source, intent_source: intent },
  });
  expect(await imported.json()).toMatchObject({
    properties: [{ id: "yes", source: "on", expect: "stock == 1" }],
  });
  await button("설계 의도 YAML 편집").click();
  await page.getByLabel("독립 의도 파일").setInputFiles({
    name: "reviewed-intent.yaml",
    mimeType: "application/yaml",
    buffer: Buffer.from(intent),
  });
  await expect(page.getByLabel("독립 설계 의도 YAML")).toHaveValue(intent);
  await button("의도 검증 및 반영").click();
  await page.getByText("탐색 자원 한도", { exact: true }).click();
  await page.getByLabel("최대 상태 수", { exact: true }).fill("0");
  await expect(button("현재 규칙 검사")).toBeDisabled();
  await page.getByLabel("최대 상태 수", { exact: true }).fill("1234");
  await page.getByLabel("최대 전이 수", { exact: true }).fill("6789");
  await page.getByLabel("탐색 시간 (초)", { exact: true }).fill("1.5");
  await button("현재 규칙 검사").click();
  await button("행동열 다시 재생").click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
  const before = JSON.parse(await download("검증 보고서 내보내기", "json"));
  expect(before.source).toBe(source);
  expect(before.analysis.bounds).toEqual({
    depth: 24,
    states: 1234,
    transitions: 6789,
    seconds: 1.5,
  });
  expect(before.analysis.status).toBe("CONFIRMED");
  expect(before.analysis.contract_coverage.dynamic.yes.status).toBe("violated");
  const coverage = page.getByRole("region", { name: "설계 계약 커버리지" });
  await expect(
    coverage.getByRole("heading", { name: "설계 계약 커버리지" }),
  ).toBeVisible();
  await coverage.getByText("yes · 적용 상태에서 위반 발견").click();
  await expect(
    coverage.getByRole("table", { name: "탐색에서 관측한 횟수와 범위" }),
  ).toContainText("stock");
  const reportText = await download("Markdown 보고서 내보내기", "md");
  expect(reportText).toContain("적용 상태에서 위반 발견");
  expect(reportText).toContain(before.analysis.contract_coverage.scope_note);
  expect(before.analysis.findings[0]).toMatchObject({
    property_id: "yes",
    actor: "P",
    moves: [{ action: "take" }],
  });
  expect(before.editor_base_revision_id).toBe(null);
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/revisions") &&
      r.request().method() === "POST" &&
      r.ok(),
  );
  await button("버전 저장").click();
  const revision = await (await saved).json();
  await expect(page.getByLabel("검증에 사용할 근거")).toHaveValue("intent");
  await button("현재 규칙 검사").click();
  const after = JSON.parse(await download("검증 보고서 내보내기", "json"));
  expect(after.editor_base_revision_id).toBe(revision.id);
  expect(after.analysis.evidence_hashes).toEqual(
    before.analysis.evidence_hashes,
  );
  expect(after.contract.properties).toEqual(before.contract.properties);
});

test("동시 지급 반례를 재생하고 설계자가 선택한 지급 규칙을 검사한다", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const issue = `schema_version: 1
id: award-colors
actors: [judge]
reward: {min: 0, max: 1, initial: 0}
contribution: {work: {min: 0, max: 1, initial: 0}}
state:
  finished: {type: bool, initial: false}
  cyan: {type: bool, initial: false}
  gold: {type: bool, initial: false}
actions:
- id: award
  params: {selected: {type: bool, initial: false}}
  effects:
  - {set: finished, value: true}
  - {set: cyan, value: selected}
  - {set: gold, value: selected}
terminal: finished
normal_actions: [award]
invariants: ["not (cyan and gold)"]
`;
  await page.goto("/#//dashboard");
  await button("새 프로젝트").click();
  await page.getByLabel("프로젝트 이름").fill("두 가지 지급 정책");
  await button("만들기").click();
  await button("YAML").click();
  const editor = page.getByLabel("YAML 소스");
  await editor.fill(issue);
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await button("현재 규칙 검사").click();
  await expect(
    page.getByText("확정 결함", { exact: true }).first(),
  ).toBeVisible();
  await button("행동열 다시 재생").first().click();
  await expect(page.getByText("규칙에서 반례 재생 확인")).toBeVisible();
  await expect(editor).toHaveValue(issue);
  await editor.fill(
    issue.replace("set: gold, value: selected", "set: gold, value: false"),
  );
  await button("현재 규칙 검사").click();
  await expect(
    page.getByText("도달 가능한 전체 범위에서 조건 충족", { exact: true }),
  ).toBeVisible();
});

test("복원·과거 판본 복제·프로젝트 전환마다 해당 소스와 실행 시나리오를 연다", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const seedProject = async (name: string) => {
    const result = await page.request.post("/api/v1/projects", {
      data: { name },
    });
    expect(result.ok()).toBeTruthy();
    return (await result.json()).id as string;
  };
  const seedRevision = async (
    project: string,
    id: string,
    parent: string | null,
  ) => {
    const result = await page.request.post(
      "/api/v1/projects/" + project + "/revisions",
      {
        data: {
          parent_id: parent,
          source: source.replace("stock-trial", id),
          goldens: [
            {
              id: "protect-" + id,
              actor: "P",
              intent: "Preserve the initial position",
              actions: [],
              expected: {
                state: { stock: 1 },
                reward: 0,
                contribution: { work: 0 },
                allowed: [],
              },
            },
          ],
        },
      },
    );
    expect(result.ok()).toBeTruthy();
    return (await result.json()).id as string;
  };
  const first = await seedProject("편집 판본"),
    second = await seedProject("독립 판본");
  const old = await seedRevision(first, "old-edition", null);
  const recent = await seedRevision(first, "recent-edition", old);
  await seedRevision(second, "another-game", null);
  await page.goto("/#//dashboard");
  const projects = page.getByLabel("활성 프로젝트");
  const editor = page.getByLabel("YAML 소스");
  const check = async (id: string) => {
    await expect(editor).toHaveValue(source.replace("stock-trial", id));
    await expect(button("protect-" + id + " 편집")).toBeVisible();
  };
  await projects.selectOption(first);
  await check("recent-edition");
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await page.getByLabel("검증에 사용할 근거").selectOption("intent");
  await button("설계 의도 YAML 편집").click();
  await page.getByLabel("독립 설계 의도 YAML").fill("unsaved intent");
  await button("Version History").click();
  await page.getByLabel("비교할 버전").selectOption(old);
  page.once("dialog", (d) => d.accept());
  const restored = page.waitForResponse(
    (r) => r.url().endsWith("/restore") && r.ok(),
  );
  await button("선택한 버전 복원").click();
  expect((await (await restored).json()).parent_id).toBe(recent);
  await button("Rule Studio").click();
  await check("old-edition");
  await page.getByText("규칙 검증 V2", { exact: true }).click();
  await expect(page.getByLabel("검증에 사용할 근거")).toHaveValue("rules");
  await button("Dashboard").click();
  await page.getByText("프로젝트 복제", { exact: true }).click();
  await page.getByLabel("복제할 버전").selectOption(recent);
  await page.getByLabel("복제본 이름").fill("중간 판본 사본");
  await button("선택한 버전 복제").click();
  await check("recent-edition");
  expect(await projects.inputValue()).not.toBe(first);
  await projects.selectOption(second);
  await check("another-game");
  await projects.selectOption(first);
  await check("old-edition");
});
