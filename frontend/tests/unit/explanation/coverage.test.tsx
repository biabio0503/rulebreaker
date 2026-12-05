import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import normal from "../../../../docs/parallel/fixtures/normal.json";
import { ContractCoverage } from "../../../src/components/explanation/ContractCoverage";
import type { Coverage } from "../../../src/components/explanation/coverage";
import type { Evidence } from "../../../src/components/explanation/evidence";
import { markdown } from "../../../src/components/explanation/report";

test.each([
  ["vacuous", "완전 탐색에서 적용 가능한 상태 없음"],
  ["not_reached_within_bounds", "제한 탐색에서 적용 상태 미발견"],
  ["incomplete", "검증 불완전"],
] as const)(
  "keeps unapplied duties and cutoffs visible in both formats (%s)",
  (status, label) => {
    const report: Coverage = {
      scope_note: "높은 커버리지에서도 계약 밖 결함은 남을 수 있습니다.",
      static: {
        duties: {
          lock: { direct_actions: ["take"], read_variables: ["open"] },
        },
        unreferenced_actions: ["skip"],
        unobserved_variables: ["balance"],
        duplicate_candidates: [],
        conflict_candidates: [],
      },
      dynamic: {
        lock: {
          status,
          opportunities: 2,
          antecedent_true: 0,
          applications: 0,
          checks: 0,
          violations: 0,
          executed_actions: ["take"],
          checked_actions: [],
          checked_variables: [],
          related_state_reached: false,
        },
      },
      verified_actions: [],
      unverified_actions: ["take", "skip"],
      verified_variables: [],
      unverified_variables: ["balance", "open"],
      unapplied_contracts: ["lock"],
      additional_contract_actions: ["skip"],
      additional_contract_variables: ["balance"],
      limited_contracts: status === "vacuous" ? [] : ["lock"],
      limited_actions: [],
      limited_variables: [],
    };
    const evidence = structuredClone(normal) as Evidence;
    evidence.analysis.contract_coverage = report;
    const html = renderToStaticMarkup(<ContractCoverage report={report} />);
    const md = markdown(evidence);
    for (const output of [html, md]) {
      expect(output).toContain(label);
      expect(output).toContain(report.scope_note);
      expect(output).toContain("실제 검사");
      expect(output).toContain("0회");
      expect(output).not.toContain("실제 적용되어 검증됨");
    }
    expect(html).toContain("검증된 행동</th><td>없음</td>");
    expect(html).toContain("미검증 행동</th><td>take, skip</td>");
  },
);

test("exports unobserved inferred candidates alongside the contract verdict", () => {
  const evidence = structuredClone(normal) as Evidence;
  evidence.analysis.symmetry = {
    complete: false,
    reason: "depth_limit",
    observations: {},
    contract_status: "INCONCLUSIVE",
    candidates: [
      {
        id: "guess",
        basis: "inferred",
        source: "sibling",
        balance: 0,
        exempt_when: false,
        when: true,
        kind: "permission",
        action: "turn",
        expect: true,
      },
    ],
  };
  const md = markdown(evidence);
  for (const text of [
    "guess",
    "turn",
    "0회",
    "depth_limit",
    "INCONCLUSIVE",
    "검사 일부 완료",
  ])
    expect(md).toContain(text);
});
