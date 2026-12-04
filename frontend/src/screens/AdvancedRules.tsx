import type { ItemPath } from "../formYaml";
import type { RuleModel } from "../api/client";

export default function AdvancedRules({
  model,
  onChange,
}: {
  model: RuleModel;
  onChange: (v: RuleModel, removed?: ItemPath) => void;
}) {
  const paths = model.normal_paths ?? [];
  const actionIds = model.actions.map((a) => a.id);
  const first = actionIds[0] ?? "";
  const edit = (fn: (m: RuleModel) => void, removed?: ItemPath) => {
    const draft = structuredClone(model);
    fn(draft);
    onChange(draft, removed);
  };
  return (
    <>
      <h3>정상 행동 경로</h3>
      {paths.map((path, i) => (
        <fieldset data-model-path={JSON.stringify(["normal_paths", i])} key={i}>
          <legend>경로 {i + 1}</legend>
          {path.map((action, j) => (
            <div className="form-row" key={j}>
              <label>
                {j + 1}번째 행동
                <select
                  value={action}
                  onChange={(e) =>
                    edit((m) => {
                      m.normal_paths![i]![j] = e.target.value;
                    })
                  }
                >
                  {actionIds.map((id) => (
                    <option key={id}>{id}</option>
                  ))}
                </select>
              </label>
              <button
                onClick={() =>
                  edit(
                    (m) => {
                      m.normal_paths![i]!.splice(j, 1);
                    },
                    ["normal_paths", i, j],
                  )
                }
              >
                단계 삭제
              </button>
            </div>
          ))}
          <button
            disabled={!first}
            onClick={() =>
              edit((m) => {
                m.normal_paths![i]!.push(first);
              })
            }
          >
            경로에 행동 추가
          </button>
          <button
            onClick={() =>
              edit(
                (m) => {
                  m.normal_paths!.splice(i, 1);
                },
                ["normal_paths", i],
              )
            }
          >
            경로 제거
          </button>
        </fieldset>
      ))}
      <button
        disabled={!first}
        onClick={() =>
          onChange({ ...model, normal_paths: [...paths, [first]] })
        }
      >
        정상 행동 경로 추가
      </button>
    </>
  );
}
