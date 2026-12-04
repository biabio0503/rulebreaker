import { expect, test } from "vitest";
import { readProblem, record } from "../../src/api/transport";

test("project conflicts and compiler diagnostics keep corrective evidence", () => {
  const e = readProblem(400, {
    code: "INVALID_RULE",
    message: "Unknown variable",
    path: ["actions", 2, "guard"],
    details: { line: 7, column: 12 },
    request_id: "req-45",
  });
  expect(e).toMatchObject({
    status: 400,
    code: "INVALID_RULE",
    line: 7,
    column: 12,
    path: ["actions", 2, "guard"],
    requestId: "req-45",
  });
});
test("transport handles a non-JSON failure without claiming success", () => {
  expect(readProblem(503, null)).toMatchObject({
    code: "HTTP_ERROR",
    status: 503,
  });
  expect(() => record([])).toThrow();
});

test("generated project response validator rejects incompatible wire types", async () => {
  const { decode } = await import("../../src/api/client");
  const row = {
    id: "p",
    name: "출석 정책",
    head_id: null,
    created_at: "2026-12-04T10:00:00Z",
  };
  expect(decode("Project", row)).toEqual(row);
  expect(() => decode("Project", { ...row, head_id: 42 })).toThrow("계약");
});
