import { useMemo } from "react";
import { analysisStatus, labels } from "../../components/explanation/labels";
import { coverageStatuses } from "../../components/explanation/coverage";
import type { Execution } from "../context";
import { changedLines, compareExecutions, stableKey } from "./compare";

export function SourceDiff({
  before,
  after,
}: {
  before: string;
  after: string;
}) {
  const diff = useMemo(() => changedLines(before, after), [before, after]);
  if (!diff.removed.length && !diff.added.length) return <p>원문 동일</p>;
  return (
    <details className="rb-diff">
      <summary>YAML 변경 구간 · {diff.line}행부터</summary>
      <pre>
        <del>{diff.removed.map((line) => "- " + line).join("\n")}</del>
        {"\n"}
        <ins>{diff.added.map((line) => "+ " + line).join("\n")}</ins>
      </pre>
    </details>
  );
}

export function ExecutionComparison({
  before,
  after,
}: {
  before: Execution;
  after: Execution;
}) {
  const comparison = useMemo(
    () => compareExecutions(before.packet, after.packet),
    [before, after],
  );
  const report = after.packet.analysis;
  return (
    <section className="rb-comparison" aria-label="실행 비교">
      <h3>
        재검증 비교 · #{before.id} → #{after.id}
      </h3>
      <p>
        {comparison.comparable
          ? "동일 계약·탐색 조건"
          : "계약 또는 탐색 조건 변경"}
      </p>
      <p>
        이전 {analysisStatus(before.packet.analysis)} / 현재{" "}
        {analysisStatus(report)}
      </p>
      <p>
        {labels[before.packet.analysis.search_extent]} →{" "}
        {labels[report.search_extent]}
      </p>
      <SourceDiff
        before={before.packet.input.source}
        after={after.packet.input.source}
      />
      <details>
        <summary>비교한 분석 입력</summary>
        {[before, after].map((run) => (
          <p key={run.id}>
            실행 #{run.id} · 판본{" "}
            {run.packet.analysis.candidate_hash.slice(0, 12)} ·
            {run.packet.input.contract.mode === "rules"
              ? " 기본 규칙"
              : " 설계 의도"}{" "}
            · 최대 깊이 {run.packet.analysis.bounds.depth}, 상태{" "}
            {run.packet.analysis.bounds.states}, 전이{" "}
            {run.packet.analysis.bounds.transitions},{" "}
            {run.packet.analysis.bounds.seconds}초
          </p>
        ))}
      </details>
      {comparison.rows.map((row, index) => {
        const duty = report.contract_coverage?.dynamic[row.id];
        const beforeDuty = before.model.obligations?.find(
          (p) => p.id === row.id,
        );
        const afterDuty = after.model.obligations?.find((p) => p.id === row.id);
        const changedDuty =
          stableKey(beforeDuty ?? null) !== stableKey(afterDuty ?? null);
        let note = "새롭게 관측";
        if (changedDuty) note = "모델 계약 변경 · 직접 비교 불가";
        else if (row.before && row.after)
          note = row.samePath
            ? "동일한 행동열에서 다시 관측"
            : row.pathsRecorded
              ? "같은 계약의 다른 행동열에서 관측"
              : "같은 계약에서 다시 관측 · 행동열 확인 불가";
        else if (row.before)
          note =
            report.search_extent === "exhaustive" &&
            duty?.status === "exercised" &&
            duty.checks > 0 &&
            duty.violations === 0
              ? "이번 실행에서 미관측 · 비교한 범위에서 해당 계약의 위반 없음"
              : "이번 실행에서 미관측 · 해결 여부 확인 불가";
        return (
          <div className="rb-duty-row" key={index}>
            <code>{row.id}</code>{" "}
            <small>
              {row.actor} · {row.kind}
            </small>
            <strong>
              {note} · {row.before} → {row.after}건
            </strong>
            {duty && (
              <small>
                {coverageStatuses[duty.status]} · 검사 {duty.checks}회 · 위반{" "}
                {duty.violations}회
              </small>
            )}
          </div>
        );
      })}
      {(comparison.ungrouped.before > 0 || comparison.ungrouped.after > 0) && (
        <p>
          개별 비교 근거가 없는 발견 · 이전 {comparison.ungrouped.before}건,
          현재 {comparison.ungrouped.after}건. 실행별로 근거를 확인하세요.
        </p>
      )}
    </section>
  );
}
