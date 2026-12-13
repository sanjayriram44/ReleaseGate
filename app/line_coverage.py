"""Per-session code coverage for the system's GET /test/report (spec v2, "Coverage fields").

Counted: the measured lines of app/ that ran since the session's POST /test/setup. They are found
at runtime with sys.monitoring (PEP 669, Python 3.12+): each line reports itself the first time it
runs and is then switched off, so it costs one callback per session; setup opens a new record for
the session and switches every line back on (sys.monitoring.restart_events).

Sessions overlap: a session set up before an earlier one's suite has run must not wipe the earlier
one's count (spec v2: coverage stays available through the suite). So the last OPEN_SESSIONS
sessions each keep their own record, and every line that runs is added to all of them. Project
requests carry no session id, so a session's count also includes lines run for a session set up
after it while it was still open. An older session's count is closed and kept as it was.

Lines run while serving a /test request (the harness's setup and report) are not recorded, and
stay switched on, so reading the report doesn't change the count (spec v2) and a later project
request still counts them (HarnessNotMeasured).

Measured code (the total): the executable lines in function bodies in app/, except
- app/backup.py, the nightly backup command run by cron, which is not part of the service;
- app/harness.py and this module, which serve only /test requests and measure the rest;
- STARTUP_ONLY, the functions that run once when the service starts (building the app, its
  routers, error handlers and logging; constructors) and never during a session. The request
  handlers nested in them are measured. tests/unit/test_line_coverage.py checks that none of them
  runs in a session;
- each function's def line, which runs in the enclosing scope at import, not in the function.
- annotations, which Python 3.14 compiles into hidden __annotate__ functions (PEP 649) that run
  only when FastAPI and pydantic read the types at startup.
Module-level and class-body lines also run only at import, so they aren't measured either.
"""

import os
import sys
import threading
import types
from collections import OrderedDict
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from starlette.types import ASGIApp, Receive, Scope, Send

APP_ROOT = Path(__file__).resolve().parent
CO_NEWLOCALS = 0x02  # inspect.CO_NEWLOCALS: set on function bodies, not on modules or classes
EXCLUDED_FILES = frozenset({"backup.py", "harness.py", "line_coverage.py"})
STARTUP_ONLY = frozenset(
    {
        ("clock.py", "Clock.__init__"),
        ("db.py", "Database.__init__"),
        ("db.py", "Database.init_schema"),
        ("db.py", "Database._migrate"),
        ("errors.py", "install_error_handlers"),
        ("main.py", "_align_schema_with_contract"),
        ("main.py", "create_app"),
        ("request_log.py", "configure_logging"),
        ("request_log.py", "configure_logging.<locals>.<genexpr>"),
        ("request_log.py", "RequestLog.__init__"),
    }
)
BASIS = (
    "Executable source lines in the function bodies of the service code in app/ (all of app/ "
    "except the backup command, the /test harness, functions that run only at startup, and def "
    "lines; see app/line_coverage.py) that ran for project requests since this session's "
    "POST /test/setup, measured at runtime with sys.monitoring. Requests carry no session id, so "
    "requests made for a session set up later, while this one was open, count too."
)
OPEN_SESSIONS = 8  # sessions whose counts still grow; older ones are closed (app/harness.py)
_TOOL_NAME = "releasegate-coverage"
_NOT_MEASURED: ContextVar[bool] = ContextVar("releasegate_not_measured", default=False)


