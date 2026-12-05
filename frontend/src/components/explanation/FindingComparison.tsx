import type { RuleModel } from "../../api/client";
import { value, type FindingDetail, type Witness } from "./evidence";
import {
  expectedText,
  resultValue,
  signed,
  stateName,
} from "./findingExplainer";

type Outcome = NonNullable<FindingDetail["expectation"]>;

function Constraint({
  model,
  out,
  measure,
}: {
  model: RuleModel;
  out: Outcome;
  measure: string;
}) {
  if (out.kind === "all" || out.kind === "any") {
    return (
      <div>
        <strong>{expectedText(model, out)}</strong>
        <ul>
          {out.children?.map((c, i) => (
            <li key={i}>
              <Constraint model={model} out={c} measure={measure} />
            </li>
          ))}
        </ul>
      </div>
    );
  }
  if (out.kind === "unavailable" || out.kind === "condition")
    return (
      <p>
        {out.reason}
        {typeof out.actual === "boolean" &&
          " 기록값으로 계산한 조건 결과 " + resultValue(model, out, out.actual)}
      </p>
    );

  const delta =
    typeof out.expected_delta === "number" &&
    typeof out.actual_delta === "number" &&
    typeof out.difference === "number";
  return (
    <table
      className="rb-values"
      aria-label={
        (out.field ? stateName(model, out.field) + " " : "") + "기대값과 실제값"
      }
    >
      {out.before != null && (
        <caption>행동 직전 {resultValue(model, out, out.before)}</caption>
      )}
      <thead>
        <tr>
          <th scope="col">
            {out.field ? stateName(model, out.field) : "검사 항목"}
          </th>
          <th scope="col">기대</th>
          <th scope="col">실제</th>
          {typeof out.difference === "number" && <th scope="col">차이</th>}
        </tr>
      </thead>
      <tbody>
        {delta && (
          <tr>
            <th scope="row">변화량</th>
            <td>{signed(out.expected_delta!)}</td>
            <td>{signed(out.actual_delta!)}</td>
            <td>{signed(out.difference!)}</td>
          </tr>
        )}
        <tr>
          <th scope="row">{out.field ? "상태값" : measure}</th>
          <td>{expectedText(model, out)}</td>
          <td>{resultValue(model, out, out.actual)}</td>
          {typeof out.difference === "number" && (
            <td>{signed(out.difference)}</td>
          )}
        </tr>
      </tbody>
    </table>
  );
}

export function FindingComparison({
  model,
  witness,
  outcome,
}: {
  model: RuleModel;
  witness: Witness;
  outcome?: Outcome | null;
}) {
  const kind = witness.condition?.kind ?? witness.kind;
  const measure =
    kind === "permission"
      ? "행동 판정"
      : kind === "action_limit"
        ? "행동 횟수"
        : kind === "terminal"
          ? "종료 여부"
          : kind === "resource_conservation" || kind === "resource_growth"
            ? "가중 합계"
            : "판정값";
  const raw =
    !outcome || outcome.kind === "unavailable" || outcome.kind === "condition";
  return (
    <section aria-label="기대 결과와 실제 결과">
      <h4>기대 결과와 실제 결과</h4>
      {outcome ? (
        <Constraint model={model} out={outcome} measure={measure} />
      ) : (
        <p>이 분석 기록에는 상태의 기대값을 추출한 근거가 없습니다.</p>
      )}
      {raw && (
        <p>
          기록된 기대 판정 <b>{value(witness.expected)}</b> · 실제 판정{" "}
          <b>{value(witness.actual)}</b>
        </p>
      )}
      {(raw || outcome?.kind === "any" || outcome?.kind === "all") &&
        witness.condition && (
          <code className="rb-expression">
            {String(witness.condition.expect)}
          </code>
        )}
    </section>
  );
}
