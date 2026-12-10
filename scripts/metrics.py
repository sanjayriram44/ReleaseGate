"""Measure the goals in docs/goals.md and write the current values to docs/metrics.md.

    .venv/bin/python scripts/metrics.py            # everything, including the network reads
    .venv/bin/python scripts/metrics.py --offline  # skip GitHub CI status and the live /health

Nothing here is destructive: the AC checks run in-process against a throwaway database, and the
live deployment is only read (GET /health). A tester run against the live URL resets its data,
so live and cross-team results come from docs/test-reports/ instead, named
YYYY-MM-DD-<cross-team-ours-to-team2 | cross-team-team2-to-ours | deploy>.md, each with a
"Result: X/Y passed" line and the commit SHA. A full live run records AC-10 (restart on the VM)
as an "AC-10: PASS|FAIL" line and the AC-04/AC-05 latency as a "Latency:" line. A deploy report
dated in Phase 6 records the operations items as "Uptime monitor: PASS|FAIL" and
"Restore test: PASS|FAIL" lines (G7).

The people-checked goals (G5 reviews and fixture checks, G6 spec housekeeping) are counted from
the "## Phase 6" section of docs/issues.md, where each of their items starts with its goal in
bold, e.g. "- [ ] **G5** A team member reviews …". G4 reads docs/decisions.md: an agreed answer
whose status says "not built yet" is a gap. Coverage above .coverage-baseline raises it.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LIVE_SYSTEM = "http://136.116.160.182:8080"
REPORTS = ROOT / "docs/test-reports"
ISSUES = ROOT / "docs/issues.md"
DECISIONS = ROOT / "docs/decisions.md"
PREP = ROOT / "docs/PHASE6_PREP.md"
ASSIGNMENT = ROOT / "docs/phase6_assignment.md"
BASELINE = ROOT / ".coverage-baseline"
IMMUTABILITY_TEST = ROOT / "tests/unit/test_audit_immutability.py"
COVERAGE_TARGET = 85.0
INTEROP_TARGET = 0.95
NOT_YET = "not measurable yet"
PHASE_TAG = "phase6"
PREVIOUS_TAG = "phase5"
PHASE6_START = "2026-12-10"  # ops lines in older deploy reports don't count toward G7
# Cross-team runs before Phase 5 covered AC-01..AC-07 only; G3 wants every AC in scope.
ALL_ACS_SINCE = "2026-11-18"
FULL_MODE = re.compile(r"^\*\*Mode:\*\*\s*full\b", re.MULTILINE)
# AC-10 needs a restart, so it isn't in the in-process run: CI's container-smoke stage and the
# live full run's "AC-10:" line cover it.
IN_PROCESS_ACS = [f"AC-0{i}" for i in range(1, 10)] + ["contract"]
AC10_LINE = re.compile(r"AC-10:?\**:?\s*(PASS|FAIL)\b")
GOAL_ITEM = re.compile(r"^- \[([ x~])\] \*\*(G\d+)\*\*\s*(.*)$")
PREP_CHECKLIST = "### Spec housekeeping checklist"


def _get_json(url: str, timeout: float = 10) -> Any:
    resp = httpx.get(url, headers={"Accept": "application/json"}, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else ""


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _pytest_summary(out: subprocess.CompletedProcess[str]) -> str:
    lines = [ln for ln in out.stdout.splitlines() if re.search(r"\d+ (passed|failed)", ln)]
    return lines[-1].strip("= ") if lines else f"pytest exited {out.returncode}"


def _tests_pass(summary: str) -> bool:
    return "failed" not in summary and "error" not in summary and "passed" in summary


def tester_checks() -> dict[str, tuple[int, int]]:
    """Required checks per AC from an in-process tester run: {ac: (passed, total)}."""
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app
    from tester.checks import Fixtures, run

    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(Settings(db_path=f"{tmp}/metrics.db", enable_test_endpoints=True))
        with TestClient(app) as client:
            report = run(client, Fixtures.load(ROOT / "fixtures"), "in-process")
    per_ac: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for check in report.checks:
        if check.required:
            per_ac[check.ac][0] += int(check.passed)
            per_ac[check.ac][1] += 1
    return {ac: (p, t) for ac, (p, t) in per_ac.items()}


def pytest_result() -> tuple[str, float | None]:
    """The pytest summary line and app/ line coverage (None without pytest-cov)."""
    with tempfile.TemporaryDirectory() as tmp:
        cov_file = Path(tmp) / "coverage.json"
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        has_cov = subprocess.run(
            [sys.executable, "-c", "import pytest_cov"], capture_output=True
        ).returncode
        if has_cov == 0:
            cmd += ["--cov=app", f"--cov-report=json:{cov_file}"]
        out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        coverage = None
        if cov_file.exists():
            report = json.loads(cov_file.read_text(encoding="utf-8"))
            coverage = float(report["totals"]["percent_covered"])
    return _pytest_summary(out), coverage


def ci_status() -> str:
    remote = _git("remote", "get-url", "origin")
    match = re.search(r"github\.com[:/](.+?)(?:\.git)?$", remote)
    if not match:
        return "unknown (no GitHub remote)"
    try:
        data = _get_json(
            f"https://api.github.com/repos/{match.group(1)}/actions/runs?branch=main&per_page=1"
        )
    except Exception as exc:
        return f"unknown ({type(exc).__name__})"
    if not data.get("workflow_runs"):
        return "no runs"
    run = data["workflow_runs"][0]
    result = run["conclusion"] or run["status"]
    return f"{result} on `{run['head_sha'][:7]}` ({run['display_title']})"


def live_commit() -> str | None:
    """The commit the live /health reports; None if it reports none or "unknown" (an image built
    without GIT_SHA), or if it's unreachable."""
    try:
        commit = _get_json(f"{LIVE_SYSTEM}/health").get("commit")
    except Exception:
        return None
    return str(commit) if commit and commit != "unknown" else None


