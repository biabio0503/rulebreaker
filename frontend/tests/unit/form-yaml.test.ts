import { expect, test } from "vitest";
import { parse } from "yaml";
import { formYaml } from "../../src/formYaml";

test("폼에서 값을 수정해도 원본의 주석, 고급 표현, 명시한 기본값을 보존한다", () => {
  const source =
    "# design note\nid: before # title\nactors: [y, n]\nendpoint: yes\nsetup: {}\nreward: {min: 0, max: 04, initial: 0}\nactions:\n  - id: keep\n    guard: 'x and not y' # exception\n    effects: []\n";
  const base = {
    id: "before",
    actors: ["y", "n"],
    endpoint: true,
    reward: { min: 0, max: 4, initial: 0 },
    actions: [{ id: "keep", guard: "x and not y", effects: [] }],
    normal_paths: [],
  };
  expect(formYaml(source, base, { ...base, id: "after" })).toBe(
    source.replace("id: before", "id: after"),
  );
  const next = { ...base, id: "after", reward: { ...base.reward, initial: 1 } };
  const result = formYaml(source, base, next);
  for (const text of [
    "# design note",
    "# title",
    "# exception",
    "setup: {}",
    "'x and not y'",
  ])
    expect(result).toContain(text);
  expect(parse(result, { version: "1.1" })).toEqual({
    id: "after",
    actors: ["y", "n"],
    endpoint: true,
    setup: {},
    reward: next.reward,
    actions: next.actions,
  });
});

test("행동의 순서를 바꾸거나 삭제할 때 보존할 항목의 주석도 같이 이동한다", () => {
  const text =
    "actions:\n  - id: first # first note\n    effects: []\n  - id: second # second note\n    effects: []\n  - id: third # third note\n    effects: []\n";
  const actions = ["first", "second", "third"].map((id) => ({
    id,
    effects: [],
  }));
  const next = {
    actions: [actions[2], { ...actions[1], effects: [{ add_reward: 1 }] }],
  };
  const result = formYaml(text, { actions }, next);
  expect(result).not.toContain("first note");
  expect(result).toContain("id: third # third note");
  expect(result).toContain("id: second # second note");
  expect(parse(result)).toEqual(next);
});

test("같은 값을 가진 두 효과 중 실제로 남긴 행의 주석을 보존한다", () => {
  const source =
    "effects:\n  - {add_reward: 1} # first\n  - {add_reward: 1} # second\n";
  const effect = { add_reward: 1 };
  const after = { effects: [effect] };
  const result = formYaml(source, { effects: [effect, effect] }, after, [
    "effects",
    0,
  ]);
  expect(result).toContain("# second");
  expect(result).not.toContain("# first");
  expect(parse(result)).toEqual(after);
});

test("PyYAML 예약 토큰과 줄 구분 문자가 입력한 문자열로 남는다", () => {
  const base = { name: "old" };
  const imported = "name: old\n";
  for (const value of ["<<", "=", "a\u0085b", "a\u007fb"]) {
    const inline = formYaml(imported, base, { name: value });
    const expanded = formYaml(imported, base, { name: value, parts: [value] });
    for (const source of [inline, expanded]) {
      expect(source).not.toContain("\u0085");
      expect(source).not.toContain("\u007f");
      expect(source).toContain(
        value.startsWith("a") ? "\\u00" : JSON.stringify(value),
      );
      expect(parse(source).name).toBe(value);
    }
  }
});

test("편집하지 않은 원문은 바이트 그대로 반환한다", () => {
  const base = { id: "test" };
  expect(formYaml("id:   test\n", base, { ...base })).toBe("id:   test\n");
});
