import { useEffect, useState } from "react";
import { one, type Schemas } from "../api/client";
import { Timeline, StepDetail } from "../components/Trace";
import {
  Empty,
  ErrorBox,
  Inspector,
  Intro,
  Metric,
  Panel,
  Badge,
} from "../components/UI";
import type { ScreenProps } from "../workspace";

export default function Replay({
  selection,
  setSelection,
  revision,
  jumpToSource,
  navigate,
}: ScreenProps) {
  const [proof, setProof] = useState<Schemas["ReplayDTO"] | null>(null),
    [minimal, setMinimal] = useState(false),
    [step, setStep] = useState<Schemas["StepDTO"] | null>(null),
    [error, setError] = useState<unknown>(null);
  const id = selection.hunt?.id,
    index = selection.pairIndex;
  useEffect(() => {
    setProof(null);
    setStep(null);
    setError(null);
    if (!id || !selection.hunt?.result) return;
    const ctl = new AbortController();
    one(
      "ReplayDTO",
      `/runs/${encodeURIComponent(id)}/pairs/${index}`,
      undefined,
      ctl.signal,
    )
      .then((p) => {
        if (!ctl.signal.aborted) setProof(p);
      })
      .catch((e) => {
        if (!ctl.signal.aborted) setError(e);
      });
    return () => ctl.abort();
  }, [id, index]);
  const pair = proof && (minimal ? proof.minimal : proof.original),
    blame = proof && (minimal ? proof.minimal_blame : proof.blame);
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="ANALYSIS / PAIRED REPLAY"
          title="Exploit Replay"
          description="정상 경로와 대안 경로를 재생하고 단계별 보상 차이를 확인합니다."
          actions={
            <button onClick={() => navigate("hunter")}>탐색 목록</button>
          }
        />
        {error != null && <ErrorBox error={error} />}
        {pair && proof ? (
          <>
            <div className="action-row">
              <div className="segmented">
                <button
                  aria-pressed={!minimal}
                  onClick={() => {
                    setMinimal(false);
                    setStep(null);
                  }}
                >
                  원본 경로
                </button>
                <button
                  aria-pressed={minimal}
                  onClick={() => {
                    setMinimal(true);
                    setStep(null);
                  }}
                >
                  최소 재현
                </button>
              </div>
              <button
                onClick={() => {
                  setSelection((s) => ({ ...s, simulation: pair.alternative }));
                  navigate("graph");
                }}
              >
                대안 경로 그래프
              </button>
              {minimal && (
                <Badge tone={proof.one_minimal ? "good" : "warn"}>
                  {proof.one_minimal ? "단일 삭제 최소" : "축소 미확인"}
                </Badge>
              )}
            </div>
            <div className="compare">
              <Panel
                title="정상 경로"
                trail={
                  <span className="count">{pair.normal.steps.length}단계</span>
                }
              >
                <Timeline trace={pair.normal} onSelect={setStep} />
              </Panel>
              <Panel
                title="대안 경로"
                trail={
                  <span className="count">
                    {pair.alternative.steps.length}단계
                  </span>
                }
              >
                <Timeline trace={pair.alternative} onSelect={setStep} />
              </Panel>
            </div>
            <Panel title="Rule Blame">
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>규칙</th>
                      <th>정상</th>
                      <th>대안</th>
                      <th>차이</th>
                      <th>소스</th>
                    </tr>
                  </thead>
                  <tbody>
                    {blame?.map((row) => (
                      <tr key={row.rule_id}>
                        <td>{row.rule_id}</td>
                        <td>{row.normal}</td>
                        <td>{row.alternative}</td>
                        <td className={row.delta ? "gap" : ""}>
                          {row.delta > 0 ? "+" : ""}
                          {row.delta}
                        </td>
                        <td>
                          <button onClick={() => jumpToSource(row.line)}>
                            L{row.line}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          </>
        ) : (
          <Empty
            title={
              id && !error ? "경로 재생 준비 중" : "재현할 경로를 선택하세요"
            }
          >
            Exploit Hunter에서 경로의 재현 버튼을 누르세요.
          </Empty>
        )}
      </main>
      <Inspector>
        <h3>재현 기준</h3>
        <Metric name="규칙 SHA" value={revision.sha256.slice(0, 10)} />
        {proof && (
          <>
            <Metric name="재현 상태" value={proof.status} />
            <p>{proof.detail}</p>
          </>
        )}
        <hr />
        {step ? (
          <StepDetail step={step} />
        ) : (
          <p>
            경로의 단계를 선택하면 그때 읽은 조건과 상태 변화를 확인할 수
            있습니다.
          </p>
        )}
      </Inspector>
    </div>
  );
}