@dataclass(frozen=True)
class RunReport:
    name: str
    passed: int | None
    total: int | None
    commit: str | None
    full: bool = False  # a destructive --full run (tester against the live URL), per "Mode: full"

    @property
    def result(self) -> str:
        if self.passed is None or self.total is None:
            return f"`{self.name}`: no `Result: X/Y passed` line"
        return f"`{self.name}`: {self.passed}/{self.total}"

    @property
    def text(self) -> str:
        return _read(REPORTS / self.name)


def _reports(kind: str, full_only: bool = False, since: str = "") -> list[Path]:
    """docs/test-reports/YYYY-MM-DD-<kind>*.md, newest first (only "Mode: full" ones if
    full_only; only those dated on or after `since`, a YYYY-MM-DD, if given)."""
    paths = sorted(REPORTS.glob(f"????-??-??-{kind}*.md"), reverse=True)
    paths = [p for p in paths if p.name[:10] >= since]
    if full_only:
        paths = [p for p in paths if re.search(FULL_MODE, p.read_text(encoding="utf-8"))]
    return paths


def latest_report(kind: str, full_only: bool = False, since: str = "") -> RunReport | None:
    paths = _reports(kind, full_only, since)
    if not paths:
        return None
    text = paths[0].read_text(encoding="utf-8")
    result = re.search(r"Result:\**\s*(\d+)\s*/\s*(\d+) passed", text)
    commit = re.search(r"(?i)commit\W+([0-9a-f]{7,40})\b", text)
    return RunReport(
        paths[0].name,
        int(result.group(1)) if result else None,
        int(result.group(2)) if result else None,
        commit.group(1) if commit else None,
        bool(re.search(FULL_MODE, text)),
    )


def phase_tag(name: str, offline: bool) -> str | None:
    """The commit tag `name` points at: on origin (read-only ls-remote), or the local tag when
    offline. None if there is no such tag."""
    if offline:
        return _git("rev-parse", "-q", "--verify", f"refs/tags/{name}^{{commit}}") or None
    # No ref pattern: with one, ls-remote leaves out the peeled "^{}" line.
    out = _git("ls-remote", "--tags", "origin")
    shas: dict[str, str] = {}
    for line in out.splitlines():
        sha, _, ref = line.partition("\t")
        shas[ref] = sha
    # An annotated tag lists the tag object and, as "^{}", the commit it points at.
    return shas.get(f"refs/tags/{name}^{{}}") or shas.get(f"refs/tags/{name}")


