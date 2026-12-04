"""Local immutable revision and run snapshots in SQLite with optimistic head checks."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

from rulebreak.api.models import (
    Error,
    Golden,
    Job,
    JobStatus,
    JobSummary,
    Project,
    Revision,
    RevisionSummary,
)
from rulebreak.dsl.compiler import Compiled

SCHEMA = """
CREATE TABLE projects (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, head_id TEXT REFERENCES revisions(id), created_at TEXT NOT NULL
);
CREATE TABLE revisions (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
 parent_id TEXT REFERENCES revisions(id), sha256 TEXT NOT NULL, source TEXT NOT NULL,
 ast TEXT NOT NULL, canonical TEXT NOT NULL, goldens TEXT NOT NULL, provenance TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX revisions_project ON revisions(project_id);
CREATE TABLE jobs (
 id TEXT PRIMARY KEY, revision_id TEXT NOT NULL REFERENCES revisions(id),
 kind TEXT NOT NULL, status TEXT NOT NULL, bounds TEXT NOT NULL, seed INTEGER NOT NULL,
 engine_version TEXT NOT NULL, created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT,
 result TEXT, result_sha256 TEXT, cutoff TEXT
);
CREATE INDEX jobs_revision ON jobs(revision_id);
PRAGMA user_version=1;
"""
REV_COLS = "id,project_id,parent_id,sha256,provenance,created_at"
JOB_COLS = "id,revision_id,kind,status,bounds,seed,engine_version,created_at,started_at,finished_at,result_sha256,cutoff"


def now() -> str:
    """Timestamp metadata independently from deterministic product results."""
    return datetime.now(UTC).isoformat()


def packed(value: Any) -> str:
    """Stable JSON for persisted snapshots and result fingerprints."""
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


class Store:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            if write:
                db.execute("BEGIN IMMEDIATE")
            with db:
                yield db
        finally:
            db.close()

    def initialize(self) -> None:
        """Create the initial schema transactionally and reject unknown newer schemas."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                for statement in SCHEMA.split(";"):
                    if statement.strip():
                        db.execute(statement)
            elif version != 1:
                raise RuntimeError(
                    "Unsupported RuleBreak database schema; open a matching release."
                )

    def create_project(
        self,
        name: str,
        source: str | None,
        compiled: Compiled | None,
        goldens: list[Golden],
        provenance: dict[str, str],
    ) -> Project:
        """Create a project and any first revision within the same transaction."""
        ident = uuid4().hex
        with self.connection(write=True) as db:
            db.execute("INSERT INTO projects VALUES(?,?,NULL,?)", (ident, name, now()))
            if compiled is not None and source is not None:
                self._insert(db, ident, None, source, compiled, goldens, provenance)
            return Project.model_validate(
                dict(
                    db.execute("SELECT * FROM projects WHERE id=?", (ident,)).fetchone()
                )
            )

    def get_project(self, ident: str) -> Project:
        with self.connection() as db:
            return Project.model_validate(
                dict(self._row(db, "SELECT * FROM projects WHERE id=?", ident))
            )

    def projects(self) -> list[Project]:
        with self.connection() as db:
            return [
                Project.model_validate(dict(row))
                for row in db.execute("SELECT * FROM projects ORDER BY rowid DESC")
            ]

    @staticmethod
    def _row(db: sqlite3.Connection, sql: str, ident: str) -> sqlite3.Row:
        row = db.execute(sql, (ident,)).fetchone()
        if row is None:
            raise Error(
                404,
                "NOT_FOUND",
                "This record does not exist. Refresh the project list.",
            )
        return cast(sqlite3.Row, row)

    @staticmethod
    def _unpack(row: sqlite3.Row, keys: tuple[str, ...]) -> dict[str, Any]:
        values = dict(row)
        for key in keys:
            if values[key] is not None:
                values[key] = json.loads(values[key])
        return values

    def _read_version(self, db: sqlite3.Connection, ident: str) -> Revision:
        row = self._row(
            db, f"SELECT {REV_COLS},source,ast,goldens FROM revisions WHERE id=?", ident
        )
        return Revision.model_validate(
            self._unpack(row, ("provenance", "ast", "goldens"))
        )

    def get_revision(self, ident: str) -> Revision:
        with self.connection() as db:
            return self._read_version(db, ident)

    def revisions(self, project_id: str) -> list[RevisionSummary]:
        with self.connection() as db:
            self._row(db, "SELECT id FROM projects WHERE id=?", project_id)
            rows = db.execute(
                f"SELECT {REV_COLS} FROM revisions WHERE project_id=? ORDER BY rowid DESC",
                (project_id,),
            )
            return [
                RevisionSummary.model_validate(self._unpack(row, ("provenance",)))
                for row in rows
            ]

    def _insert(
        self,
        db: sqlite3.Connection,
        project_id: str,
        parent_id: str | None,
        source: str,
        compiled: Compiled,
        goldens: list[Golden],
        provenance: dict[str, str],
    ) -> Revision:
        ident = uuid4().hex
        db.execute(
            "INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                ident,
                project_id,
                parent_id,
                compiled.digest,
                source,
                compiled.model.model_dump_json(by_alias=True),
                compiled.canonical,
                packed([g.model_dump() for g in goldens]),
                packed(provenance),
                now(),
            ),
        )
        db.execute("UPDATE projects SET head_id=? WHERE id=?", (ident, project_id))
        return self._read_version(db, ident)

    def save_revision(
        self,
        project_id: str,
        parent_id: str | None,
        source: str,
        compiled: Compiled,
        goldens: list[Golden] | None,
        provenance: dict[str, str],
    ) -> Revision:
        """Atomically check the current head and preserve the parent's scenario policy by default."""
        with self.connection(write=True) as db:
            head = self._row(db, "SELECT head_id FROM projects WHERE id=?", project_id)[
                "head_id"
            ]
            if head != parent_id:
                raise Error(
                    409,
                    "STALE_PARENT",
                    "The project head changed. Reload before saving.",
                )
            if goldens is None:
                goldens = self._read_version(db, parent_id).goldens if parent_id else []
            return self._insert(
                db, project_id, parent_id, source, compiled, goldens, provenance
            )

    def new_job(
        self,
        kind: str,
        revision_id: str,
        bounds: dict[str, Any],
        seed: int,
        engine_version: str,
    ) -> Job:
        ident = uuid4().hex
        with self.connection(write=True) as db:
            self._row(db, "SELECT id FROM revisions WHERE id=?", revision_id)
            db.execute(
                "INSERT INTO jobs(id,revision_id,kind,status,bounds,seed,engine_version,created_at) VALUES(?,?,?,'QUEUED',?,?,?,?)",
                (ident, revision_id, kind, packed(bounds), seed, engine_version, now()),
            )
        return self.get_job(ident)

    def get_job(self, ident: str) -> Job:
        with self.connection() as db:
            row = self._row(db, f"SELECT {JOB_COLS},result FROM jobs WHERE id=?", ident)
            return Job.model_validate(self._unpack(row, ("bounds", "result")))

    def jobs(self, project_id: str) -> list[JobSummary]:
        with self.connection() as db:
            self._row(db, "SELECT id FROM projects WHERE id=?", project_id)
            rows = db.execute(
                f"SELECT {JOB_COLS} FROM jobs WHERE revision_id IN (SELECT id FROM revisions WHERE project_id=?) ORDER BY rowid DESC LIMIT 100",
                (project_id,),
            )
            return [
                JobSummary.model_validate(self._unpack(row, ("bounds",)))
                for row in rows
            ]

    def start(self, ident: str) -> bool:
        with self.connection(write=True) as db:
            return (
                db.execute(
                    "UPDATE jobs SET status='RUNNING',started_at=? WHERE id=? AND status='QUEUED'",
                    (now(), ident),
                ).rowcount
                == 1
            )

    def finish(
        self,
        ident: str,
        status: JobStatus,
        result: dict[str, Any] | None,
        cutoff: str | None,
    ) -> None:
        """Write one terminal snapshot, with compare-and-swap against active states."""
        encoded = packed(result) if result is not None else None
        digest = (
            hashlib.sha256(encoded.encode()).hexdigest()
            if encoded is not None
            else None
        )
        with self.connection(write=True) as db:
            db.execute(
                "UPDATE jobs SET status=?,result=?,result_sha256=?,cutoff=?,finished_at=? WHERE id=? AND status IN ('QUEUED','RUNNING')",
                (status, encoded, digest, cutoff, now(), ident),
            )

    def recover(self) -> None:
        with self.connection(write=True) as db:
            db.execute(
                "UPDATE jobs SET status='FAILED',cutoff='SERVER_RESTART',finished_at=? WHERE status IN ('QUEUED','RUNNING')",
                (now(),),
            )
