// Dedicated local ports let other worktrees keep their Playwright servers running.
import { resolve } from "node:path";
import base from "../../../../../frontend/playwright.config";

const frontend = resolve(__dirname, "../../../../../frontend");
if (!process.env.RULEBREAK_DB_PATH) throw new Error("Supply a temporary database path.");
export default {
  ...base,
  testDir: resolve(frontend, "tests/e2e"),
  outputDir: resolve(frontend, "test-results"),
  use: { ...base.use, baseURL: "http://127.0.0.1:5173" },
  webServer: [
    {
      cwd: frontend,
      command: "../.venv/bin/python -m uvicorn rulebreak.api.main:app --host 127.0.0.1 --port 8233",
      url: "http://127.0.0.1:8233/api/v1/health",
      reuseExistingServer: false,
    },
    {
      cwd: frontend,
      command: "npm run dev -- --host 127.0.0.1 --port 5173 --strictPort",
      env: { RULEBREAK_API_PORT: "8233" },
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
    },
  ],
};
