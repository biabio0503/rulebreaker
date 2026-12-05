import {
  areaRows,
  coverageStatuses,
  observationRows,
  relationRows,
  staticRows,
  type Coverage,
  type CoverageRow,
} from "./coverage";

function CoverageTable({
  title,
  rows,
}: {
  title: string;
  rows: CoverageRow[];
}) {
  return (
    <table className="board-observed">
      <caption>{title}</caption>
      <tbody>
        {rows.map(([label, value]) => (
          <tr key={label}>
            <th scope="row">{label}</th>
            <td>{value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function ContractCoverage({ report }: { report: Coverage }) {
  return (
    <section className="contract-coverage" aria-label="설계 계약 커버리지">
      <h4>설계 계약 커버리지</h4>
      <p>{report.scope_note}</p>

      <ul>
        <li>
          한 번 이상 검사된 행동 {report.verified_actions.length} /{" "}
          {report.verified_actions.length + report.unverified_actions.length}
        </li>
        <li>
          한 번 이상 검사된 상태 변수 {report.verified_variables.length} /{" "}
          {report.verified_variables.length +
            report.unverified_variables.length}
        </li>
        <li>
          검사된 계약{" "}
          {
            Object.values(report.dynamic).filter((duty) => duty.checks > 0)
              .length
          }{" "}
          / {Object.keys(report.dynamic).length} · 미검사{" "}
          {
            Object.values(report.dynamic).filter((duty) => duty.checks === 0)
              .length
          }
        </li>
      </ul>
      <details>
        <summary>
          미적용 계약 {report.unapplied_contracts.length}개 · 탐색 제한이 남은
          계약 {report.limited_contracts.length}개
        </summary>
        <p>
          미적용은 검사 기회와 전제 성립 여부로 확인합니다. 추가 계약을 검토할
          행동과 변수도 함께 표시합니다.
        </p>
        <CoverageTable
          title="행동·상태 변수의 검증 범위"
          rows={areaRows(report)}
        />
      </details>
      <details>
        <summary>계약의 정적 범위와 중복·충돌 후보</summary>
        <CoverageTable
          title="모델과 계약의 참조 관계"
          rows={staticRows(report.static)}
        />
      </details>
      <h5>의무별 적용 결과</h5>
      {Object.entries(report.dynamic).map(([id, duty]) => {
        const relation = report.static.duties[id];
        return (
          <details key={id}>
            <summary>
              <code>{id}</code> · {coverageStatuses[duty.status]}
            </summary>
            <CoverageTable
              title="탐색에서 관측한 횟수와 범위"
              rows={observationRows(duty)}
            />
            {relation && (
              <CoverageTable
                title="계약에 쓰인 행동·변수와 효과 후보"
                rows={relationRows(relation)}
              />
            )}
          </details>
        );
      })}
    </section>
  );
}