def coverage_baseline(coverage: float | None) -> float | None:
    """The stored baseline; raised to the current coverage when coverage rises."""
    baseline = float(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else None
    if coverage is not None and (baseline is None or round(coverage, 2) > baseline):
        BASELINE.write_text(f"{coverage:.2f}\n", encoding="utf-8")
    return baseline


def blocked_issues() -> list[str]:
    return [
        line[len("- [ ] ") :]
        for line in _read(ISSUES).splitlines()
        if line.startswith("- [ ] ") and "**blocked:" in line
    ]


def _phase6_section() -> list[str]:
    """The lines of docs/issues.md from "## Phase 6" to the next "## " heading."""
    lines = _read(ISSUES).splitlines()
    starts = [i for i, ln in enumerate(lines) if re.match(r"^## Phase 6\b", ln)]
    if not starts:
        return []
    section = []
    for line in lines[starts[0] + 1 :]:
        if line.startswith("## "):
            break
        section.append(line)
    return section


def goal_items(goal: str) -> tuple[int, list[str]]:
    """(ticked count, titles) of the Phase 6 items in docs/issues.md labelled **goal**."""
    done, titles = 0, []
    for line in _phase6_section():
        match = GOAL_ITEM.match(line)
        if match and match.group(2) == goal:
            done += match.group(1) == "x"
            titles.append(match.group(3))
    return done, titles


def _open_items(goal: str) -> list[str]:
    return [
        m.group(3)
        for line in _phase6_section()
        if (m := GOAL_ITEM.match(line)) and m.group(2) == goal and m.group(1) != "x"
    ]


def _short(title: str, width: int = 60) -> str:
    title = re.sub(r"\s+—\s+proof:.*$", "", title).replace("|", "/")
    return title if len(title) <= width else title[: width - 1].rstrip() + "…"


def _prep_checklist_size() -> int:
    """How many items the spec-housekeeping checklist in docs/PHASE6_PREP.md §3 has."""
    count, inside = 0, False
    for line in _read(PREP).splitlines():
        if line.startswith(PREP_CHECKLIST):
            inside = True
        elif inside and line.startswith("#"):
            break
        elif inside and re.match(r"^- \[[ x~]\] ", line):
            count += 1
    return count


def _ac_cell(checks: dict[str, tuple[int, int]], ac: str) -> str:
    if ac not in checks:
        return f"{ac} not built"
    passed, total = checks[ac]
    return f"{ac} {passed}/{total}" + (" ✅" if passed == total else " ❌")


def _all_pass(checks: dict[str, tuple[int, int]], acs: list[str]) -> bool:
    return all(ac in checks and checks[ac][0] == checks[ac][1] for ac in acs)


def _yes(ok: bool) -> str:
    return "yes" if ok else "no"


def g1() -> tuple[str, str]:
    """G1 is set from the Phase 6 assignment text, which we don't have yet."""
    if not ASSIGNMENT.exists():
        return (
            f"`docs/{ASSIGNMENT.name}` not in the repo",
            f"{NOT_YET} (needs the Phase 6 assignment text)",
        )
    return (
        f"`docs/{ASSIGNMENT.name}` saved",
        f"{NOT_YET} (set G1 in `docs/goals.md` from the assignment text)",
    )


def g2(checks: dict[str, tuple[int, int]], summary: str) -> tuple[str, str]:
    """AC-01..AC-09 and the contract in-process, the full pytest suite (CI's container-smoke
    stage restarts for AC-10), and the latest full live run with its AC-10 line."""
    value = ", ".join(_ac_cell(checks, ac) for ac in IN_PROCESS_ACS) + f"; pytest: {summary}"
    local_ok = _all_pass(checks, IN_PROCESS_ACS) and _tests_pass(summary)
    live = latest_report("deploy", full_only=True)
    if live is None or live.total is None:
        value += "; live: no `Mode: full` deploy report"
        return value, f"{NOT_YET} (no live run)" if local_ok else "no"
    ac10 = re.search(AC10_LINE, live.text)
    ac10_result = ac10.group(1) if ac10 else "not recorded"
    value += f"; live {live.result}, AC-10 live {ac10_result}"
    return value, _yes(local_ok and live.passed == live.total and ac10_result == "PASS")


def g3() -> tuple[str, str]:
    """The latest cross-team report each way that covers every AC; older runs are shown for
    context but not counted."""
    directions = ("ours-to-team2", "team2-to-ours")
    parts, found = [], []
    for d in directions:
        report = latest_report(f"cross-team-{d}", since=ALL_ACS_SINCE)
        if report and report.total:
            found.append(report)
            parts.append(report.result)
            continue
        older = latest_report(f"cross-team-{d}")
        parts.append(f"{d}: no written report" + (f" (last: {older.result})" if older else ""))
    value = "; ".join(parts)
    if len(found) < len(directions):
        return value, f"{NOT_YET} (needs a written report each way)"
    ok = all(
        r.passed is not None and r.total and r.passed / r.total >= INTEROP_TARGET for r in found
    )
    return value + " (failure owners: see the reports)", _yes(ok)


def g4(summary: str) -> tuple[str, str]:
    """Agreed answers in docs/decisions.md whose status still says "not built yet"."""
    agreed, unbuilt = 0, []
    for line in _read(DECISIONS).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) < 3 or "agreed" not in cells[-1]:
            continue
        agreed += 1
        if "not built yet" in cells[-1]:
            unbuilt.append(cells[0])
    if agreed == 0:
        return "no agreed answers in `docs/decisions.md`", NOT_YET
    if unbuilt:
        value = f"{len(unbuilt)} of {agreed} agreed answers not built: " + "; ".join(unbuilt)
    else:
        value = f"{agreed} agreed answers, all built"
    return value + f"; pytest: {summary}", _yes(not unbuilt and _tests_pass(summary))


