# Phase 6 goals

**Status: confirmed (G2–G9); G1 pending the Phase 6 assignment text.** Confirmed by a team
member before any Phase 6 feature code (`docs/PHASE4_HANDOFF.md` §0.1). The Phase 2 report sets milestones only for
Phases 3–5 (§6.1–6.3); it mentions Phase 6 only as the end of the cost estimate (§2.3). So these
goals come from what the Phase 2 report committed to and is still undelivered, listed with
sources in `docs/PHASE6_PREP.md`. **G1 can't be written until we have the Phase 6 assignment
text**; the rest hold whatever Phase 6 asks for. The confirmed Phase 5 goals are in git history
(`280e8d5:docs/goals.md`).

| Goal | Measure | Target | Source in the Phase 2 report | How it is measured |
|---|---|---|---|---|
| G1 Phase 6 deliverables | **TBD from the Phase 6 assignment text** | 100% of graded deliverables | — | Set once `docs/phase6_assignment.md` exists |
| G2 No regressions, all ten ACs | AC-01..AC-10 in CI **and** live; contract test (no missing or extra codes); every existing test | 100% | §4.1 (AC-01..AC-10), §5.1 | In-process tester run per AC and full `pytest`; live: the latest `Mode: full` deploy report's `Result:` and `**AC-10:**` lines |
| G3 Interoperability (graded) | Final cross-team runs, **both** directions, all ACs in scope, each with a written report | ≥ 95% each way; every failure has an owner | §4.3, §5.3, §6.3 ("run the automated test suite against podmates' live deployed API URLs") | `Result: X/Y passed (in scope)` line of the latest report per direction. Today only ours → Team 2 is written (89/89, 2026-12-06); Team 2 → ours (393/395) has no report |
| G4 Agreed behavior built | Every pod answer in `docs/decisions.md` marked agreed is implemented and tested | 100% | §1.3, §9.2 | Each agreed row maps to a passing test. Today one is missing: an SBOM with no `Content-Type` → 400 (P5-Q9, issue 3b) |
| G5 Human-verified correctness | Each `needs-human-review` item reviewed by a named team member; shared fixtures (AC-04, AC-08) checked by one person per team | All of them | §4.2, §8.2 ("ground truth is human-verified"; people check deadlines and the audit log) | Names and dates in `docs/decisions.md`, `fixtures/README.md` and `docs/issues.md`. Open: deadline logic `0f2e32e`, timestamp formatter `2591c73`, report logic, `docs/audit-immutability.md`, design requirements; Team 2's fixture checker |
| G6 Specification and docs current | Every Phase 2 grading deduction and outdated spec statement fixed in the shared specification; README and known limitations match the deployed system | All 7 deductions + report text fixes | Grading notes on 2.3, 3.1, 3.2, 5.1, 7.1, 9.1, 10 | Checklist in `docs/PHASE6_PREP.md` §3, ticked in `docs/issues.md` |
| G7 Healthy deployment and operations | Live `/health` commit = tagged commit; post-deploy checks pass; uptime monitor on `/health`; backup restore tried once | Every deploy; both ops items done | §7.3 (deployment, backups, uptime monitor, signals) | As Phase 5 G6, plus a deploy report noting the monitor and the restore test |
| G8 Test strength and audit integrity | Line coverage of `app/`; audit immutability test | ≥ 85% and ≥ `.coverage-baseline` (99.37%); always passes | §7.4, REQ-08 | `pytest --cov=app`; `tests/unit/test_audit_immutability.py` |
| G9 Timeliness | AC-04 query latency; AC-05 error latency | ≤ 10 s; ≤ 15 s | AC-04, AC-05 | Latest `Mode: full` deploy report's `Latency:` line |

Test-report convention (unchanged): `docs/test-reports/YYYY-MM-DD-<cross-team-ours-to-team2 |
cross-team-team2-to-ours | deploy>.md`, each with a `Result: X/Y passed` line (`(in scope)` for
cross-team runs), the commit SHA, and every failure with its owner.

Confirmed by: Daksh Agarwal, 2026-12-10 (G2–G9; G1 to be set from the assignment text)
