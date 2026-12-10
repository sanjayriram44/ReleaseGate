"""The tester's suite report (spec v2, POST /test/run): one result per planned test and coverage.

Each check becomes one result with a unique test_id, an outcome (pass, fail, error or skip) and a
nonempty message. A check that failed because the target answered with an internal failure (5xx
other than the contract's 503 for an unreachable vulnerability source) is an error with source
"system". Every planned test (tester/plan.py) appears exactly once: if the run stopped early, the
first test it never reached is an error with the stop's source (communication when the target
stopped answering) and the rest are skips; a planned test a completed run never reached is a skip.
If the tester itself aborts, the results it recorded are kept the same way, with source tester.
"""

from typing import Any

from tester.checks import Check, Report
from tester.coverage import component, system
from tester.model import model
from tester.plan import PLANNED

MESSAGE_LIMIT = 400


def _message(check: Check) -> str:
    text = f"{check.title}. Expected {check.expected}; received {check.actual}."
    if not check.required:
        text += " Informational: a pod proposal not yet agreed; not counted in the result."
    return text if len(text) <= MESSAGE_LIMIT else text[: MESSAGE_LIMIT - 1] + "…"


def _outcome(check: Check) -> tuple[str, str | None]:
    if check.passed:
        return "pass", None
    if check.status is not None and check.status >= 500 and check.status != 503:
        return "error", "system"
    return "fail", None


Plan = tuple[tuple[str, str, bool], ...]


def _recorded(report: Report) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for check in report.checks:
        test_id, n = check.id, 2
        while test_id in seen:  # every result needs a unique test_id
            test_id, n = f"{check.id}#{n}", n + 1
        seen.add(test_id)
        outcome, source = _outcome(check)
        item: dict[str, Any] = {"test_id": test_id, "outcome": outcome}
        if source:
            item["source"] = source
        item.update({"message": _message(check), "ac": check.ac, "required": check.required})
        out.append(item)
    return out


def _unreached(
    recorded: list[dict[str, Any]], planned: Plan, error: str | None, source: str
) -> list[dict[str, Any]]:
    """The planned tests not in recorded: with an error, the first is the test it prevented (an
    error with source) and the rest are skips; without one, all are skips."""
    ran = {item["test_id"] for item in recorded}
    out: list[dict[str, Any]] = []
    for test_id, ac, required in planned:
        if test_id in ran:
            continue
        if error and not out:
            item = {
                "test_id": test_id,
                "outcome": "error",
                "source": source,
                "message": f"Not evaluated: the suite stopped here. {error}",
            }
        elif error:
            item = {
                "test_id": test_id,
                "outcome": "skip",
                "message": "Not executed: the suite stopped before this test.",
            }
        else:
            item = {
                "test_id": test_id,
                "outcome": "skip",
                "message": "Not executed: an earlier step didn't give this test what it needs.",
            }
        out.append({**item, "ac": ac, "required": required})
    return out


def results(report: Report, planned: Plan = PLANNED) -> list[dict[str, Any]]:
    out = _recorded(report)
    source = "communication" if (report.error or "").startswith("Target unreachable") else "system"
    unreached = _unreached(out, planned, report.error, source)
    if report.error and not unreached:  # everything planned ran: still say why it stopped
        unreached = [
            {
                "test_id": "suite.stopped",
                "outcome": "error",
                "source": source,
                "message": f"The suite stopped early: {report.error}",
                "ac": "suite",
                "required": True,
            }
        ]
    return out + unreached


def aborted_results(
    report: Report | None, message: str, planned: Plan = PLANNED
) -> list[dict[str, Any]]:
    """The results an aborted tester keeps (spec v2): what was recorded, the test the abort
    prevented as an error with source tester, and skips for the rest. With a finished suite's
    report (the abort came after it), every result is kept and the abort is one more error."""
    if report is None:
        return _unreached([], planned, message, "tester")
    aborted = {
        "test_id": "suite.aborted",
        "outcome": "error",
        "source": "tester",
        "message": f"After the suite finished: {message}",
        "ac": "suite",
        "required": True,
    }
    return [*results(report, planned), aborted]


def summary(items: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"pass": 0, "fail": 0, "error": 0, "skip": 0}
    for item in items:
        counts[item["outcome"]] += 1
    return counts


def suite_report(
    session_id: str,
    target_url: str,
    report: Report,
    code: dict[str, Any],
    own_system: bool,
) -> dict[str, Any]:
    """The complete suite report. coverage.model only when the target is our own system."""
    items = results(report)
    coverage: dict[str, Any] = {
        "code": code,
        "component": component(report),
        "system": system(report),
    }
    if own_system:
        coverage["model"] = model(report)
    return {
        "session_id": session_id,
        "target_url": target_url,
        "results": items,
        "coverage": coverage,
        "summary": summary(items),
        "started_at": report.started_at,
        "finished_at": report.finished_at,
    }
