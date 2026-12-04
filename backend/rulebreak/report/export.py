"""Turn persisted job evidence into a portable, bounded-scope report."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .contract import (
    LinkedRun,
    RecordedMove,
    RepairSummary,
    RunReport,
    Summary,
    WitnessSummary,
)


def summarize(kind: str, data: dict[str, Any] | None) -> Summary:
    """Export selected metrics, with no raw model or free-text scenario content."""
    if data is None:
        return Summary()
    if kind == "hunt":
        pairs = data["pairs"]
        gap = (
            max((p["gap"] for p in pairs), default=0)
            if data["status"] == "COMPLETE" and data["comparable"]
            else None
        )
        return Summary(
            visited=data["visited"],
            comparable=data["comparable"],
            pair_count=len(pairs),
            max_gap=gap,
            violation_count=len(data["violations"]),
            progress_findings=data.get("progress_findings", []),
            search_status=data["status"],
            witnesses=[
                WitnessSummary(
                    actor=p["actor"],
                    normal_reward=p["normal_reward"],
                    alternative_reward=p["alternative_reward"],
                    gap=p["gap"],
                    normal=p["normal"],
                    alternative=p["alternative"],
                    actor_ledgers=p["signature"]["contribution"],
                    context=p["signature"]["context"],
                    shared=p["signature"]["shared"],
                    actor_schedule=p["signature"]["schedule"],
                    contribution=p["signature"]["contribution"][p["actor"]],
                )
                for p in pairs
            ],
        )
    if kind == "patch":
        return Summary(
            search_status=data["status"],
            edit_budget=data["edit_budget"],
            candidate_limit=data["max_candidates"],
            candidates=[
                RepairSummary(
                    sha256=c["sha256"],
                    edit_cost=c["edit_cost"],
                    residual_gap=c["residual_gap"],
                    failed_goldens=c["failed_goldens"],
                    reward_loss=c["reward_loss"],
                    on_frontier=c["sha256"] in data["frontier"],
                )
                for c in data["candidates"]
            ],
        )
    if kind == "verify":
        summary = summarize("hunt", data.get("fresh"))
        summary.verdict = data["verdict"]
        summary.golden_passes = sum(g["passed"] for g in data["goldens"])
        summary.golden_total = len(data["goldens"])
        summary.checked_old_pairs = len(data["old_pairs"])
        summary.reasons = data["reasons"]
        summary.candidate_hash = data["candidate_hash"]
        return summary
    return Summary()


def linked_run(job: dict[str, Any]) -> LinkedRun:
    return LinkedRun(
        run_id=job["id"],
        operation=job["kind"],
        status=job["status"],
        result_hash=job["result_sha256"],
        summary=summarize(job["kind"], job["result"]),
    )


def assemble(
    project_id: str, revision_hash: str, job: dict[str, Any], related: list[LinkedRun]
) -> RunReport:
    """Bind exports to the stored revision, result digest, settings and runtime."""
    start, end = job["started_at"], job["finished_at"]
    ms = (
        round(
            (
                datetime.fromisoformat(end) - datetime.fromisoformat(start)
            ).total_seconds()
            * 1000
        )
        if start and end
        else None
    )
    return RunReport(
        project_id=project_id,
        revision_id=job["revision_id"],
        revision_hash=revision_hash,
        run_id=job["id"],
        operation=job["kind"],
        status=job["status"],
        cutoff=job["cutoff"],
        result_hash=job["result_sha256"],
        bounds=job["bounds"],
        engine_version=job["engine_version"],
        seed=job["seed"],
        started_at=start,
        finished_at=end,
        runtime_ms=ms,
        summary=summarize(job["kind"], job["result"]),
        related=related,
        limitations=[
            "판정 범위는 저장된 규칙, 기여 원장, 정상 정책, 명시한 탐색 설정에 한정됩니다.",
            "비교 기준이 없는 경로나 일부만 탐색한 결과에서는 전체 최대 격차를 확정할 수 없습니다.",
        ],
    )


def _steps(moves: list[RecordedMove]) -> str:
    items = []
    for move in moves:
        args = ", ".join(f"{k}={v}" for k, v in sorted(move.params.items()))
        items.append(f"{move.actor}.{move.action}({args})")
    return " → ".join(items) or "초기 상태"


def _summary_lines(summary: Summary) -> list[str]:
    lines = []
    labels = {
        "visited": "방문 상태",
        "comparable": "비교 가능한 기여 조합",
        "pair_count": "발견된 보상 차이 쌍",
        "max_gap": "범위 내 최대 격차",
        "violation_count": "불변식 위반",
        "verdict": "검증 판정",
        "search_status": "탐색 상태",
        "golden_passes": "보존된 시나리오",
        "golden_total": "전체 시나리오",
        "checked_old_pairs": "재생한 기존 반례",
        "candidate_hash": "후보 SHA-256",
        "edit_budget": "편집 예산",
        "candidate_limit": "후보 수 한도",
    }
    for key, label in labels.items():
        value = getattr(summary, key)
        if value is not None:
            lines.append(f"- {label} · {value}")
    for finding in summary.progress_findings:
        path = " → ".join(m.action for m in finding.moves) or "initial"
        lines.append(f"- {finding.kind} · {path} · {', '.join(finding.locations)}")
    for w in summary.witnesses:
        lines.extend(
            [
                "",
                f"**{w.actor} · +{w.gap}**",
                "",
                f"- 정상 {w.normal_reward}점 · {_steps(w.normal)}",
                f"- 대안 {w.alternative_reward}점 · {_steps(w.alternative)}",
                "- 기여 · " + ", ".join(f"{k}={v}" for k, v in w.contribution.items()),
            ]
        )
    for c in summary.candidates:
        residual = c.residual_gap if c.residual_gap is not None else "미확인"
        lines.append(
            f"- 후보 {c.sha256} · 편집 비용 {c.edit_cost} · 잔여 격차 {residual} · 정상 실패 {c.failed_goldens} · 보상 손실 {c.reward_loss} · Pareto {c.on_frontier}"
        )
    lines.extend(f"- 판정 근거 · {reason}" for reason in summary.reasons)
    return lines or ["완료된 결과가 없습니다."]


def markdown(report: RunReport) -> str:
    """Render the same measured evidence used by the JSON export and screen."""
    lines = [
        "# RuleBreak 실행 보고서",
        "",
        f"## {report.operation} · {report.status}",
        "",
        f"- 실행 ID · {report.run_id}",
        f"- 프로젝트 ID · {report.project_id}",
        f"- 규칙 버전 ID · {report.revision_id}",
        f"- 규칙 SHA-256 · {report.revision_hash}",
        f"- 결과 SHA-256 · {report.result_hash or '미확정'}",
        f"- 엔진 · {report.engine_version} · seed {report.seed}",
        f"- 실행 시간 · {report.runtime_ms if report.runtime_ms is not None else '미확정'} ms",
        f"- 시작 · {report.started_at or '미시작'}",
        f"- 종료 · {report.finished_at or '미종료'}",
        "- 탐색 설정 · " + ", ".join(f"{k}={v}" for k, v in report.bounds.items()),
    ]
    if report.cutoff:
        lines.append(f"- 중단 사유 · {report.cutoff}")
    lines.extend(["", "## 실행 결과", "", *_summary_lines(report.summary)])
    for link in report.related:
        lines.extend(
            [
                "",
                f"## 연결된 {link.operation} 실행",
                "",
                f"- 실행 ID · {link.run_id}",
                f"- 결과 SHA-256 · {link.result_hash or '미확정'}",
                f"- 상태 · {link.status}",
                "",
                *_summary_lines(link.summary),
            ]
        )
    lines.extend(["", "## 해석 범위", "", *(f"- {s}" for s in report.limitations)])
    return "\n".join(lines) + "\n"
