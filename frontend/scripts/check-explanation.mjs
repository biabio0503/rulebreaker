// Read product packets only. The independent verifier checks the values and prefixes
// before this presentation check. A rendered match is evidence of faithful display.
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { parse } from "yaml";
import { createServer } from "vite";

const [inputFile, checkout] = process.argv.slice(2);
if (!inputFile)
  throw new Error(
    "Pass a Studio packet NDJSON file (optionally gzip) and an optional frontend checkout.",
  );
const root = checkout
  ? resolve(checkout)
  : fileURLToPath(new URL("../", import.meta.url));
const server = await createServer({
  root,
  configFile: false,
  appType: "custom",
  server: { middlewareMode: true, hmr: false, ws: false, watch: null },
  logLevel: "error",
});
const counts = {};
let packets = 0,
  findings = 0;
function check(name, ok) {
  const tally = (counts[name] ??= { passed: 0, checked: 0 });
  tally.checked++;
  if (ok) tally.passed++;
}
const entities = {
  "&lt;": "<",
  "&gt;": ">",
  "&quot;": '"',
  "&amp;": "&",
  "&#x27;": "'",
};
const plain = (s) =>
  s
    .replace(/<[^>]*>/g, "")
    .replace(/&(?:lt|gt|quot|amp|#x27);/g, (e) => entities[e]);

try {
  const { AnalysisResults } = await server.ssrLoadModule(
    "/src/components/explanation/AnalysisResults.tsx",
  );
  const { markdown } = await server.ssrLoadModule(
    "/src/components/explanation/report.ts",
  );
  const bytes = readFileSync(inputFile);
  const input = (
    inputFile.endsWith(".gz") ? gunzipSync(bytes) : bytes
  ).toString("utf8");
  for (const line of input.trimEnd().split("\n")) {
    const packet = JSON.parse(line);
    packets++;
    const model = parse(packet.input.source, { version: "1.1" });
    const report = packet.analysis;
    for (const [i, w] of report.findings.entries()) {
      findings++;
      // The actual UI selects its first finding on load. Show each original finding
      // with its own hash, sidecar and context, keeping the original packet inputs.
      const evidence = {
        ...packet,
        analysis: {
          ...report,
          findings: [w],
          witness: w,
          evidence_hashes: [report.evidence_hashes[i]],
          impacts: [report.impacts[i]],
          reference_context: [report.reference_context?.[i] ?? {}],
        },
        finding_details: [packet.finding_details[i]],
      };
      const html = renderToStaticMarkup(
        createElement(AnalysisResults, {
          evidence,
          model,
          jump: () => {},
          replay: async () => false,
        }),
      );
      const article =
        html.match(/<article\b[^>]*>([\s\S]*?)<\/article>/)?.[1] ?? "";
      const text = plain(
        article.match(
          /<h5>이 반례에서 관측한 발생 조건<\/h5><p>(.*?)<\/p>/s,
        )?.[1] ?? "",
      );
      const md = markdown(evidence, model);
      // Markdown encloses the entire explanation in a variable-width code fence.
      const sameText = !!text && md.includes(text);
      check("same_observation_in_screen_and_markdown", sameText);
      const n = w.moves.length;
      if (w.certificate) {
        check(
          "graph_certificate",
          html.includes(w.certificate.digest) &&
            md.includes(w.certificate.digest) &&
            text.includes(w.certificate.members + "개") &&
            text.includes(w.certificate.edges + "개"),
        );
        continue;
      }
      const onset = packet.finding_details[i].violation_step;
      let firstPrefix = false;
      if (onset != null) {
        const option = article.match(
          new RegExp(
            '<option value="' + onset + '"(?: selected="")?>(.*?)</option>',
            "s",
          ),
        );
        const label =
          w.certainty === "CONFIRMED" ? "최초 위반 관측" : "최초 차이 관측";
        firstPrefix = !!option?.[1].includes(label);
        check("first_prefix_in_player", firstPrefix);
      }
      const at = n === 0 ? "초기 상태" : n + "수";
      const statement = text.split("에서 관측했습니다. ").at(-1);
      const endpoint =
        n === 0
          ? statement.startsWith(at)
          : statement.startsWith(at + " 직후") ||
            statement.startsWith(at + " 시도");
      const observation =
        w.kind === "deadlock"
          ? text.includes("선택 " + w.observed.tested_choices + "개") &&
            text.includes("합법 후속 상태가 없었습니다")
          : text.includes(w.actor + " 관점에서 " + w.property_id) &&
            (text.includes(
              "기대값은 " +
                JSON.stringify(w.expected) +
                ", 관측값은 " +
                JSON.stringify(w.actual) +
                "입니다.",
            ) ||
              text.includes(
                "기준 판본 값은 " +
                  JSON.stringify(w.expected) +
                  ", 분석 판본 값은 " +
                  JSON.stringify(w.actual) +
                  "입니다.",
              ));
      check("endpoint_values_or_deadlock", observation);
      check("endpoint_attached_to_correct_prefix", endpoint && observation);
      if (w.certainty === "CONFIRMED")
        check(
          "confirmed_endpoint_attached_to_correct_prefix",
          endpoint && observation,
        );
      const cond = w.condition;
      const applicable =
        !cond ||
        ((cond.when === true ||
          cond.when === undefined ||
          text.includes("적용 조건 " + JSON.stringify(cond.when))) &&
          (!cond.action || text.includes("검사 행동 " + cond.action)) &&
          (!Object.keys(cond.params ?? {}).length ||
            text.includes("매개변수 조건 " + JSON.stringify(cond.params))));
      const operandsRequired =
        cond?.kind === "invariant" && Object.keys(w.observed).length > 0;
      const operands =
        !operandsRequired ||
        Object.entries(w.observed).every(([name, v]) =>
          text.includes(name + " = " + JSON.stringify(v)),
        );
      if (cond) check("declared_when_action_parameters", applicable);
      if (operandsRequired)
        check("invariant_operand_values_in_observation_sentence", operands);
      if (w.certainty === "CONFIRMED") {
        const deadlockDetails =
          w.kind !== "deadlock" ||
          plain(article).includes(
            "기대 " +
              JSON.stringify(w.expected) +
              " · 관측 " +
              JSON.stringify(w.actual) +
              " · 관측 주체 " +
              w.actor,
          );
        check(
          "confirmed_occurrence_complete",
          sameText &&
            firstPrefix &&
            endpoint &&
            observation &&
            deadlockDetails &&
            applicable &&
            operands,
        );
      }
      if (w.counterfactual_causes?.length) {
        const section =
          article.match(
            /<h5>종점 차이를 해소한 규칙<\/h5><p>.*?<\/p><ol>(.*?)<\/ol>/s,
          )?.[1] ?? "";
        const groups = [...section.matchAll(/<li>(.*?)<\/li>/gs)].map((m) =>
          plain(m[1]),
        );
        check(
          "counterfactual_group_boundaries",
          groups.length === w.counterfactual_causes.length &&
            groups.every((g, j) =>
              w.counterfactual_causes[j].every((loc) =>
                g.includes(loc.path.join(".")),
              ),
            ) &&
            md.includes("종점 차이를 해소한 규칙"),
        );
      } else if (w.causes.length) {
        check(
          "unverified_paths_labeled_candidates",
          article.includes("<h5>원인 후보</h5>") &&
            md.includes("- 원인 후보 ·"),
        );
      }
    }
  }
  console.log(JSON.stringify({ packets, findings, counts }, null, 2));
  if (!checkout && Object.values(counts).some((t) => t.passed !== t.checked))
    process.exitCode = 1;
} finally {
  await server.close();
}
