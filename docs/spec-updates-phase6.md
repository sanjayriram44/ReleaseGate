# Shared specification updates for Phase 6 (draft)

**Status: DRAFT, 2026-12-10.** Replacement text for each Phase 2 grading deduction and report text
fix in `docs/PHASE6_PREP.md` §3 (goal G6). Nothing here is applied yet: a person edits the shared
specification (the pod's Phase 2 report and its diagrams), Team 2 agrees to changes in the
shared sections (1–6), and the matching line in the Phase 6 section of `docs/issues.md` is ticked.
Section numbers are those of `docs/phase2_report.pdf`. Behavior described here is what both teams
agreed (`docs/decisions.md`) and what `docs/openapi.yaml` 1.1.0 says; where the text needs a fact
we don't have (hours, owners), it has a `[TO FILL: …]` placeholder and a question in the last
section.

| # | Deduction or fix | Section | Kind | Needs from people |
|---|---|---|---|---|
| A | 2.3 Hour estimates as ranges, per team (−0.25) | 2.3 (shared) | text | Both teams' hour ranges |
| B | 3.1 Security and quality requirements, with what is left out and why (−0.25) | 3.1 (shared) | text | Team 2 confirms the "left out" list holds for them |
| C | 3.2 Deadline status names in the diagrams (−0.25) | 3.2, 3.3 (shared) | diagrams + text | Someone redraws the two SVGs |
| D | 5.1 Required fields per report stage (−0.25) | 5.1/5.2 (shared) | text | — (already in the contract) |
| E | 7.1 Timer service and routes in the architecture diagram (−0.25) | 7.1 (Team 6), 2.1 (shared) | diagrams | Someone redraws the SVGs |
| F | 9.1 Who investigates each risk (−0.25) | 9.1 (Team 6) | text | The owner of each risk |
| G | 10 References numbered in order of first use (−0.25) | 10 (Team 6) and citing sections | renumbering | — |
| H | Report text fixes (`awareness_at`, AC-05 fault injection, scope-cut sentence) | 1.3, 4.3, 6.4 (shared) | text | Team 2 agrees |

---

## A. §2.3 Cost and feasibility estimate (grader: "Hour estimates need ranges and more detail for each team")

Replace items 1–5 and 7–8 of §2.3 with the table and notes below; keep item 6 (GenAI) except for
its last sentence, which is replaced as shown. The timer-service work in the old items 3 and 7 is
removed, since neither team built one.

> Estimated person-hours to deliver the common scope through Phase 6, per team. Ranges show the
> uncertainty; the low end assumes the coding assistant drafts most code and tests, the high end
> that people rewrite a large share of it.
>
> | Work area | What it covers | Team 2 (hours) | Team 6 (hours) |
> |---|---|---|---|
> | Design | Data model, deadline rules, report fields per stage, the Section 5 contract | [TO FILL] | [TO FILL] |
> | Implementation | REQ-01 to REQ-08 behind the Section 5 interface | [TO FILL] | [TO FILL] |
> | Integration | Vulnerability source (fixture records for tests; production source per §7), SBOM intake | [TO FILL] | [TO FILL] |
> | Validation | AC-01 to AC-10 suite, cross-team runs each phase, deadline edge cases, audit-log immutability, fixture checks | [TO FILL] | [TO FILL] |
> | Deployment | Hosting, persistent volume, backups, health checks, runbook | [TO FILL] | [TO FILL] |
> | **Total** | | [TO FILL] | [TO FILL] |
>
> GenAI (last sentence of item 6): People still write or review the deadline logic, the audit log
> and every expected value in the shared fixtures.
>
> Differences between teams: [TO FILL: one or two sentences per team on why its hours differ,
> e.g. prior experience with CycloneDX or FastAPI, hosting choice (Team 2: Cloud Run; Team 6: a
> Compute Engine VM), and how much each team relied on its coding assistant.]
>
> Risk to the estimate: if a team falls behind, it raises the issue with the pod first; any scope
> change needs both teams and instructor sign-off (see §6.4).

---

## B. §3.1 Requirements: security and quality (grader: "need more detail, including what is left out and why")

Add the following after REQ-08. It adds no new REQ identifiers (every REQ needs an acceptance
criterion in §4.1, and these are checked by the existing ones or are stated limits).

> **Quality requirements** (each applies to the REQ named and is checked by the AC named)
>
> - **Timeliness.** A CVE query answers within 10 s (REQ-03, AC-04); an unknown-CVE or
>   unreachable-source error within 15 s (REQ-04, AC-05).
> - **Correctness of matching.** 100% recall and 100% precision on the pod's seeded dataset, with
>   releases grouped by support status (REQ-03, AC-04). Ground truth is checked by one person per
>   team.
> - **Deadline accuracy.** Deadlines equal awareness + 24 h, awareness + 72 h and fix-available
>   + 14 days to the second under the shared test clock (REQ-06, AC-07, 0 s tolerance).
> - **Durability.** All stored data survives a process restart with no change and no timestamp
>   drift (REQ-08, AC-10).
> - **Determinism and time.** Every time the system computes uses one injectable reference clock;
>   inputs are RFC 3339 timestamps with a zone (`Z` or an offset) and outputs are UTC with a
>   trailing `Z` (REQ-05, REQ-06, AC-06, AC-07).
> - **Input validation.** Invalid input is rejected with HTTP 400 and the shared error shape
>   `{"error": {"code", "message"}}`, the message naming the problem, and nothing is stored
>   (REQ-02, REQ-05, AC-03, AC-06).
> - **Interoperability.** The Section 5 contract is the only interface; each team's service
>   matches it exactly (paths, status codes, schemas), so either team's tests run against either
>   service (AC-01 to AC-10).
>
> **Security requirements**
>
> - **Integrity of the evidence trail.** Every state change writes one audit entry (time from the
>   reference clock, `X-User-Id`, action, entity) in the same transaction as the change; no
>   interface edits or deletes an entry, and PATCH or DELETE on an entry returns 405 (REQ-08,
>   AC-09).
> - **Attribution.** Every state-changing request carries a non-empty `X-User-Id` header, or it is
>   rejected with 400 (REQ-05, REQ-08).
> - **No legal or external action.** The system never submits a report to an authority and never
>   decides reportability or awareness; people do both (REQ-05, REQ-07; §2.2).
> - **Minimal data.** The system stores release metadata, component lists, incident timestamps,
>   classifications and the report text people enter, plus user identifiers. No secrets are kept
>   in source control.
>
> **Left out, and why**
>
> - **Authentication and authorization.** `X-User-Id` is self-asserted and only attributes
>   changes in the audit log. Cross-team and course testing must be able to call either team's
>   service without shared credentials, and the evaluation deployments hold synthetic data only. A
>   production deployment would need authentication before holding real data.
> - **Test endpoints are open on the evaluation deployments.** `/api/v1/test/*` (reset, clock,
>   vulnerability source) and the `/test/*` harness let any caller reset data or move the clock.
>   They are required for automated cross-team tests, and each team's production configuration
>   turns them off.
> - **Tamper-proof audit storage.** Immutability is enforced by the application and the database
>   (triggers), not against someone with write access to the database file or host, who could
>   alter or replace it. Backups limit the damage; signed or write-once audit storage is out of
>   scope.
> - **Encryption in transit.** Not required by the common specification; each team states its
>   deployment's choice (evaluation data is synthetic).
> - **High availability and scale.** Each service is a single instance with no availability
>   target beyond an uptime monitor; the pod's load is a few test runs at a time.
> - **Rate limiting and denial-of-service protection.** Not needed for evaluation traffic.
> - **Personal-data handling (privacy).** Not applicable beyond user identifiers: the system
>   stores no other personal data.
> - **Accessibility and user interface.** Not applicable: the system is an HTTP API with no user
>   interface.

---

## C. §3.2 Behavioral and information models (grader: "Deadline status names do not match between the diagrams and the API")

The two SVGs (`3.1_information.svg`, `3.1_behavior.svg`) need redrawing. The new content, using the
API's names (`docs/openapi.yaml` `Incident`, `Deadline`, `ReportData`, `AuditEvent`):

**Information schema** (REQ-01, REQ-02, REQ-05, REQ-06, REQ-07, REQ-08)

> - RELEASE: `release_id`, `product`, `version`, `support_end_date` (date). Support status is
>   derived, never stored.
> - COMPONENT (of a release, from its latest valid SBOM): `name`, `version`, `purl` (nullable).
> - INCIDENT: `incident_id`, `cve_id` (nullable), `awareness_at`, `created_by`,
>   `classification` (`mandatory` | `voluntary`), `rationale`, `fix_available_at` (nullable).
> - DEADLINE (computed on read, one per stage; not stored): `stage` (`early_warning` |
>   `vulnerability_notification` | `final_report`), `deadline_at` (null when `not_applicable`),
>   `submitted_at` (nullable), `status` (`pending` | `met` | `overdue` | `not_applicable`).
> - SUBMISSION (stored): `stage`, `submitted_at`, at most one per stage.
> - REPORT_DATA (stored, one per incident and stage): the stage's fields as JSON (§5.1).
> - AUDIT_EVENT (append-only): `event_id`, `timestamp`, `user_id`, `action`, `entity_type`,
>   `entity_id`, `details`.
>
> Remove from the old diagram: `timer_id`, the `waiting` status, `due_utc`, the `_utc` field
> names, CASE and LOG_ENTRY (renamed INCIDENT and AUDIT_EVENT).
>
> Invariants (replace the old list):
> - Support status is derived: supported ⇔ the reference date ≤ `support_end_date`. Never stored.
> - A release holds the components of its latest valid SBOM only (replace on upload).
> - Deadline status is computed from stored timestamps and the reference clock on every read. No
>   timers, no stored status, no alerts.
> - AUDIT_EVENT is append-only: no update or delete path exists. One entry per change, in the
>   same transaction; all data survives restart.
> - Stage report output = that stage's fields as JSON, plus `missing_fields` naming every
>   required field that is missing (§5.1).

**Behavior: incident deadlines** (REQ-05, REQ-06), replacing the timer state machine

> Each of the three deadlines has one of four statuses, computed when the incident is read:
>
> | Status | When |
> |---|---|
> | `not_applicable` | The incident is voluntary, or it is the final report and no `fix_available_at` is recorded yet. `deadline_at` is null. |
> | `pending` | No submission for the stage, and the clock is at or before `deadline_at`. |
> | `met` | A submission at or before `deadline_at`. Final. |
> | `overdue` | No submission and the clock is past `deadline_at` (from one second later), or a submission after `deadline_at` (it stays `overdue` with `submitted_at` set). |
>
> `deadline_at`: early warning = `awareness_at` + 24 h; vulnerability notification =
> `awareness_at` + 72 h; final report = `fix_available_at` + 14 days.
>
> Remove: the `Waiting` and `Late` states, "timer set", "timer fires", the rules about the
> durable timer service, alerts to Compliance and Engineering, cancelling timers, and re-creating
> timers on startup.

**§3.3 Model explanation**: replace the paragraph from "Deadlines work like alarm clocks." to
"...can never quietly lose one." with:

> Deadlines are computed, not scheduled. The system stores the awareness time, the fix-available
> time and each submission time, and every time an incident is read it compares them with the
> reference clock to give each stage `pending`, `met`, `overdue` or `not_applicable`. Nothing
> about a deadline is stored, so a restart can't lose or change one, and both teams get the same
> answer from the same inputs and clock.

---

## D. §5.1 Interface contract (grader: "Did not say which fields are required for each report stage")

Already in the contract: `docs/openapi.yaml` 1.1.0, `ReportData` `x-fields-by-stage` (agreed with
Team 2 as P5-Q1/P5-Q2, contract commit `0b3432d`). Add to the report text, under §5.2 item 8
("Store and generate report data"), after "Constraints: Partial input is allowed…":

> Fields by stage (CRA Art. 14(2); `ReportData` `x-fields-by-stage` in the contract). A required
> field is listed in `missing_fields` when it is absent, null, an empty or whitespace-only
> string, or an empty array; an optional field never is.
>
> | Stage | Required | Optional |
> |---|---|---|
> | `early_warning` (Art. 14(2)(a)) | `member_states` | — |
> | `vulnerability_notification` (Art. 14(2)(b)) | `product_information`, `exploit_nature`, `vulnerability_nature`, `corrective_measures_taken`, `user_mitigations` | `sensitivity` |
> | `final_report` (Art. 14(2)(c)) | `vulnerability_description`, `severity`, `impact`, `corrective_measure_details` | `malicious_actor_information` |
>
> A PUT replaces the stage's data and returns the stage's generated report. A field of another
> stage, an unknown field or a wrong type is 400 naming the field. `member_states` is an array of
> non-empty strings; every other field is a string.

---

## E. §7.1 Architecture and data flow (grader: "Diagram shows a timer service… Some API routes also do not match")

`7.1.svg` needs redrawing; the §2.1 boundary diagram has the same timer service and stored-SBOM
items, so fix both. Changes:

**Remove**
- The "Durable timer service" (external) and the "Timer client" boxes, with their arrows (7.1);
  the "Durable timer service · retained" lane, its "timer state" and "expiry triggers" arrows,
  and its line under "Responsibilities retained" (2.1).
- "Team chat or email receives overdue alerts" (7.1); "Receive deadline alerts and escalations"
  and "Alerts and escalations as deadlines near or pass" (2.1). There are no push alerts; status
  shows on every read.
- "Pull a stored SBOM when asked `GET /releases/{id}/sbom`", "returns stored SBOMs" and the
  importers' "Ask for an SBOM copy" arrow (7.1); "Return the stored SBOM for a release" (2.1). The
  contract has no such route and the system keeps the component list, not the raw document.

**Change**
- "Cases and deadlines: records awareness and class / sets a timer per deadline / marks overdue
  when one fires" → "Incidents and deadlines: records awareness, classification, fix and
  submissions / computes each deadline's status on read from the reference clock".
- Entry point "checks the token" → "reads `X-User-Id` (no authentication)".
- Database "engine still undecided" → "SQLite on a persistent volume"; its contents → releases,
  components, incidents, submissions, report data, audit log.
- Vulnerability source "Dependency-Track or the pod dataset (undecided)" → "fixture records
  (`PUT /api/v1/test/vulnerability-source`); production source pending instructor sign-off".
- Footer "Still open…" → "Still open: the production vulnerability source."
- Routes, to match the contract (all under `/api/v1`):

| Diagram today | Contract route |
|---|---|
| `POST /releases` | `POST /api/v1/releases` |
| `POST /releases/{id}/sbom` | `PUT /api/v1/releases/{releaseId}/sbom` |
| `GET /releases/{id}/sbom` | remove; the stored inventory is `GET /api/v1/releases/{releaseId}/components` |
| `POST /cases` | `POST /api/v1/incidents` |
| `POST /cases/{id}/events` (submission or fix) | `POST /api/v1/incidents/{incidentId}/submissions`; `PATCH /api/v1/incidents/{incidentId}` (`fix_available_at`) |
| `GET /cases/{id}/report/{stage}` | `PUT /api/v1/incidents/{incidentId}/report-data/{stage}`, then `GET /api/v1/incidents/{incidentId}/reports/{stage}` |
| `GET /cves/{cve_id}` | `GET /api/v1/vulnerabilities/{cveId}/affected-releases` |
| (missing) | `GET /api/v1/releases/{releaseId}`, `GET /api/v1/incidents/{incidentId}`, `GET /api/v1/audit-logs` |

---

## F. §9.1 Priority risks (grader: "Did not say who will investigate either risk")

In each risk, rename "Investigation proposal, owner, and deadline" so the owner is stated, and add
an outcome line. Both risks are resolved; the outcomes are recorded facts.

> **Risk 1.** Investigation proposal, owner, and deadline: Owner: [TO FILL: name]. We will set up
> a test instance… *(rest unchanged)*
>
> Outcome (2026-10-17): the spike (`spikes/dependency_track/RESULTS.md`) met the timing and recall
> targets only after waiting for Dependency-Track's processing and mirroring the NVD (about
> 17 minutes cold, 6.6 GB), so the pod took the fallback: both teams match purls against
> fixture vulnerability records loaded through `PUT /api/v1/test/vulnerability-source`. A local
> OSV snapshot as the production source waits for instructor sign-off.
>
> **Risk 2.** Investigation proposal, owner, and deadline: Owner: [TO FILL: name]. We will review
> Article 14 [1]… *(rest unchanged)*
>
> Outcome: the pod kept `awareness_at` as a field a person supplies (REQ-05); the system never
> infers it, so AC-06 and AC-07 give the same deadlines on both teams.

