"""scripts/metrics.py measures the Phase 6 goals in docs/goals.md."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]


def make_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("metrics", ROOT / "scripts/metrics.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["metrics"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def metrics(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    module = make_module()
    monkeypatch.setattr(module, "REPORTS", tmp_path)
    monkeypatch.setattr(module, "ISSUES", tmp_path / "issues.md")
    monkeypatch.setattr(module, "DECISIONS", tmp_path / "decisions.md")
    monkeypatch.setattr(module, "PREP", tmp_path / "PHASE6_PREP.md")
    monkeypatch.setattr(module, "ASSIGNMENT", tmp_path / "phase6_assignment.md")
    return module


def write(directory: Path, name: str, body: str) -> None:
    (directory / name).write_text(body, encoding="utf-8")


IN_PROCESS = [f"AC-0{i}" for i in range(1, 10)] + ["contract"]
ALL_PASS = {ac: (3, 3) for ac in IN_PROCESS}
FULL_RUN = "**Mode:** full\n**Result:** 97/97 passed\n**AC-10:** PASS\n"


def test_g2_covers_every_in_process_ac_and_the_contract(metrics: ModuleType) -> None:
    assert metrics.IN_PROCESS_ACS == IN_PROCESS


def test_g1_waits_for_the_assignment_text(metrics: ModuleType, tmp_path: Path) -> None:
    value, met = metrics.g1()
    assert met == "not measurable yet (needs the Phase 6 assignment text)"
    assert "phase6_assignment.md" in value
    write(tmp_path, "phase6_assignment.md", "Phase 6")
    value, met = metrics.g1()
    assert met.startswith(metrics.NOT_YET) and "goals.md" in met


def test_g2_needs_every_in_process_ac_pytest_and_a_live_full_run_with_ac10(
    metrics: ModuleType, tmp_path: Path
) -> None:
    value, met = metrics.g2(ALL_PASS, "500 passed in 20s")
    assert "AC-09 3/3" in value and "contract 3/3" in value
    assert met.startswith(metrics.NOT_YET)  # no live run yet
    write(tmp_path, "2026-11-23-deploy-full.md", FULL_RUN)
    value, met = metrics.g2(ALL_PASS, "500 passed in 20s")
    assert "97/97" in value and "AC-10 live PASS" in value
    assert met == "yes"
    assert metrics.g2(ALL_PASS | {"AC-08": (29, 30)}, "500 passed")[1] == "no"
    assert metrics.g2({k: v for k, v in ALL_PASS.items() if k != "AC-09"}, "500 passed")[1] == "no"
    assert metrics.g2(ALL_PASS, "1 failed, 499 passed")[1] == "no"


def test_g2_fails_when_live_ac10_fails_or_is_missing(metrics: ModuleType, tmp_path: Path) -> None:
    write(tmp_path, "2026-11-23-deploy-full.md", FULL_RUN.replace("PASS\n", "FAIL\n"))
    assert metrics.g2(ALL_PASS, "500 passed")[1] == "no"
    write(tmp_path, "2026-12-11-deploy-full.md", "**Mode:** full\n**Result:** 97/97 passed")
    value, met = metrics.g2(ALL_PASS, "500 passed")
    assert "AC-10 live not recorded" in value and met == "no"


def test_g3_needs_a_written_report_each_way_covering_all_acs(
    metrics: ModuleType, tmp_path: Path
) -> None:
    # A Phase 4 run (AC-01..AC-07 only) is shown for context but doesn't count.
    write(
        tmp_path, "2026-11-02-cross-team-team2-to-ours.md", "**Result:** 341/353 passed (in scope)"
    )
    write(
        tmp_path,
        "2026-12-06-cross-team-ours-to-team2-rerun.md",
        "**Result:** 89/89 passed (in scope)",
    )
    value, met = metrics.g3()
    assert "89/89" in value and "341/353" in value
    assert met.startswith(metrics.NOT_YET)
    write(
        tmp_path, "2026-12-12-cross-team-team2-to-ours.md", "**Result:** 370/395 passed (in scope)"
    )
    assert metrics.g3()[1] == "no"  # 93.7% < 95%
    write(
        tmp_path, "2026-12-13-cross-team-team2-to-ours.md", "**Result:** 393/395 passed (in scope)"
    )
    assert metrics.g3()[1] == "yes"


DECISIONS = """\
| Topic | Answer | Status |
|---|---|---|
| Media type (P5-Q9) | 400 | agreed by Team 2; built in `416c069` |
| No `Content-Type` (P5-Q9) | 400 | agreed by Team 2; **not built yet**: still accepted |
| OSV snapshot (Q8) | proposed | Team 2 open to it; instructor sign-off pending, not built |
| Strictness | official schema | implementation choice |
"""


def test_g4_lists_agreed_answers_not_built_yet(metrics: ModuleType, tmp_path: Path) -> None:
    write(tmp_path, "decisions.md", DECISIONS)
    value, met = metrics.g4("500 passed")
    assert "1 of 2 agreed answers not built" in value and "No `Content-Type` (P5-Q9)" in value
    assert met == "no"
    write(
        tmp_path,
        "decisions.md",
        DECISIONS.replace("**not built yet**: still accepted", "built in `abc1234`"),
    )
    value, met = metrics.g4("500 passed")
    assert "2 agreed answers, all built" in value and met == "yes"
    assert metrics.g4("1 failed, 499 passed")[1] == "no"  # their tests must pass


ISSUES = """\
# Issues

