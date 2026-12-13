"""Per-session code coverage from the system's GET /test/report (spec v2 "Coverage fields";
Phase 5 autograder Q2.5 credited 0% for our null counts). app/line_coverage.py counts the measured
lines of app/ that ran since the session's POST /test/setup."""

import sys
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import harness as app_harness
from app import line_coverage
from app.config import Settings
from app.main import create_app
from tester.checks import Fixtures, run
from tester.coverage import is_entry

H = {"X-User-Id": "alice"}


def _system(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(Settings(db_path=str(tmp_path / "c.db"), enable_test_endpoints=True))
    )


def _code(client: TestClient, sid: str) -> dict[str, object]:
    r = client.get("/test/report", params={"session_id": sid})
    assert r.status_code == 200
    code = r.json()["coverage"]["code"]
    assert is_entry(code)
    return code


def test_measured_code_is_the_request_handling_function_bodies() -> None:
    measured = line_coverage.measured_lines()
    for excluded in ("backup.py", "harness.py", "line_coverage.py"):  # not service code
        assert excluded not in measured
    assert "main.py" in measured and "routers/releases.py" in measured
    # A def line runs in the enclosing scope at import, never inside its function.
    source = (line_coverage.APP_ROOT / "routers/health.py").read_text(encoding="utf-8")
    def_line = 1 + source.splitlines().index(
        "def health(request: Request, db: DbDep) -> JSONResponse:"
    )
    assert def_line not in measured["routers/health.py"]
    assert line_coverage.total_lines() == sum(len(v) for v in measured.values()) > 500


def test_annotations_are_not_measured() -> None:
    # Python 3.14 (PEP 649) compiles annotations into hidden __annotate__ functions; they run when
    # FastAPI and pydantic read the types at startup, never for a request. CI runs 3.14.
    assert all(c.co_name != "__annotate__" for _, c in line_coverage.function_code_objects())
    measured = line_coverage.measured_lines()
    for rel, text in (
        ("config.py", 'db_path: str = "./data/releasegate.db"'),  # a class-body annotation
        ("routers/sbom.py", ") -> SbomStored:"),  # a return annotation
    ):
        source = (line_coverage.APP_ROOT / rel).read_text(encoding="utf-8").splitlines()
        line = 1 + [s.strip() for s in source].index(text)
        assert line not in measured.get(rel, set()), (rel, text)


def test_every_startup_only_function_exists_and_is_excluded() -> None:
    code_objects = line_coverage.function_code_objects()
    measured = line_coverage.measured_lines()
    for rel, qualname in line_coverage.STARTUP_ONLY:
        found = [c for r, c in code_objects if r == rel and c.co_qualname == qualname]
        assert found, f"{rel} {qualname} no longer exists"
        own = {line for _, _, line in found[0].co_lines() if line is not None}
        assert not own & measured.get(rel, set()) - {found[0].co_firstlineno}, qualname


def test_a_session_counts_the_lines_its_requests_ran(tmp_path: Path) -> None:
    c = _system(tmp_path)
    assert c.post("/test/setup", json={"session_id": "s1", "setup": {}}).status_code == 201
    first = _code(c, "s1")
    assert isinstance(first["covered"], int) and isinstance(first["total"], int)
    assert first["total"] == line_coverage.total_lines()
    body = {"product": "P", "version": "1", "support_end_date": "2030-01-01"}
    assert c.post("/api/v1/releases", json=body, headers=H).status_code == 201
    after = _code(c, "s1")
    assert after["covered"] > first["covered"]  # type: ignore[operator]
    assert _code(c, "s1") == after  # spec v2: reading the report doesn't change it
    assert "sys.monitoring" in str(after["basis"]) and "since" in str(after["basis"])


def test_a_new_session_starts_from_zero_and_the_old_one_keeps_its_count(tmp_path: Path) -> None:
    c = _system(tmp_path)
    c.post("/test/setup", json={"session_id": "a", "setup": {}})
    body = {"product": "P", "version": "1", "support_end_date": "2030-01-01"}
    c.post("/api/v1/releases", json=body, headers=H)
    a = _code(c, "a")["covered"]
    c.post("/test/setup", json={"session_id": "b", "setup": {}})
    assert _code(c, "b")["covered"] < a  # type: ignore[operator]
    assert _code(c, "a")["covered"] == a  # the next setup doesn't wipe or change it


def test_a_session_set_up_before_an_earlier_ones_suite_keeps_that_suites_count(
    tmp_path: Path,
) -> None:
    """Spec v2: coverage stays available through the suite. Our tester set up session a, another
    tester set up b on the same system, then a's suite ran: a's count was 0/698 (2026-12-13)."""
    c = _system(tmp_path)
    c.post("/test/setup", json={"session_id": "a", "setup": {}})
    c.post("/test/setup", json={"session_id": "b", "setup": {}})
    body = {"product": "P", "version": "1", "support_end_date": "2030-01-01"}
    assert c.post("/api/v1/releases", json=body, headers=H).status_code == 201
    a, b = _code(c, "a"), _code(c, "b")
    assert a["covered"] == b["covered"] > 0  # type: ignore[operator]


