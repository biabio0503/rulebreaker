export const stoneRules = `schema_version: 1
id: stone-pile
actors: [player]
state:
  pile_1: {type: int, scope: shared, min: 0, max: 7, initial: 7}
reward: {min: 0, max: 7, initial: 0}
contribution: {plays: {min: 0, max: 7, initial: 0}}
actions:
  - id: take_one
    guard: pile_1 >= 1
    effects: [{set: pile_1, value: pile_1 - 1}]
  - id: take_three
    guard: pile_1 >= 3
    effects: [{set: pile_1, value: pile_1 - 3}]
normal_actions: [take_one, take_three]
terminal: pile_1 == 0
`;
