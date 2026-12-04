"""Versioned export interface, independent of UI, storage and HTTP."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RecordedMove(Record):
    actor: str
    action: str
    params: dict[str, int | bool | str]


class WitnessSummary(Record):
    actor: str
    normal_reward: int
    alternative_reward: int
    gap: int
    normal: list[RecordedMove]
    alternative: list[RecordedMove]
    contribution: dict[str, int]
    actor_ledgers: dict[str, dict[str, int]]
    context: dict[str, dict[str, int | bool | str]]
    shared: dict[str, int | bool | str]
    actor_schedule: list[str]


class RepairSummary(Record):
    sha256: str
    edit_cost: int
    residual_gap: int | None
    failed_goldens: int
    reward_loss: int
    on_frontier: bool


class ProgressSummary(Record):
    kind: Literal["deadlock", "closed_cycle"]
    rule: str
    locations: list[str]
    moves: list[RecordedMove]
    loop_start: int | None


class Summary(Record):
    visited: int | None = None
    comparable: int | None = None
    pair_count: int | None = None
    max_gap: int | None = None
    violation_count: int | None = None
    progress_findings: list[ProgressSummary] = Field(default_factory=list)
    verdict: str | None = None
    golden_passes: int | None = None
    golden_total: int | None = None
    checked_old_pairs: int | None = None
    candidate_hash: str | None = None
    search_status: str | None = None
    edit_budget: int | None = None
    candidate_limit: int | None = None
    candidates: list[RepairSummary] = Field(default_factory=list)
    witnesses: list[WitnessSummary] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)


class LinkedRun(Record):
    run_id: str
    operation: str
    status: str
    result_hash: str | None
    summary: Summary


class RunReport(Record):
    schema_version: Literal[1] = 1
    project_id: str
    revision_id: str
    revision_hash: str
    run_id: str
    operation: str
    status: str
    cutoff: str | None
    result_hash: str | None
    bounds: dict[str, int | float]
    engine_version: str
    seed: int
    started_at: str | None
    finished_at: str | None
    runtime_ms: int | None
    summary: Summary
    related: list[LinkedRun]
    limitations: list[str]
