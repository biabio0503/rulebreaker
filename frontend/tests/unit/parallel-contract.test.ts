import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020";
import { expect, test } from "vitest";
import schema from "../../../docs/parallel/analysis-result.v1.schema.json";
import normal from "../../../docs/parallel/fixtures/normal.json";
import defect from "../../../docs/parallel/fixtures/defect.json";
import deadlock from "../../../docs/parallel/fixtures/deadlock.json";
import cycle from "../../../docs/parallel/fixtures/cycle.json";
import unreachable from "../../../docs/parallel/fixtures/unreachable.json";
import components from "../../src/api/schemas.json";

const ajv = new Ajv2020({ strict: false, validateFormats: false });
ajv.addSchema(components);
const validate = ajv.compile(schema);

test.each(Object.entries({ normal, defect, deadlock, cycle, unreachable }))(
  "%s conforms to the shared schema and its local OpenAPI references",
  (_, packet) => {
    expect(validate(packet), ajv.errorsText(validate.errors)).toBe(true);
  },
);

test("rejects incompatible versions, side bindings, and invented wire values", () => {
  expect(validate({ ...normal, format: "rulebreak.analysis-result.v2" })).toBe(
    false,
  );
  expect(validate({ ...defect, reference: null })).toBe(false);
  expect(validate({ ...normal, reference: normal.candidate })).toBe(false);
  const withoutIntent = structuredClone(deadlock);
  withoutIntent.input.contract.properties = [];
  expect(validate(withoutIntent)).toBe(false);
  expect(
    validate({ ...normal, analysis: { ...normal.analysis, status: "SAFE" } }),
  ).toBe(false);
  const altered = structuredClone(defect);
  altered.finding_details[0]!.candidate_steps[0]!.execution.effects[0]!.assignment =
    ["n"];
  expect(validate(altered)).toBe(false);
});

test("validates live producer packets for all 20 defect types", () => {
  const root = new URL("../../../", import.meta.url);
  const python =
    process.env.RULEBREAK_PYTHON ??
    fileURLToPath(new URL(".venv/bin/python", root));
  const rows = execFileSync(python, ["tests/detection/produce_packets.py"], {
    cwd: fileURLToPath(root),
    encoding: "utf8",
  })
    .trim()
    .split("\n");
  const kinds = new Set<string>();
  for (const row of rows) {
    const { kind, packet } = JSON.parse(row) as {
      kind: string;
      packet: unknown;
    };
    expect(validate(packet), kind + " " + ajv.errorsText(validate.errors)).toBe(
      true,
    );
    kinds.add(kind);
  }
  expect(kinds.size).toBe(20);
});
