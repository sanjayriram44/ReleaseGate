# Regulatory compliance case: EU Cyber Resilience Act

**System:** ReleaseGate, release `cdf86de` (tag `phase6`, deployed 2026-12-14 UTC), contract `docs/openapi.yaml` 1.1.0.
**Regulation:** Regulation (EU) 2024/2847, the Cyber Resilience Act (CRA) [1].
**Obligations come from:** the pod's Phase 2 report (`docs/phase2_report.pdf`): §1.1 problem
statement, §2.2 scope, §3.1 requirements REQ-01..REQ-08 with their CRA sources, and the Q2.1
workflow. The obligations and their CRA provisions below are the ones that report established;
this document does not add new legal interpretation.
**Status:** draft, written 2026-12-12; needs a team member's review (it makes claims about
legal scope).

## 1. Claim, scope and what "supported" means

**Top claim.** ReleaseGate gives a manufacturer's security and compliance staff the records,
computations and report data they need to meet the CRA obligations below, for the parts the pod
put in scope, and it leaves every legal decision and every submission to a person.

**What "supported" means here.** ReleaseGate is a tool for a manufacturer; it doesn't make the
manufacturer compliant. An obligation is:

- **supported** when the system provides the capability the requirement asks for and an
  acceptance criterion passes on the final release;
- **partial** when the capability exists but a named limitation stops it from fully serving the
  obligation in real use;
- **unresolved** when the obligation, or part of it, is not addressed.

**Decisions retained by people (by design, Phase 2 §2.2 "Excluded").** Whether an incident is
legally reportable, when the manufacturer became aware, the report text, and the submission to
ENISA, CSIRTs or anyone else. ReleaseGate records these decisions; it never makes them. This is
the main control against the system giving false legal assurance.

## 2. Obligation → requirement → controls → evidence → status

