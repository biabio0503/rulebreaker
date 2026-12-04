import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

import { buildNotices } from "./scripts/build-notices.ts";

export default defineConfig({
  plugins: [react(), buildNotices()],
  build: { license: { fileName: "THIRD_PARTY_LICENSES.md" } },
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": `http://127.0.0.1:${process.env.RULEBREAK_API_PORT || 8000}`,
    },
  },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true },
  test: {
    include: ["src/**/*.test.{ts,tsx}", "tests/unit/**/*.test.{ts,tsx}"],
  },
});