## Phase 5 features

- [ ] **G5** An old item outside the Phase 6 section doesn't count

## Phase 6

- [x] **G5** Team 6 checks the AC-04 fixtures
- [ ] **G5** A team member reviews the deadline logic
- [~] **G6** 5.1 Required fields per report stage
- [x] **G6** 3.2 Status names
- [ ] **G4** SBOM with no Content-Type

### Human tasks

- [ ] **G5** Team 2 names its fixture checker

## Later section

- [ ] **G6** Not Phase 6 either
"""

PREP = """\
### Spec housekeeping checklist (Phase 2 grading deductions, still open)

- [ ] **2.3 (−0.25)** Hour estimates.
- [~] **5.1 (−0.25)** Required fields.
- [ ] Report text.

## 4. What we need
- [ ] not part of the checklist
"""


def test_goal_items_reads_only_the_phase6_section(metrics: ModuleType, tmp_path: Path) -> None:
    write(tmp_path, "issues.md", ISSUES)
    done, items = metrics.goal_items("G5")
    assert done == 1
    assert items == [
        "Team 6 checks the AC-04 fixtures",
        "A team member reviews the deadline logic",
        "Team 2 names its fixture checker",
    ]


def test_g5_counts_the_human_checks(metrics: ModuleType, tmp_path: Path) -> None:
    assert metrics.g5()[1].startswith(metrics.NOT_YET)  # no issues file yet
    write(tmp_path, "issues.md", ISSUES)
    value, met = metrics.g5()
    assert "1/3 done" in value and "deadline logic" in value and met == "no"
    write(tmp_path, "issues.md", ISSUES.replace("- [ ] **G5**", "- [x] **G5**"))
    assert metrics.g5()[1] == "yes"


def test_g6_needs_every_checklist_item_ticked(metrics: ModuleType, tmp_path: Path) -> None:
    write(tmp_path, "PHASE6_PREP.md", PREP)
    write(tmp_path, "issues.md", ISSUES)
    value, met = metrics.g6()
    # The Phase 6 section has two G6 items, the prep checklist three: one is missing.
    assert "1/2 ticked" in value and "prep checklist has 3" in value and met == "no"
    ticked = ISSUES.replace("- [~] **G6**", "- [x] **G6**").replace(
        "- [x] **G6** 3.2 Status names", "- [x] **G6** 3.2 Status names\n- [x] **G6** Report text"
    )
    write(tmp_path, "issues.md", ticked)
    assert metrics.g6()[1] == "yes"


def test_g7_needs_the_phase6_tag_and_both_ops_items(
    metrics: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sha = "a" * 40
    write(tmp_path, "2026-12-11-deploy.md", f"**Commit:** `{sha}`\n**Result:** 5/5 passed")
    monkeypatch.setattr(metrics, "live_commit", lambda: sha)
    tags = {"phase5": "b" * 40}
    monkeypatch.setattr(metrics, "phase_tag", lambda name, offline: tags.get(name))
    value, met = metrics.g7(offline=False)
    assert "no `phase6` tag" in value and "`phase5` → `bbbbbbb`" in value
    assert "uptime monitor not recorded" in value and "restore test not recorded" in value
    assert met == "no"
    tags["phase6"] = sha
    assert metrics.g7(offline=False)[1] == "no"  # ops items still missing
    # An ops line from before Phase 6 doesn't count.
    write(tmp_path, "2026-11-30-deploy.md", "**Uptime monitor:** PASS\n**Restore test:** PASS\n")
    assert metrics.g7(offline=False)[1] == "no"
    write(
        tmp_path,
        "2026-12-12-deploy.md",
        f"**Commit:** `{sha}`\n**Result:** 5/5 passed\n"
        "**Uptime monitor:** PASS (checks /health every 5 min)\n**Restore test:** PASS\n",
    )
    value, met = metrics.g7(offline=False)
    assert "uptime monitor PASS" in value and "restore test PASS" in value and met == "yes"
    tags["phase6"] = "c" * 40
    assert metrics.g7(offline=False)[1] == "no"


def test_g7_live_commit_without_a_matching_deploy_report_is_a_failure(
    metrics: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path, "2026-11-01-deploy.md", "**Commit:** `e864340`\n**Result:** 12/12 passed")
    monkeypatch.setattr(metrics, "live_commit", lambda: "bee2b44990c491f9")
    monkeypatch.setattr(metrics, "phase_tag", lambda name, offline: None)
    value, met = metrics.g7(offline=False)
    assert "live `bee2b44`" in value and "`e864340`" in value
    assert met == "no"


def test_g8_needs_coverage_and_the_immutability_test(
    metrics: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    baseline = tmp_path / ".coverage-baseline"
    baseline.write_text("99.37\n", encoding="utf-8")
    monkeypatch.setattr(metrics, "BASELINE", baseline)
    test = tmp_path / "test_audit_immutability.py"
    test.write_text("def test_ok() -> None:\n    assert True\n", encoding="utf-8")
    monkeypatch.setattr(metrics, "IMMUTABILITY_TEST", test)
    value, met = metrics.g8(99.37)
    assert "99.37% (baseline 99.37%)" in value and "1 passed" in value and met == "yes"
    assert metrics.g8(99.0)[1] == "no"  # below the baseline
    assert metrics.g8(None)[1].startswith(metrics.NOT_YET)
    test.write_text("def test_bad() -> None:\n    assert False\n", encoding="utf-8")
    assert metrics.g8(99.37)[1] == "no"
    monkeypatch.setattr(metrics, "IMMUTABILITY_TEST", tmp_path / "missing.py")
    assert metrics.g8(99.37)[1].startswith(metrics.NOT_YET)


def test_g9_reads_the_latest_full_run_latency(metrics: ModuleType, tmp_path: Path) -> None:
    assert metrics.g9(ALL_PASS)[1].startswith(metrics.NOT_YET)
    write(
        tmp_path,
        "2026-11-23-deploy-full.md",
        FULL_RUN + "**Latency:** slowest AC-04 query 0.03 s; slowest AC-05 error 0.02 s\n",
    )
    value, met = metrics.g9(ALL_PASS)
    assert "AC-04 0.03 s, AC-05 0.02 s" in value and met == "yes"
    write(
        tmp_path,
        "2026-12-11-deploy-full.md",
        FULL_RUN + "**Latency:** slowest AC-04 query 12.5 s; slowest AC-05 error 0.02 s\n",
    )
    assert metrics.g9(ALL_PASS)[1] == "no"


def test_phase_tag_resolves_an_annotated_tag_to_its_commit(
    metrics: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    listing = "\n".join(
        [
            f"{'1' * 40}\trefs/tags/phase5",
            f"{'2' * 40}\trefs/tags/phase5^{{}}",
            f"{'3' * 40}\trefs/tags/phase6",
            f"{'4' * 40}\trefs/tags/phase6^{{}}",
        ]
    )

    def fake_git(*args: str) -> str:
        # Like git: a ref pattern on ls-remote drops the peeled "^{}" lines.
        patterns = [a for a in args if a.startswith("refs/")]
        lines = listing.splitlines()
        return "\n".join(ln for ln in lines if not patterns or ln.split("\t")[1] in patterns)

    monkeypatch.setattr(metrics, "_git", fake_git)
    assert metrics.phase_tag("phase6", offline=False) == "4" * 40
    assert metrics.phase_tag("phase5", offline=False) == "2" * 40
    monkeypatch.setattr(metrics, "_git", lambda *args: f"{'5' * 40}\trefs/tags/phase6")
    assert metrics.phase_tag("phase6", offline=False) == "5" * 40  # lightweight tag
    monkeypatch.setattr(metrics, "_git", lambda *args: listing.split("\n")[0])
    assert metrics.phase_tag("phase6", offline=False) is None


def test_blocked_issues_lists_open_blocked_items(metrics: ModuleType, tmp_path: Path) -> None:
    write(
        tmp_path,
        "issues.md",
        "- [ ] **G5** Team 2 checks AC-08 — **blocked: Team 2 (P5-Q11)**\n- [ ] Not blocked\n"
        "- [x] Done — **blocked: old**\n",
    )
    assert metrics.blocked_issues() == ["**G5** Team 2 checks AC-08 — **blocked: Team 2 (P5-Q11)**"]


def test_every_file_read_and_write_names_utf8() -> None:
    """Without an encoding, Windows uses cp1252: write_text emptied docs/metrics.md and then
    failed on the ✅ in the goal table (2026-11-18). Checked in the source, so it also fails
    on Linux CI, where the default is already UTF-8."""
    import ast

    tree = ast.parse((ROOT / "scripts/metrics.py").read_text(encoding="utf-8"))
    missing = [
        f"line {node.lineno}: {node.func.attr}"
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"read_text", "write_text", "open"}
        and not any(
            kw.arg == "encoding"
            and isinstance(kw.value, ast.Constant)
            and kw.value.value == "utf-8"
            for kw in node.keywords
        )
    ]
    assert missing == []


def test_main_writes_utf8(
    metrics: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "metrics.md"
    monkeypatch.setattr(metrics, "render", lambda offline: "| G1 | ✅ | ≥ 95% |\n")
    monkeypatch.setattr(sys, "argv", ["metrics.py", "--offline", "--output", str(out)])
    metrics.main()
    written = out.read_bytes().decode("utf-8").replace("\r\n", "\n")  # Windows writes CRLF
    assert written == "| G1 | ✅ | ≥ 95% |\n"
