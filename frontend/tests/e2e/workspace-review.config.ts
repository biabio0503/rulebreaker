import { defineConfig } from "@playwright/test";
import { fileURLToPath } from "node:url";
import base from "../../playwright.config";

const frontend = fileURLToPath(new URL("../../", import.meta.url));
const servers = Array.isArray(base.webServer) ? base.webServer : [];

export default defineConfig({
  ...base,
  testDir: ".",
  testMatch: /workspace-.*\.spec\.ts/,
  outputDir: fileURLToPath(
    new URL("../../test-results/workspace-review", import.meta.url),
  ),
  webServer: servers.map((server) => ({ ...server, cwd: frontend })),
  projects: [
    ...(base.projects ?? []),
    { name: "desktop-1920", use: { viewport: { width: 1920, height: 1080 } } },
  ],
});
