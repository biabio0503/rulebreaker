"""Supervise bounded local analysis processes; persist exactly one terminal result."""

from __future__ import annotations

import multiprocessing as mp
import os
import sqlite3
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from multiprocessing.process import BaseProcess
from pathlib import Path
from typing import Any, Literal

from rulebreak.api.models import Error, Job, Revision
from rulebreak.storage.store import Store

ENGINE_VERSION = "0.2.1"


@dataclass(frozen=True)
class JobOutcome:
    result: dict[str, Any]
    status: Literal["COMPLETE", "PARTIAL"] = "COMPLETE"
    cutoff: str | None = None


Handler = Callable[[Revision, dict[str, Any]], JobOutcome]


def _exit_on_parent_loss(parent_pid: int) -> None:
    while os.getppid() == parent_pid:
        time.sleep(0.25)
    os._exit(1)


def _execute(
    path: Path,
    job_id: str,
    revision_id: str,
    payload: dict[str, Any],
    handler: Handler,
    parent_pid: int,
    deadline: float,
) -> None:
    threading.Thread(
        target=_exit_on_parent_loss, args=(parent_pid,), daemon=True
    ).start()
    store = Store(path)
    try:
        if not store.start(job_id):
            return
        outcome = handler(store.get_revision(revision_id), payload)
        if time.monotonic() >= deadline:
            store.finish(job_id, "PARTIAL", None, "TIME_LIMIT")
        else:
            store.finish(job_id, outcome.status, outcome.result, outcome.cutoff)
    except Exception:  # noqa: BLE001 -- isolate handler failures at the process boundary
        store.finish(job_id, "FAILED", None, "WORKER_ERROR")


@dataclass
class Active:
    process: BaseProcess
    deadline: float


class Manager:
    """Single SQLite owner per database, with a process/time limit for every job."""

    def __init__(self, store: Store, capacity: int = 2):
        self.store, self.capacity = store, capacity
        self.active: dict[str, Active] = {}
        self.lock = threading.RLock()
        self.stopping = threading.Event()
        self.supervisor = threading.Thread(target=self._monitor, daemon=True)
        sidecar = str(store.path) + ".workers"
        self.lease = sqlite3.connect(
            sidecar, timeout=0, isolation_level=None, check_same_thread=False
        )
        try:
            self.lease.execute("BEGIN EXCLUSIVE")
            store.recover()
            self.supervisor.start()
        except Exception:
            self.lease.close()
            raise

    def submit(
        self,
        kind: str,
        revision_id: str,
        bounds: dict[str, Any],
        payload: dict[str, Any],
        handler: Handler,
        timeout: float,
        seed: int = 0,
    ) -> Job:
        """Enqueue a server-selected importable handler with immutable revision provenance."""
        if not 0 < timeout <= 120:
            raise Error(
                422,
                "TIME_BUDGET",
                "Choose a job time budget between 0 and 120 seconds.",
            )
        with self.lock:
            self._reap()
            if self.stopping.is_set() or len(self.active) >= self.capacity:
                raise Error(
                    429,
                    "CAPACITY",
                    "All analysis workers are busy. Retry after a job finishes.",
                )
            job = self.store.new_job(kind, revision_id, bounds, seed, ENGINE_VERSION)
            deadline = time.monotonic() + timeout
            process = mp.get_context("spawn").Process(
                target=_execute,
                args=(
                    self.store.path,
                    job.id,
                    revision_id,
                    payload,
                    handler,
                    os.getpid(),
                    deadline,
                ),
                daemon=True,
            )
            try:
                process.start()
            except (OSError, RuntimeError, TypeError, ValueError, AttributeError):
                self.store.finish(job.id, "FAILED", None, "START_FAILED")
                raise Error(
                    503,
                    "START_FAILED",
                    "The worker could not start. Retry the analysis.",
                ) from None
            self.active[job.id] = Active(process, deadline)
            return job

    @staticmethod
    def _stop(process: BaseProcess) -> None:
        if process.is_alive():
            process.terminate()
        process.join(timeout=0.35)
        if process.is_alive():
            process.kill()
            process.join(timeout=0.35)
        if not process.is_alive():
            process.close()

    def _reap(self) -> None:
        for ident, active in list(self.active.items()):
            if not active.process.is_alive():
                active.process.join()
                active.process.close()
                self.store.finish(ident, "FAILED", None, "WORKER_EXITED")
                del self.active[ident]
            elif time.monotonic() >= active.deadline:
                self.store.finish(ident, "PARTIAL", None, "TIME_LIMIT")
                self._stop(active.process)
                del self.active[ident]

    def _monitor(self) -> None:
        while not self.stopping.wait(0.05):
            with self.lock:
                self._reap()

    def cancel(self, ident: str) -> Job:
        """Cancel active work, or return an already terminal immutable result."""
        with self.lock:
            active = self.active.pop(ident, None)
            if active is not None:
                self.store.finish(ident, "CANCELLED", None, "USER_CANCELLED")
                self._stop(active.process)
            return self.store.get_job(ident)

    def close(self) -> None:
        self.stopping.set()
        with self.lock:
            for ident in list(self.active):
                self.cancel(ident)
        self.supervisor.join()
        self.lease.close()