def g5() -> tuple[str, str]:
    """The **G5** items (reviews, fixture checkers) in the Phase 6 section of docs/issues.md."""
    done, items = goal_items("G5")
    if not items:
        return "no **G5** items in the Phase 6 section of `docs/issues.md`", NOT_YET
    still = _open_items("G5")
    value = f"{done}/{len(items)} done" + (
        "; open: " + "; ".join(_short(t) for t in still) if still else ""
    )
    return value, _yes(done == len(items))


def g6() -> tuple[str, str]:
    """The **G6** items in docs/issues.md, which must cover the spec-housekeeping checklist in
    docs/PHASE6_PREP.md §3 (and the README/known-limitations check)."""
    done, items = goal_items("G6")
    expected = _prep_checklist_size()
    if not items:
        return "no **G6** items in the Phase 6 section of `docs/issues.md`", NOT_YET
    value = f"{done}/{len(items)} ticked; prep checklist has {expected}"
    return value, _yes(len(items) >= expected and done == len(items))


def _ops_line(label: str) -> str:
    """PASS/FAIL from the newest Phase 6 deploy report that has a "<label>:" line."""
    pattern = re.compile(rf"{label}:?\**:?\s*(PASS|FAIL)\b")
    for path in _reports("deploy", since=PHASE6_START):
        found = re.search(pattern, path.read_text(encoding="utf-8"))
        if found:
            return found.group(1)
    return "not recorded"


def g7(offline: bool) -> tuple[str, str]:
    """Live /health commit = the latest deploy report's commit = the `phase6` tag, its checks
    pass, and a Phase 6 deploy report records the uptime monitor and a restore test."""
    if offline:
        return "skipped (--offline)", NOT_YET
    live = live_commit()
    if live is None:
        return "live `/health` reports no commit (redeploy with GIT_SHA)", NOT_YET
    deploy = latest_report("deploy")
    if deploy is None or deploy.commit is None:
        return f"live `{live[:7]}`; no deploy report", NOT_YET
    same = live.startswith(deploy.commit) or deploy.commit.startswith(live)
    passed = deploy.total is not None and deploy.passed == deploy.total
    tag = phase_tag(PHASE_TAG, offline)
    tagged = tag is not None and (tag.startswith(live) or live.startswith(tag))
    if tag:
        tag_text = f"`{PHASE_TAG}` → `{tag[:7]}`"
    else:
        previous = phase_tag(PREVIOUS_TAG, offline)
        tag_text = f"no `{PHASE_TAG}` tag" + (
            f" (`{PREVIOUS_TAG}` → `{previous[:7]}`)" if previous else ""
        )
    monitor, restore = _ops_line("Uptime monitor"), _ops_line("Restore test")
    value = (
        f"live `{live[:7]}`; {deploy.result}, commit `{deploy.commit[:7]}`; {tag_text}; "
        f"uptime monitor {monitor}; restore test {restore}"
    )
    ok = same and passed and tagged and monitor == "PASS" and restore == "PASS"
    return value, _yes(ok)


