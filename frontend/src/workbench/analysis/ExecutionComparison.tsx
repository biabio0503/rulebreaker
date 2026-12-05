import { useMemo } from "react";
import { labels } from "../../components/explanation/labels";
import { coverageStatuses } from "../../components/explanation/coverage";
import type { Execution } from "../context";
import { changedLines, compareExecutions } from "./compare";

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
        이전 {labels[before.packet.analysis.status]} / 현재{" "}
        {labels[report.status]}
      </p>
      <p>
        {labels[before.packet.analysis.search_extent]} →{" "}
        {labels[report.search_extent]}
      </p>
      <SourceDiff
        before={before.packet.input.source}
        after={after.packet.input.source}
      />
      {comparison.rows.map((row, index) => {
        const duty = report.contract_coverage?.dynamic[row.id];
        return (
          <div className="rb-duty-row" key={index}>
            <code>{row.id}</code>{" "}
            <small>
              {row.actor} · {row.kind}
            </small>
            <strong>
              {row.before && row.after
                ? "다시 관측"
                : row.before
                  ? "이번 실행에서 미관측"
                  : "새롭게 관측"}{" "}
              · {row.before} → {row.after}건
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