---

## G. §10 References (grader: "References are not numbered in order of first use")

Order of first use in the report today (§7.2 is the first section with citations): Temporal,
CRA, SQLite copyright, CycloneDX, Dependency-Track repository, OSV, FastAPI, Dependency-Track
Docker guide, TheHive, PostgreSQL, SQLite appropriate uses. Syft (old [5]) is never cited.

If the §3.1 text in B is adopted, cite the CRA there first by changing the first requirement's
source to "Source: [1, Art. 13(8)]", so the CRA stays [1]. Then renumber:

| Old | New | Source |
|---|---|---|
| [1] | [1] | CRA, Regulation (EU) 2024/2847 |
| [7] | [2] | Temporal |
| [11] | [3] | SQLite Copyright |
| [8] | [4] | CycloneDX Specification Overview |
| [3] | [5] | Dependency-Track GitHub repository |
| [9] | [6] | OSV |
| [10] | [7] | FastAPI |
| [2] | [8] | Dependency-Track "Deploying Docker Container" |
| [4] | [9] | TheHive Licenses |
| [6] | [10] | PostgreSQL License |
| [12] | [11] | SQLite "Appropriate Uses" |
| [5] | — | Syft: remove (never cited) |

Every in-text citation changes with the table, in §7.2, §7.3, §7.4, §8.1 and §9.1 (for example
"Dependency-Track [2, 3]" in Risk 1 becomes "[5, 8]"). The reference list is then printed in the
new order with the entries' text unchanged.

