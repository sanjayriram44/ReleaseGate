"""Spec v2 ("Tester", "Execution rules"): a suite report lists every planned test exactly once.
A test a stopped or aborted run never reached is an error if the stop prevented it (the first
one), otherwise a skip; results already recorded are kept."""

from tester.checks import Check, Report
from tester.suite import aborted_results, results

PLAN = (("a", "AC-01", True), ("b", "AC-02", True), ("c", "AC-03", True), ("d", "AC-04", True))


def _report(*ids: str, error: str | None = None) -> Report:
    report = Report("r", "http://t", "2026-12-10T00:00:00Z")
    report.checks = [Check(i, "AC-01", "Title", True, True, "200", "200", status=200) for i in ids]
    report.error = error
    return report


def _outcomes(items: list[dict[str, object]]) -> list[tuple[object, ...]]:
    return [(x["test_id"], x["outcome"], x.get("source")) for x in items]


def test_a_stopped_run_lists_the_prevented_test_and_skips_the_rest() -> None:
    out = results(_report("a", error="Target unreachable: GET /x: ConnectError"), PLAN)
    assert _outcomes(out) == [
        ("a", "pass", None),
        ("b", "error", "communication"),
        ("c", "skip", None),
        ("d", "skip", None),
    ]
    assert "Target unreachable" in str(out[1]["message"])
    assert [x["ac"] for x in out] == ["AC-01", "AC-02", "AC-03", "AC-04"]
    assert all(str(x["message"]).strip() for x in out)


def test_a_completed_run_skips_planned_tests_it_never_reached() -> None:
    out = results(_report("a", "c", "d"), PLAN)
    assert _outcomes(out) == [
        ("a", "pass", None),
        ("c", "pass", None),
        ("d", "pass", None),
        ("b", "skip", None),
    ]


def test_an_error_after_every_planned_test_ran_is_still_reported() -> None:
    out = results(
        _report("a", "b", "c", "d", error="Tester stopped on an unexpected response"), PLAN
    )
    assert _outcomes(out)[-1] == ("suite.stopped", "error", "system")
    assert len(out) == 5


def test_an_abort_after_the_suite_keeps_every_result() -> None:
    out = aborted_results(_report("a", "b", "c", "d"), "the tester aborted: boom", PLAN)
    assert _outcomes(out) == [
        ("a", "pass", None),
        ("b", "pass", None),
        ("c", "pass", None),
        ("d", "pass", None),
        ("suite.aborted", "error", "tester"),
    ]


def test_an_abort_before_any_result_marks_the_first_test_and_skips_the_rest() -> None:
    out = aborted_results(None, "the tester aborted: KeyError: 'x'", PLAN)
    assert _outcomes(out) == [
        ("a", "error", "tester"),
        ("b", "skip", None),
        ("c", "skip", None),
        ("d", "skip", None),
    ]
    assert "KeyError" in str(out[0]["message"])
