/* Run from the repository root with the locked frontend dev dependencies installed. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require(
  require.resolve("playwright", {
    paths: [path.resolve("frontend"), ...require("node:module").globalPaths],
  }),
);
const url = pathToFileURL(
  path.resolve(__dirname, "../prototype/index.html"),
).href;
const output = process.argv[2];
if (!output)
  throw Error("Specify an output directory for screenshots and checks.json");
fs.mkdirSync(output, { recursive: true });
(async () => {
  const browser = await chromium.launch();
  const evidence = {
    browser: browser.version(),
    screens: [],
    flows: [],
    checks: [],
    errors: [],
    remoteRequests: [],
  };
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 900 },
    });
    page.setDefaultTimeout(5000);
    page.on("pageerror", (e) => evidence.errors.push(e.message));
    page.on("request", (r) => {
      if (/^https?:/.test(r.url())) evidence.remoteRequests.push(r.url());
    });
    page.on("dialog", (d) => d.accept());
    const open = async (s) => {
      await page.goto(url + "#" + s);
      await page.waitForFunction((id) => ui.scene === id, s);
    };
    const click = (key) =>
      page.locator(`[data-do="${key}"]:visible`).first().click();
    const see = (t) => page.getByText(t, { exact: true }).first().waitFor();
    const snapshot = async (name) => {
      await page.screenshot({ path: path.join(output, name + ".png") });
    };
    const get = (fn) => page.evaluate(fn);
    for (const [width, height] of [
      [1440, 900],
      [1920, 1080],
    ]) {
      await page.setViewportSize({ width, height });
      await open("welcome");
      const ids = await get(() => Object.keys(scenes));
      for (const id of ids) {
        await open(id);
        await page.evaluate(() => document.fonts.ready);
        const overflow = await get(
          () => document.documentElement.scrollWidth - innerWidth,
        );
        assert.equal(overflow, 0, `${id} viewport overflow`);
        await snapshot(`${id}-${width}`);
        evidence.screens.push({ id, width, height, overflow });
      }
    }
    await page.setViewportSize({ width: 1440, height: 900 });
    await open("welcome");
    await click("example-refund");
    await click("run");
    await see("확정 결함 발견");
    assert.equal(await get(() => record().findings[0].steps[2].after.cash), 4);
    evidence.flows.push({
      flow: "신규 사용자",
      actions: ["환불 예제", "분석 실행"],
      observation: "검사기·위반 단계·전후 상태 동시 표시",
    });
    await open("author");
    await click("tab:contracts");
    await page.locator("#expect").fill("post_cash == pre_cash + 1");
    await click("apply-contract");
    await click("run");
    await see("확정 결함 발견");
    evidence.flows.push({
      flow: "행사 기획자",
      actions: ["규칙 확인", "설계 계약", "조건 반영", "분석 실행"],
      observation: "B, 별도 계약 3개",
    });
    await click("finding:0");
    await click("step:1");
    assert.equal(await get(() => ui.action), "apply");
    await click("step:3");
    await click("link-rule");
    await click("tab:form");
    await page.locator("#cash-effect").fill("cash + 1");
    await click("apply-effect");
    await see("편집 후 재검증 필요");
    await click("previous");
    await see("이전 실행 · 읽기 전용");
    await snapshot("previous-execution");
    await click("close");
    await click("run");
    await see("이전 환불 위반 미재현");
    assert.equal(
      await get(() => record().contractHash === captures.refund.contractHash),
      true,
    );
    assert.equal(
      await get(() => record().coverage.large_bib_deposit.status),
      "vacuous",
    );
    evidence.flows.push({
      flow: "규칙 디버깅",
      actions: [
        "발견",
        "1수",
        "3수",
        "원문 위치",
        "규칙 편집",
        "값 입력",
        "효과 반영",
        "이전 실행",
        "닫기",
        "재검증",
      ],
      observation: "동일 조건, 2회 검사·0회 위반, 미적용 계약 1개",
    });
    await open("yaml");
    const source = await page.locator("#yaml-source").inputValue();
    await page.locator("#yaml-source").fill(source);
    await click("apply-source");
    await click("settings");
    await click("apply-settings");
    await click("run");
    await see("확정 결함 발견");
    await click("inspect:causes");
    await snapshot("cause-candidates");
    await click("tab:graph");
    await see("규칙 의존성 그래프");
    const downloaded = page.waitForEvent("download");
    await click("export");
    assert.equal(
      (await downloaded).suggestedFilename(),
      "rulebreak-design-capture.json",
    );
    evidence.flows.push({
      flow: "고급 사용자",
      actions: [
        "YAML 반영",
        "설정 열기",
        "설정 적용",
        "실행",
        "원인 후보",
        "그래프",
        "캡처 내보내기",
      ],
      observation: "실제 캡처 JSON 다운로드",
    });
    await open("welcome");
    await click("example-vip");
    await see("반드시 성립할 식");
    await click("run");
    await see("정상 예외 확인");
    assert.deepEqual(await get(() => record().normalPath.allowed), [
      true,
      true,
    ]);
    evidence.flows.push({
      flow: "정상 예외",
      actions: ["VIP 예제", "계약 확인", "실행"],
      observation: "두 정상 행동 허용, 8상태·32행동 검사",
    });
    await open("partial");
    await click("inspect:scope");
    await see("state_limit");
    await click("settings");
    await snapshot("analysis-settings");
    await page.locator("#limit").selectOption("12000");
    await click("apply-settings");
    await click("run");
    await see("확정 결함 발견");
    evidence.flows.push({
      flow: "불완전한 분석",
      actions: ["범위", "설정", "상태 한도 변경", "적용", "실행"],
      observation: "2/9 부분 탐색에서 7/35 도달 공간 완료",
    });
    await open("confirmed");
    await click("edit-source");
    await page.locator("#yaml-source").fill(source + "# draft\n");
    await see("편집 후 재검증 필요");
    assert.equal(await page.locator('[data-do="export"]').isDisabled(), true);
    evidence.checks.push("원문 입력 즉시 직전 분석 분리, 내보내기 제한");
    await open("yaml");
    await page.evaluate(() => {
      handle("run");
      const area = document.querySelector("#yaml-source");
      area.value += "\n# changed";
      area.dispatchEvent(new Event("input", { bubbles: true }));
    });
    await page.waitForTimeout(600);
    assert.equal(await get(() => ui.dirty && !ui.hasResult), true);
    evidence.checks.push("대기 중 입력 변경 후 늦은 결과 폐기");
    await open("replay");
    assert.equal(await get(() => ui.action), "apply");
    await click("autoplay");
    await page.waitForFunction(() => ui.step === 3 && !ui.playing);
    await page.locator("#all-values").check();
    assert.equal(await get(() => document.activeElement.id), "all-values");
    evidence.checks.push("단계·행동 동기화, 자동 재생 종료, 전체 변수 포커스");
    await open("confirmed");
    const bar = page.locator('[data-split="explorer"]');
    const before = (await bar.locator("..").boundingBox()).width;
    await bar.focus();
    await page.keyboard.press("ArrowRight");
    assert.ok((await bar.locator("..").boundingBox()).width > before);
    evidence.checks.push("키보드로 패널 크기 조정");
    await open("graph");
    assert.equal(await page.locator(".graph-board>svg>path").count(), 7);
    await page.locator(".map-node").first().click();
    await see("선택한 원문 위치");
    assert.ok(await page.locator(".code-line.hit.site").count());
    evidence.checks.push("정적 그래프 간선 7개와 중립 원문 위치 이동");
    await open("risk");
    assert.ok(await page.locator(".risk-node.on").count());
    assert.ok(await page.locator(".code-line.hit.risk").count());
    await click("focus-inspector");
    assert.ok(await page.locator(".wide-inspector").count());
    await click("focus-inspector");
    assert.equal(await get(() => ui.tree && ui.deck), true);
    evidence.checks.push("잠재 위험 색상·아이콘 및 검사기 확대 후 복귀");
    await open("confirmed");
    await click("fold:state");
    await click("pick:state:2");
    await click("tab:source");
    await see("state.cash");
    assert.equal(
      await page.locator(".code-line.hit.site .ln").textContent(),
      "13",
    );
    await click("pick:contract:0");
    await click("tab:source");
    assert.ok(
      (await page.locator(".contract-expression").textContent()).includes(
        "post_cash == pre_cash + 1",
      ),
    );
    evidence.checks.push("변수와 독립 계약 선택 후 각 원문 문맥 보존");
    await open("running");
    await click("settings");
    await page.locator("#limit").selectOption("2");
    await click("apply-settings");
    assert.equal(
      await get(() => ui.transient === "waiting" || ui.hasResult),
      false,
    );
    await click("run");
    await see("탐색 미완료");
    evidence.checks.push("대기 중 예산 변경 후 새 조건의 결과만 채택");
    for (const width of [768, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await open("confirmed");
      await click("inspector");
      if (width === 390) await snapshot("inspector-drawer-390");
      assert.ok(
        await get(() =>
          document.querySelector(".inspector").contains(document.activeElement),
        ),
      );
      await page.keyboard.press("Escape");
      assert.equal(
        await get(() => document.activeElement.dataset.do),
        "inspector",
      );
      assert.equal(
        await get(() => document.documentElement.scrollWidth - innerWidth),
        0,
      );
      evidence.checks.push(`${width}px 보조 패널 키보드 열기·복귀`);
    }
    assert.deepEqual(evidence.errors, []);
    assert.deepEqual(evidence.remoteRequests, []);
    fs.writeFileSync(
      path.join(output, "checks.json"),
      JSON.stringify(evidence, null, 2) + "\n",
    );
    console.log(
      `${evidence.screens.length} screenshots, ${evidence.flows.length} flows, ${evidence.checks.length} extra checks`,
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