def test_only_the_last_open_sessions_keep_counting(tmp_path: Path) -> None:
    c = _system(tmp_path)
    ids = [f"o{i}" for i in range(line_coverage.OPEN_SESSIONS + 1)]
    for sid in ids:
        c.post("/test/setup", json={"session_id": sid, "setup": {}})
    oldest = _code(c, ids[0])
    body = {"product": "P", "version": "1", "support_end_date": "2030-01-01"}
    c.post("/api/v1/releases", json=body, headers=H)
    assert _code(c, ids[0]) == oldest  # closed: kept as it was
    assert _code(c, ids[1])["covered"] > oldest["covered"]  # type: ignore[operator]


def test_a_full_suite_covers_most_request_code_and_no_startup_code(tmp_path: Path) -> None:
    c = _system(tmp_path)
    c.post("/test/setup", json={"session_id": "full", "setup": {}})
    report = run(c, Fixtures.load(Path("fixtures")), "http://testserver")
    assert report.result == "pass"
    code = _code(c, "full")
    ratio = code["covered"] / code["total"]  # type: ignore[operator]
    assert ratio >= 0.75, code
    startup = {(rel, q) for rel, q in line_coverage.STARTUP_ONLY}
    ran = line_coverage.MONITOR.functions_run()
    assert not startup & ran, startup & ran  # truly startup-only: none ran in the session


def test_switched_off_it_reports_null_counts_with_the_reason(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CODE_COVERAGE", "off")
    c = _system(tmp_path)
    c.post("/test/setup", json={"session_id": "off", "setup": {}})
    code = _code(c, "off")
    assert (
        code["covered"] is None and code["total"] is None and "CODE_COVERAGE" in str(code["basis"])
    )


# The callback runs inside sys.monitoring, where pytest-cov can't trace it, so these call it
# directly; they also cover the paths where runtime measurement isn't available.


def test_the_callback_records_each_app_line_and_switches_it_off() -> None:
    monitor = line_coverage.LineMonitor()
    app_code = create_app.__code__
    line = app_code.co_firstlineno + 1
    assert monitor._on_line(app_code, line) is sys.monitoring.DISABLE
    assert monitor._on_line(app_code, line + 1) is sys.monitoring.DISABLE  # cached file
    outside = test_the_callback_records_each_app_line_and_switches_it_off.__code__
    assert monitor._on_line(outside, outside.co_firstlineno) is sys.monitoring.DISABLE
    assert monitor._hit == {("main.py", line), ("main.py", line + 1)}
    assert monitor.functions_run() == {("main.py", "create_app")}


def test_the_callback_adds_each_line_to_every_open_session() -> None:
    monitor = line_coverage.LineMonitor()
    assert monitor.begin("a") == {} and monitor.begin("b") == {}
    app_code = create_app.__code__
    monitor._on_line(app_code, app_code.co_firstlineno + 1)
    assert (
        monitor._sessions["a"]
        == monitor._sessions["b"]
        == {("main.py", app_code.co_firstlineno + 1)}
    )


def test_lines_run_for_a_test_request_are_not_recorded_and_stay_on() -> None:
    monitor = line_coverage.LineMonitor()
    token = line_coverage._NOT_MEASURED.set(True)
    try:
        assert monitor._on_line(create_app.__code__, create_app.__code__.co_firstlineno) is None
    finally:
        line_coverage._NOT_MEASURED.reset(token)
    assert monitor._hit == set()


def test_start_says_why_it_cannot_measure() -> None:
    monitor = line_coverage.LineMonitor()
    assert "Python 3.12" in str(monitor._start(None))
    taken = types.SimpleNamespace(get_tool=lambda _id: "someone else")
    assert "No sys.monitoring tool id" in str(monitor._start(taken))
    assert monitor.counts() == (0, 0)


def test_a_session_without_measurement_reports_null_counts_and_why(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(line_coverage.MONITOR, "start", lambda: "No tool id (test).")
    c = _system(tmp_path)
    c.post("/test/setup", json={"session_id": "why", "setup": {}})
    code = _code(c, "why")
    assert code["covered"] is None and "No tool id (test)." in str(code["basis"])


def test_only_the_latest_sessions_counts_are_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app_harness, "MAX_SESSIONS", 1)
    c = _system(tmp_path)
    for sid in ("x", "y", "z"):
        assert c.post("/test/setup", json={"session_id": sid, "setup": {}}).status_code == 201
    assert _code(c, "y") != {}  # kept
    assert _code(c, "x") == _code(c, "z")  # x's count was dropped: it reads the live one
