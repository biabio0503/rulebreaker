import { renderToStaticMarkup } from "react-dom/server";
import { parse } from "yaml";
import { expect, test } from "vitest";
import {
  findings,
  type Evidence,
} from "../../../src/components/explanation/evidence";
import { CounterexampleDebugger } from "../../../src/workbench/debugger/CounterexampleDebugger";
import {
  StateInspector,
  changeText,
} from "../../../src/workbench/debugger/StateInspector";
import defect from "../../../../docs/parallel/fixtures/defect.json";
import cycle from "../../../../docs/parallel/fixtures/cycle.json";
import unreachable from "../../../../docs/parallel/fixtures/unreachable.json";

function fixture(data: unknown): Evidence {
  return structuredClone(data) as Evidence;
}

function render(e: Evidence) {
  return renderToStaticMarkup(
    <CounterexampleDebugger
      e={e}
      index={0}
      model={parse(e.input.source)}
      w={findings(e)[0]!}
      jump={() => {}}
      selectRule={() => {}}
    />,
  );
}
test("selects the verifier's first violated move and shows its actual actor-specific operands", () => {
  const html = render(fixture(defect));
  expect(html).toContain("최초 위반");
  expect(html).toContain("관련 규칙 열기 · give");
  expect(html).toContain("+2");
  expect(html.match(/관측 근거/g)).toHaveLength(1);
  expect(html).toContain("변경된 변수만");
});
test("graph certificates and unmarked cycles do not acquire a fictitious violation step", () => {
  const cert = render(fixture(unreachable));
  expect(cert).toContain("도달성 인증서");
  expect(cert).not.toContain("행동 타임라인");
  expect(render(fixture(cycle))).not.toContain("최초 위반");
});
test("a mismatched receipt cannot produce a marked source location or first violation", () => {
  const e = fixture(defect);
  e.finding_details![0]!.evidence_sha256 = "wrong";
  delete findings(e)[0]!.first_violation_step;
  const html = render(e);
  expect(html).not.toContain("관련 규칙 열기");
  expect(html).not.toContain("최초 위반");
});
test("preserves scalar transitions and missing/added state in diff", () => {
  expect(changeText(false, 0)).toBe("변경");
  expect(changeText(3, 1)).toBe("-2");
  expect(changeText(0, 0)).toBe("유지");
  expect(changeText(undefined, 0)).toBe("추가");
  expect(changeText(false, undefined)).toBe("제거");
  const w = findings(fixture(defect))[0]!;
  const html = renderToStaticMarkup(
    <StateInspector atStart={false} witness={w} showObserved={false} />,
  );
  expect(html).toContain("전후 상태를 확인할 수 없습니다");
});
