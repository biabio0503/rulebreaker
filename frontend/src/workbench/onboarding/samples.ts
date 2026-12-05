import { stringify } from "yaml";
import refundModel from "../../../../docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p25092fcbf8.json";
import refundIntent from "../../../../docs/optimization/2026-12-05/phase9-event-benchmark/inputs/contracts/p25092fcbf8.json";
import vipModel from "../../../../docs/optimization/2026-12-05/phase9-event-benchmark/inputs/models/p6f38a4f2e4.json";
import vipIntent from "../../../../docs/optimization/2026-12-05/phase9-event-benchmark/inputs/contracts/p6f38a4f2e4.json";
import { one } from "../../api/client";
export const samples = {
  refund: {
    name: "행사 참가비 환불",
    model: refundModel,
    intent: refundIntent,
  },
  vip: { name: "축제 VIP 초대 입장", model: vipModel, intent: vipIntent },
};
export type SampleId = keyof typeof samples;
export async function loadSample(id: SampleId) {
  const sample = samples[id];
  const source = stringify(sample.model, { version: "1.1", lineWidth: 0 });
  const intent = await one("IntentFile", "/semantic/intent-file", {
    source,
    intent_source: JSON.stringify({ properties: sample.intent }),
  });
  return {
    body: { name: sample.name, source },
    seed: {
      contract: {
        mode: "intent" as const,
        properties: intent.properties,
        include_rule_checks: intent.include_rule_checks,
        bounds: { depth: 24, states: 12000, transitions: 1000000, seconds: 3 },
      },
    },
  };
}