Evidence is from the final release `cdf86de`: CI run
https://github.com/sanjayriram44/ReleaseGate/actions/runs/49184502174 (all 8 stages green; 546
tests passed), the full live run on the deployed system on 2026-12-13 (122/122 passed, tester
114/114, AC-10 PASS; `docs/test-reports/2026-12-13-deploy-full.md`, on `0b6b5b7`, whose `app/`
and `tester/` code is identical to `cdf86de`'s), Team 2's suite against the deployed `cdf86de`
(`docs/test-reports/2026-12-13-cross-team-team2-to-ours.md`), and the documents named.
Test paths are under `tests/`.

### O1. Handle vulnerabilities during the support period — Art. 13(8) [1]

- **Requirement:** REQ-01 (register a release with a support-period end date; treat it as
  supported until that date).
- **Controls and design decisions:**
  - The support-end date is supplied by a person when the release is registered; the system
    doesn't choose the support period.
  - Support status is **computed on every read** from the stored date and one injectable clock
    (`app/services/releases.py`, `app/clock.py`), so it can't go stale, and nothing derived is
    stored.
  - A release with no valid date is rejected (400) and nothing is stored; a duplicate
    product+version is 409.
  - Every registration is audited (O7).
- **Evidence:** AC-01, 9/9 required tester checks (`ac01.*`); `acceptance/test_ac01_fixture.py`,
  `acceptance/test_releases.py`; `unit/test_support_status.py` (past, today, future, and the
  boundary + 1 s).
- **Status:** **supported.**

### O2. Identify and document components, including a machine-readable SBOM — Annex I, Part II(1) [1]

- **Requirement:** REQ-02 (store a CycloneDX JSON SBOM's components against a registered
  release; reject invalid files with the reason).
- **Controls and design decisions:**
  - Accepts CycloneDX JSON 1.4–1.6, validated against the CycloneDX schema
    (`app/services/sbom_validation.py`); nested components are flattened so every component at
    every depth is recorded.
  - A component without a version, a malformed or non-CycloneDX document, a wrong media type or
    an unregistered release is rejected with a stated reason, and **nothing is stored**: the
    previous components stay unchanged (atomic replace, `app/services/sbom.py`).
  - Each store or replace is audited (`SBOM_STORED` / `SBOM_REPLACED`).
- **Evidence:** AC-02 (5/5) and AC-03 (6/6 plus 3 media-type decision checks);
  `acceptance/test_sbom.py`, `acceptance/test_sbom_media_type.py`,
  `unit/test_sbom_validation.py`; tester check `contract.invalid_keeps_existing`.
- **Status:** **supported** for recording and validating SBOMs. Generating or attesting SBOMs is
  out of scope by design (Phase 2 §2.2: the CI/CD pipeline does it).
- **Limitation:** one current SBOM per release; a replacement is audited but the previous
  component list is not kept (Phase 2 report §2.1, assumption 4).

### O3. Identify which releases a vulnerability affects, so it can be addressed — Annex I, Part II(1)–(2) [1]

- **Requirements:** REQ-03 (return every release containing an affected component, grouped by
  support status, 100% recall on the seeded dataset); REQ-04 (say explicitly when the CVE is
  unknown or the source is unreachable, never an empty answer).
- **Controls and design decisions:**
  - Matching by package URL against stored components (`app/services/matching.py`), grouped into
    supported and unsupported releases using O1's computed status.
  - Unknown CVE → 404 `CVE_UNKNOWN`; unreachable source → 503, checked first
    (`app/services/vulnerability_source.py`). An empty list is only returned for a known CVE
    that affects nothing, so "no results" can't be mistaken for "safe".
- **Evidence:** AC-04 (6/6: 100% recall and precision on the 5 fixture CVEs, slowest live
  query 0.10 s on 2026-12-13); AC-05 (3/3); `acceptance/test_ac04_fixture.py`,
  `acceptance/test_cve_query.py`.
- **Status:** **partial.**
- **Why partial:** only the built-in fixture vulnerability source exists. The Phase 2 plan named
  Dependency-Track as the source; a local OSV snapshot was proposed instead and still needs
  instructor sign-off (`docs/decisions.md`, Q8). The AC-04 expected results were checked by our
  team (Donovan Baran) but not yet by Team 2's named checker.
- **Consequence:** the matching and error handling are verified, but the system can't answer for
  real CVEs until a real source is connected.

### O4. Record awareness and classify the case (mandatory or voluntary) — Art. 14(1); Art. 15 [1]

- **Requirement:** REQ-05 (record awareness time in UTC, the user, and a mandatory or voluntary
  classification with a rationale).
- **Controls and design decisions:**
  - `awareness_at` is **supplied by a person**; the system never infers awareness (pod decision,
    Phase 2 §1.3, because when awareness starts is a legal question).
  - Classification and a non-empty rationale are required; strict timestamp parsing (timezone
    required, converted to UTC; a trailing newline is rejected) so the deadlines in O5 start from
    exactly the time entered.
  - Voluntary cases (Art. 15) are recorded with no deadlines (`not_applicable`).
  - Creation is audited (`INCIDENT_CREATED`) with the user and the clock time.
- **Evidence:** AC-06 (5/5); `acceptance/test_incidents.py`
  (`test_ac06_voluntary_incident_has_no_deadlines`), `acceptance/test_trailing_whitespace.py`,
  `acceptance/test_lowercase_t_z.py`.
- **Status:** **supported.**

### O5. Meet the reporting deadlines for an actively exploited vulnerability — Art. 14(2)(a)–(c) [1]

- **Requirement:** REQ-06 (for a mandatory case: awareness + 24 h, awareness + 72 h, and
  fix-available + 14 days; each shown as pending, met or overdue from the recorded submission
  times).
- **Controls and design decisions:**
  - Deadlines are **computed on read** by pure functions (`app/services/deadlines.py`) from the
    stored awareness, fix and submission times and the clock; nothing is stored that could drift,
    and the result survives restarts (O7).
  - 0-second tolerance: a submission at the deadline is `met`; one second later is `overdue`. A
    late submission stays `overdue` with its time recorded, so lateness can't be hidden.
  - The final-report deadline exists only once a person records when the corrective measure
    became available (`PATCH /incidents/{id}`).
  - Each recorded submission is audited (`SUBMISSION_RECORDED`); a second submission for the
    same stage is 409.
- **Evidence:** AC-07 (6/6); `unit/test_deadlines.py` (every boundary, month and year rollover,
  leap day, offsets); `unit/test_clock.py`.
- **Status:** **supported** for computing and showing deadlines.
- **Limitation:** no reminders or alerts. The Phase 2 workflow showed "deadline alerts and
  escalations"; the pod decided against a timer service (`docs/decisions.md`), so staff must look
  at the case to see an approaching deadline. Consequence: a deadline can pass unnoticed if nobody
  checks; the status then shows `overdue`.

### O6. Prepare the content of each report stage — Art. 14(2)(a)–(c); submission through the single reporting platform — Art. 16 [1]

- **Requirement:** REQ-07 (output JSON with the stage's fields, listing any missing ones).
- **Controls and design decisions:**
  - One stage-to-field table drawn from Art. 14(2) (`STAGE_FIELDS` in
    `app/services/reports.py`; `x-fields-by-stage` in `docs/openapi.yaml`): early warning (a)
    needs `member_states`; the vulnerability notification (b) needs product information, the
    nature of the exploit and vulnerability, corrective measures taken and user mitigations,
    with `sensitivity` optional ("where applicable"); the final report (c)(i)–(iii) needs the
    description, severity, impact and corrective-measure details, with
    `malicious_actor_information` optional ("where available").
  - `missing_fields` lists every required field that is absent or empty, so incompleteness is
    visible before anyone submits.
  - Report text is **stored and returned exactly as sent**: the system never writes, rewords or
    fills in report content, and never submits it. A person submits through the Art. 16
    platform; ReleaseGate only prepares the data (Phase 2 report §2.1, assumption 2).
  - Storing report data is audited (`REPORT_DATA_STORED`, field names only, not the text).
    Generating a report stores and audits nothing.
- **Evidence:** AC-08 (41/41); `acceptance/test_reports.py`
  (`test_values_are_stored_exactly_as_sent`, `test_nothing_stored_lists_every_required_field`),
  `unit/test_reports.py`; field mapping agreed with Team 2 (P5-Q1, `docs/decisions.md`).
- **Status:** **supported** for preparing report data; submission is a human step by design.
- **Limitation:** the AC-08 fixture's expected results are not yet signed off by either team's
  named checker, so they are verified against our own reading of Art. 14(2).

### O7. Keep evidence of what was done, by whom and when — Art. 14 evidence requirements (Phase 2 REQ-08 source)

- **Requirement:** REQ-08 (log every change with its time and user; don't allow log entries to be
  edited; keep all data across restarts).
- **Controls and design decisions:**
  - Every state change writes an audit entry **in the same transaction** as the change, so there
    is never a change without its record (`app/services/audit.py`, the only INSERT); a rejected
    request writes nothing.
  - `PATCH` and `DELETE` on audit entries always return 405; SQLite triggers reject any `UPDATE`
    or `DELETE` on the table, including `INSERT OR REPLACE` over an existing entry.
  - The only code that removes audit rows is the test reset, which refuses unless test endpoints
    are enabled (`Database.reset()`); a production-configured app doesn't mount it.
  - Data lives in SQLite on a Docker named volume, with nightly backups outside the volume.
- **Evidence:** AC-09 (9/9); AC-10 (state identical after a real container restart, in CI on
  every push and live on 2026-12-13); `unit/test_audit_immutability.py` (static scan of `app/`
  plus trigger tests), `unit/test_reset_gate.py`, `acceptance/test_ac09_audit.py`,
  `acceptance/test_audit.py`, `acceptance/test_audit_coverage.py` (every state-changing route has
  an audit test); `docs/audit-immutability.md`.
- **Status:** **partial.**
- **Why partial:** (1) the user in each entry is the `X-User-Id` header, which identifies the
  caller but is **not authenticated** (Phase 2 §5: authentication is outside the common scope),
  so attribution is only as trustworthy as the callers. (2) Anyone with write access to the
  SQLite file on the VM can drop the triggers; nightly backups are the mitigation, and restoring the newest one
  was tested on 2026-12-13 (integrity check `ok`, audit log and data intact;
  `docs/test-reports/2026-12-13-deploy-full.md`). (3) On the evaluation deployment the test reset is enabled and wipes the log
  (synthetic data only).
- **Consequence:** the log is reliable evidence against changes made through the API, but not
  against a compromised host, and not as proof of identity.

## 3. Obligations or parts outside scope (unresolved by design)

| Obligation | Provision | Why it is out of scope | Consequence |
|---|---|---|---|
| Final report for a severe incident within one month | Art. 14(4)(c) [1] | Excluded in Phase 2 §2.2 | Staff must track it outside ReleaseGate |
| Submitting notifications to ENISA or CSIRTs | Art. 16 [1] | No public submission API; a person submits (Phase 2 §2.1, assumption 2) | Submission times are recorded only when a person enters them |
| Deciding whether a case is reportable | Art. 14(1) [1] | Legal judgement retained by compliance staff | The system can't flag a wrongly classified case |
| Generating or attesting SBOMs | Annex I, Part II(1) [1] | Done by the CI/CD pipeline (Phase 2 §2.2) | SBOM quality depends on the pipeline |
| Informing affected users | Art. 14 workflow step in Phase 2 Q2.1 | Human step; the system only stores `user_mitigations` | No record that users were informed, beyond the report data |

## 4. Remaining gaps and their consequences

1. **No real vulnerability source (O3).** Consequence: the system can't be used on real CVEs.
   Corrective work: instructor sign-off for the OSV snapshot, then implement it behind the
   existing source interface.
2. **Identity is asserted, not authenticated (O7).** Consequence: audit entries can be falsely
   attributed. Corrective work: authentication in front of the API before any real use.
3. **Ground truth not cross-checked (O3, O6).** Consequence: AC-04 and AC-08 passes show
   agreement with our reading of the fixtures and of Art. 14(2), not an independent one.
   Corrective work: Team 2's named checkers sign off the fixtures.
4. **No deadline alerts (O5).** Consequence: missed deadlines are visible only when someone
   looks. Corrective work: a reminder job reading the same computed deadlines.
5. **Evidence since the last backup can be lost (O7).** Backups are nightly, and a restore was
   tested on 2026-12-13. Consequence: losing the volume loses up to a day of records.
   Corrective work: more frequent backups if the system held real data.

## References

[1] European Parliament and Council of the European Union. "Regulation (EU) 2024/2847 (Cyber
Resilience Act)." October 23, 2024. https://eur-lex.europa.eu/eli/reg/2024/2847/oj. Provisions
as cited in the pod's Phase 2 report (`docs/phase2_report.pdf`, §2.2 and §3.1).
