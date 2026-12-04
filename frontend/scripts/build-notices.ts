import { readFileSync } from "node:fs";
import type { Plugin } from "vite";

const root = new URL("../../", import.meta.url);
type BrowserPolicy = {
  browser: { modules: string[]; helpers: string[]; schema_notice: string };
};
type NoticeRecord = { texts: string[] };
type LockedPackages = { packages: Record<string, { version: string }> };
const read = (file: string) => readFileSync(new URL(file, root));

/** Ship the original notices for included modules and build-generated helpers. */
export function buildNotices(): Plugin {
  return {
    name: "rulebreak-licenses",
    apply: "build",
    generateBundle() {
      const { browser }: BrowserPolicy = JSON.parse(
        read("docs/third-party/policy.json").toString(),
      );
      const records: Record<string, NoticeRecord> = JSON.parse(
        read("docs/third-party/npm.json").toString(),
      );
      const { packages }: LockedPackages = JSON.parse(
        read("frontend/package-lock.json").toString(),
      );
      if (!/^LICENSES\/tools\/[a-zA-Z0-9.-]+$/.test(browser.schema_notice))
        throw Error("Invalid schema license path");
      const files = new Set<string>(["LICENSE", browser.schema_notice]);
      for (const name of [...browser.modules, ...browser.helpers]) {
        const version = packages["node_modules/" + name]?.version;
        if (!version) throw Error("Missing browser package " + name);
        const record = records[name + "@" + version];
        if (!record?.texts?.length)
          throw Error("Missing browser notices for " + name);
        for (const file of record.texts) {
          if (
            !file.startsWith("LICENSES/npm/") ||
            file.split("/").includes("..")
          )
            throw Error("Invalid notice path for " + name);
          files.add(file);
        }
      }
      for (const file of files) {
        this.emitFile({ type: "asset", fileName: file, source: read(file) });
      }
    },
  };
}
