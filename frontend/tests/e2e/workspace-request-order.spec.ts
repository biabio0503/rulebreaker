import { test, expect, type Page } from "@playwright/test";

declare global {
  interface Window {
    phase12PacketReady(): Promise<void>;
    phase12Release(): void;
    phase12Released?: boolean;
  }
}

/** Hold delivery of one genuine engine packet, even if its browser wait is cancelled. */
async function delayPacket(page: Page) {
  let delivered!: () => void;
  const ready = new Promise<void>((resolve) => {
    delivered = resolve;
  });
  await page.exposeFunction("phase12PacketReady", delivered);
  await page.evaluate(() => {
    const host = window;
    const original = window.fetch.bind(window);
    window.fetch = async (input, init) => {
      if (!String(input).includes("/api/v1/semantic/result?"))
        return original(input, init);
      window.fetch = original;
      // The engine's actual bytes arrive first. Only their delivery to React is delayed.
      const received = await original(input, { ...init, signal: undefined });
      const bytes = await received.arrayBuffer();
      const wait = new Promise<void>((resolve) => {
        host.phase12Release = resolve;
      });
      await host.phase12PacketReady();
      await wait;
      host.phase12Released = true;
      return new Response(bytes, {
        status: received.status,
        headers: received.headers,
      });
    };
  });
  return {
    ready,
    async release() {
      await page.evaluate(() => window.phase12Release());
      await page.waitForFunction(() => window.phase12Released);
    },
  };
}

const button = (page: Page, name: string) =>
  page.getByRole("button", { name, exact: true });
const inspector = (page: Page) =>
  page.getByRole("complementary", { name: "분석 검사기" });
async function openRefund(page: Page) {
  await page.goto("/");
  await button(page, "환불 예제 열기").click();
  await expect(button(page, "분석 실행")).toBeEnabled();
}

test("모델 편집 후 새 실행이 완료된 뒤 도착한 이전 응답을 폐기한다", async ({
  page,
}) => {
  await openRefund(page);
  const gate = await delayPacket(page);
  await button(page, "분석 실행").click();
  await gate.ready;
  await expect(button(page, "분석 실행")).toBeDisabled();
  const yaml = page.getByRole("textbox", { name: "YAML 소스" });
  const first = await yaml.inputValue();
  expect(first).toContain("cash + 3");
  await yaml.fill(first.replace("cash + 3", "cash + 1"));
  await button(page, "분석 실행").click();
  await expect(
    inspector(page).getByText("실행 #2", { exact: true }),
  ).toBeVisible();
  await expect(
    inspector(page).getByText("적용된 적 없는 조건", { exact: true }),
  ).toBeVisible();
  await gate.release();
  await expect(
    inspector(page).getByText("실행 #2", { exact: true }),
  ).toBeVisible();
  await expect(
    inspector(page).getByRole("heading", { name: "확정 결함", exact: true }),
  ).toHaveCount(0);
  await expect(button(page, "이전 실행 열기")).toHaveCount(0);
});

test("다른 프로젝트로 전환해 분석해도 지연된 환불 증거가 열리지 않는다", async ({
  page,
}) => {
  await openRefund(page);
  const gate = await delayPacket(page);
  await button(page, "분석 실행").click();
  await gate.ready;
  await button(page, "시작 화면").click();
  await page.getByRole("button", { name: /축제 VIP 초대 입장/ }).click();
  await button(page, "분석 실행").click();
  const result = inspector(page).getByRole("heading", {
    name: "도달 가능한 전체 범위에서 조건 충족",
  });
  await expect(result).toBeVisible();
  await gate.release();
  await expect(result).toBeVisible();
  await expect(
    inspector(page).getByText("실행 #1", { exact: true }),
  ).toBeVisible();
  await expect(button(page, "이전 실행 열기")).toHaveCount(0);
});

test("취소와 연결 오류가 직전 반례를 보존하며 편집 시 이전 실행의 자동 재생을 정지한다", async ({
  page,
}) => {
  await openRefund(page);
  await button(page, "분석 실행").click();
  await expect(
    inspector(page).getByText("실행 #1", { exact: true }),
  ).toBeVisible();
  const gate = await delayPacket(page);
  await button(page, "분석 실행").click();
  await gate.ready;
  await button(page, "검사 응답 대기 취소").click();
  await gate.release();
  await expect(
    inspector(page).getByText("실행 #1", { exact: true }),
  ).toBeVisible();
  await page.route(
    "**/api/v1/semantic/result?**",
    (route) => route.abort("connectionfailed"),
    { times: 1 },
  );
  await button(page, "분석 실행").click();
  await expect(inspector(page).getByRole("alert")).toContainText("백엔드 연결");
  await expect(
    inspector(page).getByText("실행 #1", { exact: true }),
  ).toBeVisible();
  await button(page, "자동 재생").click();
  await expect(button(page, "일시 정지")).toBeVisible();
  const yaml = page.getByRole("textbox", { name: "YAML 소스" });
  await yaml.fill("# 원문 수정\n" + (await yaml.inputValue()));
  await expect(
    inspector(page).getByText("이전 입력의 결과", { exact: true }),
  ).toBeVisible();
  await expect(button(page, "자동 재생")).toBeVisible();
  await expect(button(page, "일시 정지")).toHaveCount(0);
  await button(page, "동일 조건 재검증").click();
  await expect(
    inspector(page).getByText("실행 #4", { exact: true }),
  ).toBeVisible();
  await expect(
    page
      .getByRole("group", { name: "행동 타임라인" })
      .locator("button[aria-current=step]"),
  ).toContainText("cancel");
});

test("첫 분석의 대기와 연결 실패가 초기 안내와 구분되며 재시도할 수 있다", async ({
  page,
}) => {
  await openRefund(page);
  const run = button(page, "분석 실행");
  const panel = inspector(page);
  const initial = panel.getByRole("heading", { name: "분석 전" });
  await expect(initial).toBeVisible();
  let fail!: () => void;
  const pending = new Promise<void>((resolve) => {
    fail = resolve;
  });
  await page.route(
    "**/api/v1/semantic/result?**",
    async (route) => {
      await pending;
      await route.abort("connectionfailed");
    },
    { times: 1 },
  );
  await run.click();
  try {
    await expect(run).toBeDisabled();
    await expect(panel.getByRole("status")).toContainText("응답 대기 중");
    await expect(initial).toHaveCount(0);
  } finally {
    fail();
  }
  await expect(panel.getByRole("alert")).toContainText("백엔드 연결");
  await expect(page.locator(".rb-status")).toContainText("분석 실패");
  await expect(initial).toHaveCount(0);
  await run.click();
  await expect(
    panel.getByRole("heading", { name: "확정 결함", exact: true }),
  ).toBeVisible();
});
