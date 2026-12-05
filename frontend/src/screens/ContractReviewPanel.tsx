import { useEffect, useRef, useState } from "react";
import { one, type Schemas } from "../api/client";
import { ErrorBox } from "../components/UI";
import { downloadText } from "../download";

type Review = Schemas["ContractReview"];

export function ContractReviewPanel({
  body,
  apply,
}: {
  body: Schemas["SemanticInput"];
  apply: (receipt: Schemas["ContractAdoption"]) => void;
}) {
  const [review, setReview] = useState<Review>();
  const [inspect, setInspect] = useState(false);
  const [busy, setBusy] = useState(false);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<unknown>();
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);

  async function run(token?: string) {
    const ctl = new AbortController();
    active.current = ctl;
    setBusy(true);
    setError(undefined);
    try {
      if (token) {
        const receipt = await one(
          "ContractAdoption",
          "/semantic/contracts/adopt",
          { ...body, token, reason },
          ctl.signal,
        );
        if (!ctl.signal.aborted) apply(receipt);
      } else {
        const packet = await one(
          "ContractReview",
          "/semantic/contracts/review",
          { ...body, check_risks: inspect },
          ctl.signal,
        );
        if (!ctl.signal.aborted) setReview(packet);
      }
    } catch (e) {
      if (!ctl.signal.aborted) setError(e);
    } finally {
      if (!ctl.signal.aborted) setBusy(false);
    }
  }
  return (
    <details className="search-settings">
      <summary>계약 보강 제안</summary>
      <fieldset disabled={busy}>
        <label>
          <input
            type="checkbox"
            checked={inspect}
            onChange={(e) => {
              setInspect(e.target.checked);
              setReview(undefined);
            }}
          />
          제안의 잠재 위험도 검사
        </label>
        <button onClick={() => void run()}>현재 계약 검토</button>
        {review && (
          <>
            <p role="status">채택 가능한 제안 {review.suggestions.length}개</p>
            {review.risk_check && (
              <p>
                잠재 위험 탐색 · {review.risk_check.search_extent} ·{" "}
                {review.risk_check.reason} · 상태 {review.risk_check.states}개
              </p>
            )}
            {review.suggestions.length > 0 && (
              <label>
                채택 이유
                <input
                  maxLength={500}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>
            )}
            {review.suggestions.map((s) => (
              <section key={s.token}>
                <h4>
                  {s.original.action} → {s.proposed.action}
                </h4>
                <p>{s.rationale}</p>
                <p>{s.exception}</p>
                <dl>
                  <dt>원래 계약 · {s.original.id}</dt>
                  <dd>
                    {s.original.source} · {String(s.original.when)} →{" "}
                    {String(s.original.expect)}
                  </dd>
                  <dt>제안 · {s.proposed.kind}</dt>
                  <dd>
                    {String(s.proposed.when)} → {String(s.proposed.expect)}
                  </dd>
                  <dt>주체·인자</dt>
                  <dd>
                    {s.proposed.actor ?? "전체"} ·{" "}
                    {JSON.stringify(s.proposed.params ?? {})}
                  </dd>
                </dl>
                {review.risk_check?.findings
                  .filter((w) => w.property_id === s.proposed.id)
                  .map((w, index) => (
                    <details key={index}>
                      <summary>
                        잠재 위험 · {w.actor} · {w.first_violation_step}수 반례
                      </summary>
                      <pre>
                        {JSON.stringify(
                          {
                            moves: w.moves,
                            expected: w.expected,
                            actual: w.actual,
                            observed: w.observed,
                            trace: w.trace,
                          },
                          null,
                          2,
                        )}
                      </pre>
                    </details>
                  ))}
                <button
                  disabled={!reason.trim()}
                  onClick={() => void run(s.token)}
                >
                  {s.proposed.action} 계약 채택
                </button>
              </section>
            ))}
            {review.notes.map((n, i) => (
              <p key={i}>
                <strong>
                  {n.kind === "LOGICAL_CONSEQUENCE"
                    ? "논리적 귀결"
                    : "설계 확인"}
                </strong>{" "}
                · {n.targets.join(", ")} · {n.text}
              </p>
            ))}
            <button
              onClick={() =>
                downloadText(
                  "contract-review.json",
                  JSON.stringify(review, null, 2),
                  "application/json",
                )
              }
            >
              검토 결과 내보내기
            </button>
          </>
        )}
      </fieldset>
      {busy && <p role="status">계약 검토 중…</p>}
      {error != null && <ErrorBox error={error} />}
    </details>
  );
}
