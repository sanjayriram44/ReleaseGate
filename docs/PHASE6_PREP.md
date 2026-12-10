# Phase 6 preparation

**Written 2026-12-10, before any Phase 6 work.** Goals: `docs/goals.md` (G2–G9 confirmed by
Daksh Agarwal, 2026-12-10; G1 waits for the assignment text). Open tasks: `docs/issues.md`.

## 1. Starting point

- `main` is `280e8d5` (docs only since the `phase5` tag on `2106a76`). Live
  `http://136.116.160.182:8080/health` reports commit `2106a76`; the tester on `:8081` answers.
- Phase 5 goals: six of seven met. G3 (interoperability) wasn't measurable because only one
  direction has a written report (`docs/metrics.md`, 2026-11-23).
- Latest cross-team result: ours → Team 2, 89/89, rerun 2026-12-06 for the Phase 4 regrade.

## 2. What the Phase 2 report says about Phase 6

Reviewed: `docs/phase2_report.pdf` (all 60 pages, including the grading notes) and the Word
version of the same document. **The report defines no Phase 6 goals.** Its milestones (§6.1–6.3)
cover Phases 3–5, and Phase 6 appears once, in §2.3: "estimate the cost … to deliver this scope
through Phase 6". So Phase 6 goals come from two places:

1. **The Phase 6 assignment text** (we don't have it; it sets G1).
2. **What the Phase 2 report committed to and still isn't delivered**, below. These hold
   whatever Phase 6 asks for, because the report promised them for the whole project.

## 3. Phase 2 commitments still open

| # | Commitment | Phase 2 source | State today | Goal |
|---|---|---|---|---|
| 1 | Run the suite against the podmate's live URL, and be run by them | §4.3, §5.3, §6.3 | Ours → Team 2 written (89/89). Team 2 → ours ran (393/395) but has **no report** | G3 |
| 2 | Pod answers are implemented the same way by both teams | §1.3, §9.2 | Agreed but not built: SBOM with **no** `Content-Type` → 400 (P5-Q9; issue 3b, deferred to "the next phase") | G4 |
| 3 | Ground truth is human-verified; people check deadline and audit-log code | §4.2, §8.2 | Team 6 checked the AC-04 fixtures (Donovan Baran). **Team 2's checker never named** (P5-Q11) for AC-04 or AC-08. Reviews still owed: deadline logic `0f2e32e`, formatter `2591c73`, report logic, `docs/audit-immutability.md`, `docs/design-requirements.md` | G5 |
| 4 | Backups and an uptime monitor | §7.3 | Nightly backups run (copies seen 2026-11-16..18); **restore never tried**. **No uptime monitor** | G7 |
| 5 | Production vulnerability source (Risk 1 fallback) | §7.2, §9.1 | Fixture source only. Spike recommends a local OSV snapshot; **instructor sign-off** needed (decision Q8) because §2.2 names Dependency-Track as the only CVE source | decide with team |
| 6 | Keep the common specification current | Phase 2 grading notes | See the checklist below | G6 |

### Spec housekeeping checklist (Phase 2 grading deductions, still open)

- [ ] **2.3 (−0.25)** Hour estimates as ranges, per team.
- [ ] **3.1 (−0.25)** Security and quality requirements in more detail, including what is left
  out and why (no authentication, open test endpoints on the evaluation server, audit
  immutability limited by file access, single instance).
- [ ] **3.2 (−0.25)** Deadline status names in the diagrams: `pending` / `met` / `overdue` /
  `not_applicable`; drop `Waiting` / `Late`.
- [~] **5.1 (−0.25)** Required fields per report stage: **done in `docs/openapi.yaml`**
  (`x-fields-by-stage`, contract 1.1.0); not yet in the shared report text.
- [ ] **7.1 (−0.25)** Remove the timer service from diagrams 2.1, 3.1 and 7.1; align 7.1 routes
  with the contract; remove deadline alerts; remove "return the stored SBOM".
- [ ] **9.1 (−0.25)** Name an owner for each risk.
- [ ] **10 (−0.25)** Number references in order of first use.
- [ ] Report text: `awareness_time` → `awareness_at` (§1.3); AC-05 uses
  `PUT /test/vulnerability-source` with `mode: unreachable` (§4.3); replace the §6.4 scope-cut
  sentence with "any scope change needs both teams and instructor sign-off".

## 4. What we need from the team before starting

| Need | Why | Blocks |
|---|---|---|
| **Phase 6 assignment text**, saved as `docs/phase6_assignment.md` | Defines G1 and the deliverables. Phase 3 lost 55 points on a harness format we guessed | G1, any harness or tester change |
| Phase 4 and Phase 5 grades and grader feedback | Each piece of feedback becomes an issue | Issue list |
| Phase 6 deadline, and whether the VM must stay up (and for how long) | Billing, and whether graders test again | G7, cost |
| Team 2: their checker for the AC-04 and AC-08 fixtures, and a written report of their 393/395 run against us | Human-verified ground truth; G3 both ways | G3, G5 |
| Whether to pursue the production vulnerability source (instructor sign-off) | It's a shared-scope change | Commitment 5 |

## 5. First steps once the goals are confirmed

1. Update `scripts/metrics.py` to measure the Phase 6 goals and regenerate `docs/metrics.md`.
2. Add a "Phase 6" section to `docs/issues.md`: one checkbox per item in §3 and per Phase 6
   deliverable, each with the test or document that proves it.
3. Write a Phase 6 handoff (`CLAUDE.md`, moving the Phase 5 one to `docs/PHASE5_HANDOFF.md`)
   from the assignment text, in the same form as the Phase 4 and 5 handoffs.
4. Start with the work that needs no answers: issue 3b (missing `Content-Type` → 400, already
   agreed), with its test first.