class HarnessNotMeasured:
    """ASGI middleware: the lines a /test request runs are not recorded."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].lstrip("/").split("/", 1)[0] == "test":
            token = _NOT_MEASURED.set(True)
            try:
                await self.app(scope, receive, send)
            finally:
                _NOT_MEASURED.reset(token)
        else:
            await self.app(scope, receive, send)


def _code_objects(code: types.CodeType) -> list[types.CodeType]:
    out = [code]
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            out += _code_objects(const)
    return out


def _is_function_body(code: types.CodeType) -> bool:
    # Python 3.14 (PEP 649) compiles annotations into hidden __annotate__ functions, which run
    # only when something reads the types (FastAPI and pydantic, at startup).
    return bool(code.co_flags & CO_NEWLOCALS) and code.co_name != "__annotate__"


def function_code_objects() -> list[tuple[str, types.CodeType]]:
    """(path relative to app/, code object) for every function body in the measured files."""
    out: list[tuple[str, types.CodeType]] = []
    for path in sorted(APP_ROOT.rglob("*.py")):
        rel = path.relative_to(APP_ROOT).as_posix()
        if rel in EXCLUDED_FILES:
            continue
        module = compile(path.read_text(encoding="utf-8"), str(path), "exec")
        out += [(rel, c) for c in _code_objects(module) if _is_function_body(c)]
    return out


def measured_lines() -> dict[str, set[int]]:
    """The measured lines of each file (relative to app/)."""
    lines: dict[str, set[int]] = {}
    for rel, code in function_code_objects():
        if (rel, code.co_qualname) in STARTUP_ONLY:
            continue
        own = {line for _, _, line in code.co_lines() if line is not None}
        if code.co_name.isidentifier():  # a def (not a lambda or genexpr): drop its def line
            own.discard(code.co_firstlineno)
        lines.setdefault(rel, set()).update(own)
    return {rel: found for rel, found in lines.items() if found}


def total_lines() -> int:
    return sum(len(found) for found in measured_lines().values())


class LineMonitor:
    """Records which lines of app/ run, from start() on: since the last reset() (_hit), and for
    each open session since its begin()."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tool: int | None = None
        self._measured: dict[str, set[int]] = {}
        self._total = 0
        self._root = os.path.normcase(str(APP_ROOT)) + os.sep
        self._files: dict[str, str | None] = {}  # co_filename -> path relative to app/
        self._hit: set[tuple[str, int]] = set()
        self._functions: set[tuple[str, str]] = set()
        self._sessions: OrderedDict[str, set[tuple[str, int]]] = OrderedDict()
        self._open: tuple[set[tuple[str, int]], ...] = ()  # the callback's snapshot of _sessions

    def start(self) -> str | None:
        """Start recording (once per process). None if running, else why it can't."""
        return self._start(getattr(sys, "monitoring", None))

    def _start(self, monitoring: Any) -> str | None:
        with self._lock:
            if self._tool is not None:
                return None
            if monitoring is None:
                return "Runtime measurement needs Python 3.12 or later (sys.monitoring)."
            free = [i for i in range(5, -1, -1) if monitoring.get_tool(i) is None]
            if not free:
                return "No sys.monitoring tool id was free for runtime measurement."
            self._measured = measured_lines()
            self._total = sum(len(found) for found in self._measured.values())
            tool = free[0]
            monitoring.use_tool_id(tool, _TOOL_NAME)
            monitoring.register_callback(tool, monitoring.events.LINE, self._on_line)
            monitoring.set_events(tool, monitoring.events.LINE)
            self._tool = tool
            return None

    def _relative(self, filename: str) -> str | None:
        full = os.path.realpath(filename)
        if os.path.normcase(full).startswith(self._root):
            return full[len(self._root) :].replace(os.sep, "/")
        return None

    def _on_line(self, code: types.CodeType, line: int) -> Any:
        if _NOT_MEASURED.get():
            return None  # a /test request: don't record, and keep the line switched on
        filename = code.co_filename
        if filename in self._files:
            rel = self._files[filename]
        else:
            rel = self._files[filename] = self._relative(filename)
        if rel is not None:
            self._hit.add((rel, line))
            for record in self._open:
                record.add((rel, line))
            self._functions.add((rel, code.co_qualname))
        return sys.monitoring.DISABLE  # report each line once until reset()

    def reset(self) -> None:
        """Forget what ran and switch every line back on: a new session starts from zero."""
        with self._lock:
            self._hit = set()
            self._functions = set()
            if self._tool is not None:
                sys.monitoring.restart_events()

    def begin(self, session_id: str) -> dict[str, tuple[int, int]]:
        """Open a record for the session and reset(). Returns the final (covered, total) of the
        sessions this closes (beyond the last OPEN_SESSIONS)."""
        closed: dict[str, tuple[int, int]] = {}
        with self._lock:
            self._sessions[session_id] = set()
            self._sessions.move_to_end(session_id)
            while len(self._sessions) > OPEN_SESSIONS:
                sid, record = self._sessions.popitem(last=False)
                closed[sid] = (self._covered(record), self._total)
            self._open = tuple(self._sessions.values())
        self.reset()
        return closed

    def counts(self, session_id: str | None = None) -> tuple[int, int]:
        """(covered, total) measured lines since the session's begin(), or since the last reset()
        for a session that isn't open."""
        record = self._sessions.get(session_id) if session_id is not None else None
        return self._covered(self._hit if record is None else record), self._total

    def _covered(self, record: set[tuple[str, int]]) -> int:
        hit = list(record)
        return sum(1 for rel, line in hit if line in self._measured.get(rel, ()))

    def functions_run(self) -> set[tuple[str, str]]:
        """(file, qualname) of every app/ function that ran since the last reset()."""
        return set(self._functions)


MONITOR = LineMonitor()