def g8(coverage: float | None) -> tuple[str, str]:
    """Line coverage of app/ against the target and baseline, and the audit-immutability test
    (static scan for audit_log writes outside the gated reset; triggers reject UPDATE/DELETE)."""
    if coverage is None:
        return "no pytest-cov", NOT_YET
    if not IMMUTABILITY_TEST.exists():
        return f"`{IMMUTABILITY_TEST.name}` not written", NOT_YET
    baseline = coverage_baseline(coverage)
    base = f"{baseline:.2f}%" if baseline is not None else "none stored"
    covered = coverage >= COVERAGE_TARGET and (baseline is None or round(coverage, 2) >= baseline)
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(IMMUTABILITY_TEST)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    value = f"{coverage:.2f}% (baseline {base}); immutability test: {_pytest_summary(out)}"
    return value, _yes(covered and out.returncode == 0)


def g9(checks: dict[str, tuple[int, int]]) -> tuple[str, str]:
    """From the latest full live run's "Latency: slowest AC-04 ... X s; slowest AC-05 ... Y s"."""
    if "AC-04" not in checks or "AC-05" not in checks:
        return "AC-04/AC-05 checks not built", NOT_YET
    live = latest_report("deploy", full_only=True)
    found = re.search(
        r"slowest AC-04[^0-9]*([0-9.]+) s; slowest AC-05[^0-9]*([0-9.]+) s",
        live.text if live else "",
    )
    if not live or not found:
        return "no latency in a `Mode: full` deploy report", f"{NOT_YET} (no live latency)"
    cve, err = float(found.group(1)), float(found.group(2))
    return f"live `{live.name}`: AC-04 {cve} s, AC-05 {err} s", _yes(cve <= 10 and err <= 15)


def render(offline: bool) -> str:
    checks = tester_checks()
    summary, coverage = pytest_result()
    ci = "skipped (--offline)" if offline else ci_status()
    head = _git("rev-parse", "--short", "HEAD")
    rows = [
        ("G1 Phase 6 deliverables", *g1(), "100% of graded deliverables"),
        ("G2 No regressions, all ten ACs", *g2(checks, summary), "100% in CI and live"),
        ("G3 Interoperability", *g3(), "≥ 95% each way, written reports"),
        ("G4 Agreed behavior built", *g4(summary), "100%"),
        ("G5 Human-verified correctness", *g5(), "all reviews and fixture checks done"),
        ("G6 Specification and docs current", *g6(), "every deduction and text fix done"),
        (
            "G7 Deployment and operations",
            *g7(offline),
            f"live = deployed = `{PHASE_TAG}`; checks pass; monitor and restore done",
        ),
        (
            "G8 Test strength, audit integrity",
            *g8(coverage),
            f"≥ {COVERAGE_TARGET:.0f}%, ≥ baseline; test passes",
        ),
        ("G9 Timeliness", *g9(checks), "≤ 10 s; ≤ 15 s"),
    ]
    lines = [
        "# Metrics",
        "",
        f"Generated by `scripts/metrics.py` at {datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}"
        f" from `{head}`. Goals: `docs/goals.md` (Phase 6).",
        "",
        "| Goal | Current value | Target | Met |",
        "|---|---|---|---|",
        *(f"| {goal} | {value} | {target} | {met} |" for goal, value, met, target in rows),
        "",
        f"**Last CI run on main:** {ci}",
        "",
        "## Open blocking questions",
        "",
    ]
    blocked = blocked_issues()
    lines += [f"- {item}" for item in blocked] if blocked else ["None."]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--offline", action="store_true", help="skip network reads")
    parser.add_argument("--output", default=str(ROOT / "docs/metrics.md"))
    args = parser.parse_args()
    Path(args.output).write_text(render(args.offline), encoding="utf-8")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
