import type { Schemas } from "../../api/client";
import { moveText, type Jump } from "./evidence";
import { SourceLinks } from "./TracePlayer";

export function CauseDetails({
  result,
  jump,
  goldensCount,
}: {
  result: Schemas["CauseAnalysis"];
  jump: Jump;
  goldensCount: number;
}) {
  return (
    <section aria-label="원인 검산 결과">
      <p>
        최초 위반 ·{" "}
        {result.first_violation_step == null
          ? "수순 위치 미확정"
          : result.first_violation_step + "수"}
      </p>
      <h5>위반을 관측한 규칙 위치</h5>
      <SourceLinks items={result.observation_sites} jump={jump} />
      <p>
        직접 행동 ·{" "}
        {result.direct_move ? moveText(result.direct_move) : "직접 행동 없음"}
      </p>
      <p>
        선행 상태를 만든 행동 ·{" "}
        {result.predecessors.map(moveText).join(" → ") || "확인된 행동 없음"}
      </p>
      <h5>수정할 원인 규칙 후보</h5>
      <SourceLinks items={result.candidates} jump={jump} />
      <h5>개입 범위 안에서 검산한 최소 원인 집합</h5>
      {result.minimal_sets.length ? (
        <ol>
          {result.minimal_sets.map((group, i) => (
            <li key={i}>
              {result.minimal_sets.length > 1 && (
                <strong>대안 {i + 1} · </strong>
              )}
              {group.length > 1 && "함께 바꾸는 규칙 · "}
              <SourceLinks items={group} jump={jump} />
            </li>
          ))}
        </ol>
      ) : (
        <p>검산된 최소 집합 없음</p>
      )}
      <p>
        {result.complete ? "개입 검사 완료" : "개입 검사 제한"} · 검사한 개입{" "}
        {result.interventions_tested}개 · 보호 시나리오{" "}
        {result.protected_checked}개
      </p>
      {goldensCount === 0 && (
        <p>
          사용자가 지정한 정상 시나리오 0개 · 해당 시나리오에 대한 보존 근거
          없음.
        </p>
      )}
      <p>최소성의 적용 범위 · {result.scope}</p>
      {!!result.interventions?.length && (
        <details>
          <summary>검산한 규칙 변경과 계약 검사량</summary>
          <ol>
            {result.interventions.map((intervention, i) => (
              <li key={i}>
                <ul>
                  {intervention.edits.map((edit) => (
                    <li key={JSON.stringify(edit.path)}>
                      <code>{edit.path.join(".")}</code>
                      {" · "}
                      <code>{JSON.stringify(edit.before)}</code>
                      {" → "}
                      <code>{JSON.stringify(edit.after)}</code>
                    </li>
                  ))}
                </ul>
                보호 시나리오 {intervention.protected_scenarios}개 · 계약 상태{" "}
                {intervention.contract_states}개 · 전이 시도{" "}
                {intervention.contract_transitions}회
              </li>
            ))}
          </ol>
        </details>
      )}
    </section>
  );
}
