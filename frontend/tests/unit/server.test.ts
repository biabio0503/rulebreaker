import { expect, test } from "vitest";
import config from "../../vite.config";

test("development server only binds loopback and forwards local API requests", () => {
  expect(config.server?.host).toBe("127.0.0.1");
  expect(config.server?.proxy?.["/api"]).toBe("http://127.0.0.1:8000");
});
