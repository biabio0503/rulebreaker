import { useState } from "react";
import { one, type Schemas } from "../../api/client";
import { ErrorBox } from "../UI";
import { moveText, value, type Evidence } from "./evidence";
import { decisionText, observationBasis, observationLimitText } from "./labels";

export type StateObservation = NonNullable<
  Schemas["SemanticReport"]["state_observations"]
>[number];

function ObservationDetail({
  item,
  evidence,
}: {
  item: StateObservation;
  evidence: Evidence;
}) {
  const [replay, setReplay] = useState<Schemas["ObservationReplay"]>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const moves = item.moves ?? [];
  const referenceMoves = item.reference_moves ?? [];
  const readMoves = item.read_moves ?? [];
  const hasRead = readMoves.length > moves.length;
  const path = hasRead ? readMoves : moves;
  const referencePath = hasRead
    ? (item.reference_read_moves ?? [])
    : referenceMoves;
  async function run() {
    setBusy(true);
    setError(null);
    try {
      setReplay(
        await one("ObservationReplay", "/semantic/observation-replay", {
          ...evidence.input,
          candidate_hash: evidence.analysis.candidate_hash,
          reference_hash: evidence.analysis.reference_hash,
          observation: item,
        }),
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="ex-trace">
      <p>
        {observationBasis[item.basis]} ·{" "}
        {moves.length ? `${moves.length}수에서 관찰` : "행동 전 관찰"}
      </p>
      <table className="board-observed">
        <caption>관찰 시점의 판본별 상태</caption>
        <thead>
          <tr>
            <th>판본</th>
            <th>주체 / 상태</th>
            <th>행동 결과</th>
            <th>이전 값</th>
            <th>이후 값</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th>분석 규칙</th>
            <td>
              {item.actor} / {item.candidate_field}
            </td>
            <td>{decisionText(item.candidate_allowed)}</td>
            <td>{value(item.candidate_before)}</td>
            <td>{value(item.candidate_after)}</td>
          </tr>
          <tr>
            <th>정상 기준</th>
            <td>
              {item.reference_actor} / {item.field}
            </td>
            <td>{decisionText(item.reference_allowed)}</td>
            <td>{value(item.reference_before)}</td>
            <td>{value(item.reference_after)}</td>
          </tr>
        </tbody>
      </table>
      {!!Object.keys(item.context ?? {}).length && (
        <p>
          두 판본에서 같았던 행동 전 조건 ·{" "}
          {Object.entries(item.context ?? {})
            .map(([field, v]) => field + " = " + value(v))
            .join(", ")}
        </p>
      )}
      {!!item.read_by?.length && (
        <p>이 상태를 읽은 규칙 · {item.read_by.join(", ")}</p>
      )}
      {!!path.length && (
        <table className="board-observed">
          <caption>관찰 수순{hasRead && "과 후속 판독"}</caption>
          <thead>
            <tr>
              <th>수</th>
              <th>분석 규칙의 행동</th>
              <th>정상 기준의 행동</th>
            </tr>
          </thead>
          <tbody>
            {path.map((move, i) => (
              <tr key={i}>
                <th>
                  {i + 1}
                  {i + 1 === moves.length
                    ? " · 상태 관찰"
                    : hasRead && i + 1 === path.length
                      ? " · 후속 판독"
                      : ""}
                </th>
                <td>{moveText(move)}</td>
                <td>{referencePath[i] && moveText(referencePath[i]!)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <button onClick={() => void run()} disabled={busy}>
        {busy ? "재생 중…" : "두 판본에서 관찰 수순 재생"}
      </button>
      {error != null && <ErrorBox error={error} />}
      {replay && (
        <>
          <p role="status">
            {replay.matched
              ? "두 판본에서 기록한 수순으로 상태값과 허용·거부 결과를 재현했습니다."
              : "재생한 값이 관찰 기록과 다릅니다."}
          </p>
          <table className="board-observed">
            <caption>재생한 두 판본의 상태 변화</caption>
            <thead>
              <tr>
                <th>수</th>
                <th>분석 규칙</th>
                <th>정상 기준</th>
              </tr>
            </thead>
            <tbody>
              {replay.candidate.map((s, i) => (
                <tr key={i}>
                  <th>{i === 0 ? "초기" : i}</th>
                  {[s, replay.reference[i]].map((step, side) => (
                    <td key={side}>
                      {step && (
                        <>
                          {decisionText(step.allowed)} · {value(step.before)} →{" "}
                          {value(step.after)}
                        </>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}

export function StateObservations({ evidence }: { evidence: Evidence }) {
  const items = evidence.analysis.state_observations ?? [];
  const [index, setIndex] = useState(0);
  const item = items[index];
  const limits = evidence.analysis.state_observation_limits ?? [];
  if (!item && !limits.length) return null;
  return (
    <section aria-label="추가로 관찰된 상태 차이">
      <h4>추가로 관찰된 상태 차이</h4>
      {!!limits.length && <p role="status">{observationLimitText(limits)}</p>}
      {item && (
        <>
          <label>
            관찰 기록 {items.length}개
            <select
              value={index}
              onChange={(event) => setIndex(Number(event.target.value))}
            >
              {items.map((row, i) => (
                <option key={i} value={i}>
                  {i + 1}. {row.reference_actor} / {row.field} ·{" "}
                  {row.moves?.length ?? 0}수 ·{" "}
                  {row.moves.at(-1)?.action ?? observationBasis[row.basis]}
                  {Object.entries(row.context ?? {})
                    .map(([field, v]) => " · " + field + " = " + value(v))
                    .join("")}
                </option>
              ))}
            </select>
          </label>
          <ObservationDetail key={index} evidence={evidence} item={item} />
        </>
      )}
    </section>
  );
}