---

## H. Report text fixes (shared sections)

1. **§1.3, "Remaining disagreements"**: "by treating awareness_time as a user-supplied field
   (REQ-05)" → "by treating `awareness_at` as a user-supplied field (REQ-05)". Search the whole
   report for `awareness_time` and replace each one.
2. **§4.3 Independent evaluation**: replace "AC-05 and AC-10 also send requests and check outputs
   through the web interface, but require the evaluating team to use the test-runner environment
   to stop the mock vulnerability service for fault injection (AC-05) and to restart the
   application process before running an automated diff on pre- and post-restart JSON state
   snapshot artifacts (AC-10)." with:

   > AC-05 runs entirely through the web interface: the evaluator makes the vulnerability source
   > unreachable with `PUT /api/v1/test/vulnerability-source` and `{"mode": "unreachable"}`; no
   > service is stopped. AC-10 runs in two steps: the evaluating team's tester seeds the target and
   > saves a JSON snapshot, the target's owner restarts the service, and the tester sets the same
   > clock and compares the state with the snapshot exactly.
3. **§6.4 Sequencing rationale**: replace the last sentence ("If progress falls behind, the pod
   would reduce scope by dropping…") with:

   > Any scope change needs both teams and instructor sign-off.

---

## Other outdated statements noticed (not graded; for the same edit pass)

- §2.1 assumption 4 ("until the open Section 9 question is settled"): settled; replace on upload
  is agreed.
- §5.2 general data rules: "Timestamps use ISO 8601 UTC format with a trailing Z" → inputs are RFC
  3339 with `Z` or a numeric offset (lowercase `t`/`z` accepted); outputs are UTC with a trailing
  `Z` (`docs/decisions.md`, Q1 and P5-Q9).
- §7.3 describes a Dependency-Track container on an 8 GB VM; Team 6 runs one API container (plus
  its tester) on an e2-medium VM with the fixture source.
- §7.2 Decision 2 (reuse Dependency-Track) was replaced by the Risk 1 fallback.

## Questions for the team

1. **Hours (A):** each team's low–high hours per work area through Phase 6, and one sentence on
   why the teams differ. Who collects Team 2's?
2. **Risk owners (F):** who is named for Risk 1 (the Dependency-Track spike of 2026-10-17; its
   commits are Daksh Agarwal's) and for Risk 2 (awareness)?
3. **Security and quality text (B):** does Team 2 agree with the "left out" list, in particular
   encryption in transit (Team 2's service is HTTPS on Cloud Run; ours is plain HTTP)?
4. **Diagrams (C, E):** who redraws `3.1_information.svg`, `3.1_behavior.svg`, `7.1.svg` and the
   §2.1 boundary diagram, and in what tool?
5. **References (G):** the rubric asks for 5–8 sources and the report has 12 (11 once Syft is
   removed). Trim to 8, or leave as is since only the order was marked down?
6. **Where the edits go:** is the shared specification re-submitted in Phase 6, or kept as a
   living document only? (Depends on the Phase 6 assignment text.)
