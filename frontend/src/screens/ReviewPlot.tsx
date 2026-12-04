import type { Schemas } from "../api/client";

type Candidate = Schemas["CandidateDTO"];
export function ParetoPlot({
  rows,
  frontier,
  chosen,
  select,
}: {
  rows: Candidate[];
  frontier: string[];
  chosen: string | undefined;
  select: (id: string) => void;
}) {
  const measured = rows.filter((c) => c.residual_gap != null);
  if (!measured.length) return null;
  const maxGap = Math.max(1, ...measured.map((c) => c.residual_gap ?? 0));
  const maxLoss = Math.max(1, ...measured.map((c) => c.reward_loss));
  const groups = new Map<string, [Candidate, ...Candidate[]]>();
  for (const c of measured) {
    const key = `${c.residual_gap}/${c.reward_loss}`;
    const same = groups.get(key);
    if (same) same.push(c);
    else groups.set(key, [c]);
  }
  return (
    <details className="source-compare review-plot">
      <summary>후보 분포 보기</summary>
      <svg
        viewBox="0 0 610 180"
        role="group"
        aria-label="잔여 보상 격차와 정상 보상 손실 분포"
      >
        <path d="M55 18V143H570" fill="none" stroke="var(--muted)" />
        <text x="8" y="17">
          {maxLoss}점
        </text>
        <text x="28" y="147">
          0
        </text>
        <text x="537" y="160">
          {maxGap}점
        </text>
        <text x="235" y="171">
          잔여 최대 격차 →
        </text>
        <text x="61" y="16">
          정상 보상 손실 ↑
        </text>
        {[...groups.values()].map((group) => {
          const c = group[0];
          const ids = group.map((row) => rows.indexOf(row) + 1);
          const selected = group.some((row) => row.sha256 === chosen);
          const color = group.some((row) => frontier.includes(row.sha256))
            ? "var(--accent)"
            : "#b6a0d6";
          const label = `후보 ${ids.join(", ")} · 격차 ${c.residual_gap}점 · 손실 ${c.reward_loss}점`;
          const next = () =>
            select(
              group[
                (group.findIndex((row) => row.sha256 === chosen) + 1) %
                  group.length
              ]?.sha256 ?? c.sha256,
            );
          return (
            <g
              key={c.sha256}
              tabIndex={0}
              role="button"
              aria-label={label}
              onClick={next}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  next();
                }
              }}
              transform={`translate(${55 + ((c.residual_gap ?? 0) / maxGap) * 500} ${143 - (c.reward_loss / maxLoss) * 112})`}
            >
              <title>{label}</title>
              <circle
                r={selected ? 8 : 6}
                fill={color}
                stroke={selected ? "white" : "transparent"}
              />
              <text y="-12" x="8">
                #
                {ids.length > 2
                  ? ids.slice(0, 2).join(" / ") + "…"
                  : ids.join(" / ")}
              </text>
            </g>
          );
        })}
      </svg>
    </details>
  );
}
