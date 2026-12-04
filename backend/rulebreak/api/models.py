"""The local API wire contracts shared by the process and storage adapters."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from rulebreak.dsl.schema import Model

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Identifier = Annotated[str, Field(min_length=1, max_length=120)]
Value = int | bool | str


class DTO(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Error(Exception):
    """Public actionable adapter error, independent of transport exception internals."""

    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message
        super().__init__(message)


class GoldenStep(DTO):
    action: Identifier
    actor: Identifier
    params: dict[str, Value] = Field(default_factory=dict, max_length=4)


class Expected(DTO):
    terminal: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    outcome: Literal["win", "loss", "draw", "undecided"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    allowed: list[bool] = Field(max_length=128)
    reward: int
    contribution: dict[str, int] = Field(min_length=1, max_length=32)
    state: dict[str, Value] = Field(default_factory=dict, max_length=64)


class Golden(DTO):
    id: Identifier
    actor: Identifier | None = None
    intent: Name
    actions: list[str | GoldenStep] = Field(max_length=128)
    expected: Expected

    @model_validator(mode="after")
    def step_count(self) -> Golden:
        if len(self.actions) != len(self.expected.allowed):
            raise ValueError("Provide one allowed flag for each action.")
        return self


class Create(DTO):
    name: Name
    source: str | None = None
    example_id: Identifier | None = None
    clone_revision_id: Identifier | None = None

    @model_validator(mode="after")
    def one_source(self) -> Create:
        if (
            sum(
                v is not None
                for v in (self.source, self.example_id, self.clone_revision_id)
            )
            > 1
        ):
            raise ValueError("Choose one source, example or revision to clone.")
        return self


class Source(DTO):
    source: str


class Render(DTO):
    ast: Model


class Parent(DTO):
    parent_id: Identifier | None


class Save(Parent, Source):
    goldens: list[Golden] | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def unique_goldens(self) -> Save:
        ids = [g.id for g in self.goldens or []]
        if len(set(ids)) != len(ids):
            raise ValueError("Choose distinct scenario IDs.")
        return self


class Project(DTO):
    id: str
    name: str
    head_id: str | None
    created_at: str


class RevisionSummary(DTO):
    id: str
    project_id: str
    parent_id: str | None
    sha256: str
    created_at: str
    provenance: dict[str, str]


class Revision(RevisionSummary):
    source: str
    ast: Model
    goldens: list[Golden]


JobStatus = Literal["QUEUED", "RUNNING", "COMPLETE", "FAILED", "CANCELLED", "PARTIAL"]


class JobSummary(DTO):
    id: str
    revision_id: str
    kind: str
    status: JobStatus
    bounds: dict[str, Any]
    seed: int
    engine_version: str
    created_at: str
    started_at: str | None
    finished_at: str | None
    result_sha256: str | None
    cutoff: str | None


class Job(JobSummary):
    result: dict[str, Any] | None


class Location(DTO):
    path: list[str | int]
    line: int
    column: int


class Validated(Source):
    sha256: str
    ast: Model
    spans: list[Location]


class Example(DTO):
    id: str
    name: str
    description: str
