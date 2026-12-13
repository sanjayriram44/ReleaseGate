"""System side of the course autograder harness (spec v2): POST /test/setup and GET /test/report.

setup prepares the supplied session: it resets all data (like /api/v1/test/reset) and the test
clock, then sets the clock if setup.now is given. One session's state at a time: a new setup
resets it. report returns the session's code coverage: the measured lines of app/ that ran since
that session's setup (app/line_coverage.py). A later setup doesn't wipe an earlier session's count:
the last few sessions stay open and keep counting, and an older one's count is kept as it was when
it was closed. CODE_COVERAGE=off, or a runtime
without sys.monitoring, gives null counts and the reason (the spec's rule for an unavailable
measure), with our own test suite's app/ line coverage quoted for context.
"""

import os
from collections import OrderedDict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI

from app.clock import parse_utc
from app.errors import ApiError
from app.line_coverage import BASIS, MONITOR
from tester.coverage import code_coverage, entry, unavailable
from tester.harness import MAX_SESSIONS, HarnessError, system_router


def build_router(app: FastAPI) -> APIRouter:
    suite = code_coverage(Path(os.environ.get("CODE_COVERAGE_FILE", ".coverage-baseline")))
    context = f" For context, our own test suite executes {suite}% of app/ lines." if suite else ""
    frozen: OrderedDict[str, dict[str, Any]] = OrderedDict()  # closed sessions' final counts
    state: dict[str, str | None] = {"why_not": None}

    def measure(counts: tuple[int, int]) -> dict[str, Any]:
        if os.environ.get("CODE_COVERAGE", "").lower() == "off":
            return unavailable(
                "Source lines of app/; runtime measurement is switched off (CODE_COVERAGE=off), "
                "so the counts are null." + context
            )
        if state["why_not"]:
            return unavailable(f"Source lines of app/; {state['why_not']}{context}")
        return entry(*counts, BASIS)

    def prepare(session_id: str, setup: dict[str, Any]) -> None:
        now = setup.get("now")
        try:
            dt = parse_utc(str(now)) if now else None
        except ApiError as exc:
            raise HarnessError(400, f"setup.{exc.message}", "system") from exc
        app.state.db.reset()
        app.state.clock.reset()
        if dt is not None:
            app.state.clock.set(dt)
        state["why_not"] = MONITOR.start()
        # The session's measurement starts now, after its preparation.
        for sid, counts in MONITOR.begin(session_id).items():
            frozen[sid] = measure(counts)
        while len(frozen) > MAX_SESSIONS:
            frozen.popitem(last=False)

    def report(session_id: str) -> dict[str, Any]:
        return frozen[session_id] if session_id in frozen else measure(MONITOR.counts(session_id))

    return system_router(
        "ReleaseGate system under test. setup resets all data and prepares the session; report "
        "returns the session's code coverage.",
        prepare,
        report,
    )
