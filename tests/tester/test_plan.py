"""tester/plan.py lists the suite's planned tests in order: a full run against our system records
exactly those checks, so a report can name every planned test, run or not (spec v2)."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tester.checks import Fixtures, run
from tester.plan import PLANNED
from tester.suite import results


def test_a_full_run_records_exactly_the_planned_tests(tmp_path: Path) -> None:
    app = create_app(Settings(db_path=str(tmp_path / "p.db"), enable_test_endpoints=True))
    report = run(TestClient(app), Fixtures.load(Path("fixtures")), "http://testserver")
    recorded = tuple((c.id, c.ac, c.required) for c in report.checks)
    assert recorded == PLANNED, (
        "The suite's checks changed: regenerate PLANNED in tester/plan.py from this list:\n"
        + "\n".join(f"    {item!r}," for item in recorded)
    )
    assert [x["outcome"] for x in results(report)] == ["pass"] * len(PLANNED)
