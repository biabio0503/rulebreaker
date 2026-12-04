import { useRef, useState } from "react";
import { one, type Revision, type Schemas } from "../api/client";
import { Badge, ErrorBox, Panel } from "../components/UI";

export default function DraftPanel({
  revision,
  onApply,
  onCancel,
}: {
  revision: Revision | null;
  onApply: (source: string) => void;
  onCancel: () => void;
}) {
  const [text, setText] = useState(""),
    [consent, setConsent] = useState(false),
    [result, setResult] = useState<Schemas["Suggestions"] | null>(null),
    [chosen, setChosen] = useState(""),
    [scenario, setScenario] = useState("example"),
    [comparison, setComparison] = useState<Schemas["Comparison"] | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(null);
  const version = useRef(0);
  const clear = () => {
    version.current++;
    setResult(null);
    setComparison(null);
    setChosen("");
    setError(null);
  };
  const generate = async () => {
    clear();
    setBusy(true);
    const n = version.current;
    try {
      const value = await one("Suggestions", "/draft", {
        text,
        provider: consent ? "ollama" : "template",
        allow_local_model: consent,
      });
      if (version.current === n) setResult(value);
    } catch (e) {
      if (version.current === n) setError(e);
    } finally {
      setBusy(false);
    }
  };
  const picked = result?.candidates.find((c) => c.id === chosen);
  const [left, right] = result?.candidates || [];
  const golden = revision?.goldens.find((g) => g.id === scenario);
  const moves = golden
    ? golden.actions.map((m) =>
        typeof m === "string"
          ? {
              actor: golden.actor || revision?.ast.actors[0] || "",
              action: m,
              params: {},
            }
          : m,
      )
    : left?.example_actions || [];
  const compare = async () => {
    if (!left || !right) return;
    setBusy(true);
    setError(null);
    const n = version.current;
    try {
      const v = await one("Comparison", "/interpretations/compare", {
        left: left.source,
        right: right.source,
        moves,
      });
      if (version.current === n) setComparison(v);
    } catch (e) {
      if (version.current === n) setError(e);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Panel
      title="자연어 규칙 초안"
      trail={
        <Badge tone="cyan">{consent ? "로컬 모델" : "오프라인 템플릿"}</Badge>
      }
    >
      <div className="draft-form inset">
        <label className="field">
          규칙 문장
          <textarea
            rows={3}
            maxLength={4000}
            placeholder="출석할 때마다 10점, 첫 출석에 보너스 20점"
            value={text}
            onChange={(e) => {
              clear();
              setText(e.target.value);
            }}
          />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => {
              clear();
              setConsent(e.target.checked);
            }}
          />
          이 문장을 설정된 로컬 Ollama 모델로 보내기
        </label>
        <div className="action-row">
          <button
            className="primary"
            disabled={busy || !text.trim()}
            onClick={() => void generate()}
          >
            {busy ? "처리 중…" : "초안 생성"}
          </button>
          <button onClick={onCancel}>수동 편집으로 돌아가기</button>
        </div>
        {error != null && <ErrorBox error={error} />}
        {result && (
          <div aria-live="polite">
            <p>{result.message}</p>
            {result.questions.map((q, i) => (
              <p key={i}>{q}</p>
            ))}
            {!!result.clarification_clauses?.length && (
              <fieldset>
                <legend>원문에 추가할 규칙 선택</legend>
                <div className="action-row">
                  {result.clarification_clauses.map((clause) => {
                    const revised = result.text.trimEnd() + "\n" + clause;
                    return (
                      <button
                        key={clause}
                        disabled={busy || revised.length > 4000}
                        onClick={() => {
                          clear();
                          setText(revised);
                        }}
                      >
                        {clause}
                      </button>
                    );
                  })}
                </div>
              </fieldset>
            )}
            {result.candidates.length > 0 && (
              <fieldset>
                <legend>적용할 해석 선택</legend>
                {result.candidates.map((c) => (
                  <label className="pick" key={c.id}>
                    <input
                      type="radio"
                      name="candidate"
                      checked={chosen === c.id}
                      onChange={() => setChosen(c.id)}
                    />
                    <strong>{c.label}</strong>
                    <small>{c.sha256.slice(0, 9)}</small>
                  </label>
                ))}
              </fieldset>
            )}
            {left && right && (
              <>
                <label className="field">
                  해석 비교 경로
                  <select
                    value={scenario}
                    onChange={(e) => {
                      setScenario(e.target.value);
                      setComparison(null);
                      version.current++;
                    }}
                  >
                    <option value="example">초안 예제 경로</option>
                    {revision?.goldens.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.id}
                      </option>
                    ))}
                  </select>
                </label>
                <small className="mono">
                  {moves.map((m) => m.action).join(" → ")}
                </small>
                <div className="action-row">
                  <button onClick={() => void compare()} disabled={busy}>
                    두 해석 비교
                  </button>
                </div>
              </>
            )}
            {comparison && (
              <div className="comparison-result">
                <Badge tone={comparison.first_divergence ? "warn" : "cyan"}>
                  {!comparison.comparable
                    ? "비교 불가"
                    : comparison.first_divergence
                      ? `첫 차이 · ${comparison.first_divergence}단계`
                      : "경로 일치"}
                </Badge>
                <p>{comparison.reason}</p>
                {comparison.left && comparison.right && (
                  <div className="compare">
                    {[
                      [left?.label, comparison.left],
                      [right?.label, comparison.right],
                    ].map((item, i) => {
                      const trace =
                        i === 0 ? comparison.left : comparison.right;
                      return (
                        <div key={i}>
                          <strong>{String(item[0])}</strong>
                          {Object.entries(trace?.final || {}).map(
                            ([actor, s]) => (
                              <p key={actor}>
                                {actor} · 보상 {s.reward}점
                              </p>
                            ),
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
            {picked && (
              <details>
                <summary>원문 매핑과 후보 YAML</summary>
                {picked.mapping.map((m, i) => (
                  <div className="mapping" key={i}>
                    <q>
                      {Array.from(result.text).slice(m.start, m.end).join("")}
                    </q>
                    <code>{m.field}</code>
                  </div>
                ))}
                <pre className="code-view">{picked.source}</pre>
              </details>
            )}
            {result.candidates.length > 0 && (
              <button
                className="primary"
                disabled={!picked || busy}
                onClick={() => picked && onApply(picked.source)}
              >
                선택한 초안을 편집기에 반영
              </button>
            )}
          </div>
        )}
      </div>
    </Panel>
  );
}
