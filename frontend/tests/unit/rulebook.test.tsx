import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import Rulebook from "../../src/screens/Rulebook";
import type { RuleModel } from "../../src/api/client";

test("규칙서에 차례 진행과 예외·횟수·설계 의도의 실제 조건이 나타난다", () => {
  const model: RuleModel = {
    schema_version: 1,
    id: "game",
    actors: ["A"],
    state: {},
    contribution: { work: { min: 0, max: 2, initial: 0 } },
    reward: { min: 0, max: 2, initial: 0 },
    actions: [
      {
        id: "take",
        guard: true,
        effects: [{ if: "reward < 2", add_reward: 1 }],
      },
    ],
    endpoint: true,
    terminal: false,
    normal_actions: ["take"],
    obligations: [
      {
        id: "usage",
        basis: "intent",
        when: true,
        expect: true,
        balance: 0,
        exempt_when: false,
        source: "한 사람은 한 번 가져간다.",
        kind: "action_limit",
        action: "take",
        limit: 1,
        reset_action: "pass",
      },
      {
        id: "deadline",
        basis: "intent",
        balance: 0,
        source: "기한이 있다.",
        kind: "response",
        when: "reward > 0",
        within: 2,
        expect: "work > 0",
        exempt_when: "reward == 0",
      },
    ],
  };
  const html = renderToStaticMarkup(<Rulebook model={model} />);
  for (const label of [
    "게임 진행",
    "초기 상태",
    "설계 의도",
    "최대 1회",
    "pass",
    "2수 이내",
    "면제",
    "한 사람은 한 번 가져간다.",
  ])
    expect(html).toContain(label);
  expect(html).not.toContain("&quot;reset_action&quot;");
});
