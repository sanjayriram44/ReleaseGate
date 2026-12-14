# Issues

GitHub issues aren't used (`gh` isn't authenticated), so tasks are tracked here, as CLAUDE.md
§0.1 allows. One checkbox per task, with the test or check that proves it. **blocked** names the
open question (CLAUDE.md §9, `docs/pod-questions-phase5.md`) or missing material (§5.2) that must
be answered first; a blocked
task gets a question, not a guess. `scripts/metrics.py` lists the blocked items in
`docs/metrics.md`.

## Goal audit and CI

- [x] Confirm `docs/goals.md` with a team member — proof: "Confirmed by" filled in
- [x] CI stage A `static` job — proof: job green, and fails on a deliberate lint error
- [x] CI stage B `unit` job with coverage gate — proof: job green, and fails below the G5 threshold
- [x] CI stage E `docker-build` (both images, tagged with the SHA; the system image reports it) — proof: job green, and fails on a throwaway branch without `ENV GIT_SHA`
- [x] CI stages C `acceptance` and D `tester`, with the G5 gate in a `coverage` job that combines all three suites' data — proof: jobs green; throwaway branches failed only in `acceptance`, only in `tester`, and in `coverage` at `--fail-under=100`; `tests/unit/test_ci_split.py` fails if a test file runs in no job or two
- [x] CI stage F `container-smoke` — proof: job green on `c509ef6`; `tests/unit/test_container_smoke.py` shows the restart check notices a change

## Phase 3 carry-over (`docs/PHASE4_HANDOFF.md` §4)

- [x] 1 Non-blocking SBOM upload — proof: regression test that `/health` answers during a slow upload
- [x] 2 Flatten nested components — proof: tests for nested storage, `component_count`, path-named version error
- [x] 3 Timestamp parsing with offsets and fractions, moved to `app/clock.py` — proof: unit tests with Team 2's inputs
- [x] 4 Short duplicate-component error — proof: test on the fixture with a duplicated component
- [x] 5 Blank product/version → 400 `must not be blank` — proof: acceptance test
- [x] 6 Non-JSON `Content-Type` → `Content-Type must be application/json` — proof: acceptance test
- [x] 7 No stray 422 in generated OpenAPI; contract test fails on extra codes — proof: contract test
- [x] 8 Smoke test uses `tmp_path` — proof: `tests/unit/test_smoke.py`
- [x] Tag `phase3` (`9c0b191`, tagged 2026-11-01)
- [ ] Ask Team 2 to rerun (redeployed `136c05a` on 2026-10-30) — proof: human runs the tag; Team 2's report in `docs/test-reports/`

## Phase 4 features (`docs/PHASE4_HANDOFF.md` §6)

- [x] `deadlines.py` pure functions — proof: `tests/unit/test_deadlines.py` (boundaries, rollover, fractions, offsets, voluntary); human review. (needs-human-review)
- [x] `POST /api/v1/incidents` + audit `INCIDENT_CREATED` — proof: AC-06
- [x] `GET /api/v1/incidents/{incidentId}` — proof: AC-06, AC-07
- [x] `PATCH /api/v1/incidents/{incidentId}` + audit `FIX_AVAILABLE_RECORDED` — proof: AC-07
- [x] `POST /api/v1/incidents/{incidentId}/submissions` + audit `SUBMISSION_RECORDED` — proof: AC-07
- [x] `PUT /api/v1/test/vulnerability-source` + `FixtureSource` — proof: acceptance tests
- [x] `GET /api/v1/vulnerabilities/{cveId}/affected-releases` — proof: AC-05, then AC-04
- [x] AC-04 fixtures drafted (`sbom_patched.json`, `vulnerabilities.json`, `cve_dataset.json`, `ground_truth.json`) — proof: `tests/acceptance/test_ac04_fixture.py`
- [ ] AC-04 fixtures verified by one checker per team — proof: names and date in `docs/decisions.md` and `fixtures/README.md`. Team 6 done (Donovan Baran, 2026-11-18). Team 2's sign-off moved to Phase 6 (**G5**)
- [ ] Production vulnerability source — proof: decision in `docs/decisions.md`. Moved to Phase 6 ("Needed from people")
- [x] `/health` reports the built commit (`GIT_SHA` build arg; `unknown` when unset) — proof: `tests/acceptance/test_test_support.py::test_health_reports_the_built_commit`
- [x] Reset clears incidents, submissions and vulnerability records; `/health` reports source mode — proof: acceptance tests
- [x] Tester checks and harness `/test/run` for AC-04..AC-07 — proof: `tests/tester`, `tests/test_harness.py`
- [x] Structured JSON request logs (§8): one line per request, request ID echoed in `X-Request-Id`, error code/message on 4xx/5xx, uvicorn access log off — proof: `tests/unit/test_request_log.py`
- [x] Log signals for the source and deadlines (§8): source error detail on 503 lines, overdue-deadline counts — proof: tests with the CVE query and incidents.
- [x] Nightly SQLite backup, 7 copies (§8): `app/backup.py` (online backup API, integrity check, prune), `deploy/backup.sh` + `deploy/releasegate-backup.cron` installed by `gcp.sh update` — proof: `tests/unit/test_backup.py`; 5 backups taken during 319 concurrent writes, each consistent
- [x] Confirm the backup on the VM: `/etc/cron.d/releasegate-backup` installed and nightly copies written (confirmed 2026-11-18: copies on 11-16, 11-17, 11-18 at 03:30 UTC); **still open:** try the README restore steps once — proof: note in a deploy report — restore tried 2026-12-13: PASS (`docs/test-reports/2026-12-13-deploy-full.md`)
- [x] `scripts/post_deploy_check.sh` (non-destructive), `deploy/gcp.sh update [ref]` from an exact commit and `rollback <tag>`, both running the checks (§16) — proof: `tests/unit/test_post_deploy_check.py`; dry run with a stub `gcloud`; run against the live URL on 2026-10-30 (all pass except the commit check: `136c05a` predates `GIT_SHA`)
- [x] `post_deploy_check.sh --full` (destructive: tester run, smoke test, restart persistence; §16.2 items 6–8) — built in Phase 5 (see below); the live run is the Phase 5 "Final deploy, full live run" task
- [x] Deploy Phase 4 (`68011ca`, 2026-11-01) — proof: `docs/test-reports/2026-11-01-deploy.md`
- [x] Live full run: tester 52/52, both harnesses, smoke.sh, restart persistence; demo re-seeded — proof: `docs/test-reports/2026-11-01-deploy-full.md`
- [x] Tag `phase4` on the deployed commit `e864340` (first `68011ca`) — proof: `git ls-remote --tags origin`
- [ ] Cross-team runs both ways in `docs/test-reports/` (G3) — proof: `YYYY-MM-DD-cross-team-<direction>.md` with `Result:`
  - [x] Team 2 → ours, 2026-11-02: 341/353 (`2026-11-02-cross-team-team2-to-ours.md`)
  - [ ] Ours → Team 2 (the 48/50 run was recorded in `86ded5e` and reverted in `07eadf7`; redone in Phase 5, below)
- [x] A team member reviews the deadline logic (`0f2e32e`, needs-human-review) and its tests — reported done by Daksh Agarwal on 2026-12-12; reviewer names still to add

## Phase 5 goal audit (CLAUDE.md §0.1, §13 step 1)

- [x] Confirm the Phase 5 `docs/goals.md` with a team member — proof: "Confirmed by" filled in
- [x] `scripts/metrics.py` measures the Phase 5 goals (G1 AC-08..AC-10, G2 AC-01..AC-07, G3 Phase 5 runs only, G6 `phase5` tag, G7) — proof: `tests/unit/test_metrics.py`
- [x] Check the live `/health` commit (§2.3) — 2026-11-18: live reports `bee2b44` (= `main`), so `68b4261`, `2d7a905`, `820a730` and `2591c73` are live. No deploy report records `bee2b44` (newest is `2026-11-01-deploy.md`, `e864340`), and origin's `phase4` tag (annotated) now points at `bee2b44`, not `e864340`
- [ ] Record who deployed `bee2b44`, when, and why `phase4` was moved; write the missing deploy report or note it in `docs/PHASE4_PROGRESS.md` — proof: G6 row in `docs/metrics.md`. **blocked: a team member must say who deployed it and moved the tag**
- [ ] Phase 4 grade and grader feedback recorded; each piece of feedback becomes an issue here — **blocked: a team member must supply the Phase 4 grade (CLAUDE.md §2.3)**

## Phase 5 carry-over (CLAUDE.md §4)

- [x] 1 Reject a trailing newline (`\n`, `\r\n`) or trailing space in `now`, `awareness_at`, `fix_available_at`, `submitted_at`, `support_end_date`, `cve_id` (fullmatch / `\Z`; Team 2 run, 5 failures) — proof: `tests/unit/test_clock.py` (incl. a guard against `re.compile(r"^…$")` in `app/` and `tester/`) and `tests/acceptance/test_trailing_whitespace.py` → 400, nothing stored
- [x] 2 Accept lowercase `t`/`z` in timestamps, output `…T…Z` (RFC 3339 §5.6; Team 2 run, 4 failures) — proof: `tests/unit/test_clock.py` + `tests/acceptance/test_lowercase_t_z.py` (now, awareness_at, fix_available_at, submitted_at; no zone still 400)
- [x] 3a SBOM upload: 400 `Content-Type must be application/json` for a non-JSON media type; accepted set is one constant, `SBOM_MEDIA_TYPES` in `app/routers/sbom.py` (`application/json`, `application/vnd.cyclonedx+json`, with parameters) (Team 2 run, 1 failure) — proof: `tests/acceptance/test_sbom_media_type.py`; `tester/checks.py`, `scripts/smoke.sh`, `scripts/container_smoke.py` already send `application/json`
- [x] 3b **Done in Phase 6 (see the Phase 6 section); was deferred (team decision, 2026-11-22).** SBOM upload with **no** `Content-Type` header: Team 2 agreed it is 400 (P5-Q9, recorded 2026-11-22). Still accepted: flip `ALLOW_MISSING_CONTENT_TYPE` in `app/routers/sbom.py` (and give the test helpers that upload without a Content-Type one), then deploy before the final cross-team run — proof: `test_missing_content_type_*` in `tests/acceptance/test_sbom_media_type.py`
- [x] 4 Invalid-UTF-8 SBOM message: `request body is not valid JSON: not UTF-8 text`, still 400 `INVALID_JSON` (Team 2 run, 2 failures) — proof: `tests/unit/test_sbom_validation.py::test_non_utf8`, `tests/acceptance/test_sbom.py::test_non_utf8_body_is_400_invalid_json_and_keeps_the_inventory`
- [x] 5 Gate `Database.reset()` (the only audit-deleting path) on test endpoints being enabled — proof: `tests/unit/test_db.py::test_reset_refuses_unless_allowed_and_leaves_the_audit_log`, `tests/unit/test_reset_gate.py`; first section of `docs/audit-immutability.md`
- [x] Record items 1, 2, 3a and 4 in `docs/decisions.md` as "awaiting Team 2" (P5-Q9), and the open missing-header case — proof: "Phase 5" table in `docs/decisions.md`
- [x] 6 Re-seed the live demo data and return the live clock to real time — done by the 2026-11-18 full live run (`docs/test-reports/2026-11-18-deploy-full-c188b54.md`, "Live data afterwards"), now with report data
- [x] 7 Deploy items 1–5 (`deploy/gcp.sh update origin/phase5`, `c188b54`), post-deploy checks 5/5, deploy report — proof: `docs/test-reports/2026-11-18-deploy-c188b54.md`
- [ ] Team 2 reruns their Phase 4 suite against the fixes — proof: new `docs/test-reports/YYYY-MM-DD-cross-team-team2-to-ours.md`, none of the 12 failures left

## Phase 5 features (CLAUDE.md §6)

- [x] `app/services/reports.py` pure functions: `STAGE_FIELDS`, `validate_report_data()`, `missing_fields()`, `build_report()` (needs-human-review) — proof: `tests/unit/test_reports.py` written first, incl. `STAGE_FIELDS` == fixture `stage_fields`. Mapping agreed with Team 2 (P5-Q1)
- [x] A team member reviews the report logic (`app/services/reports.py`, needs-human-review) and its tests — reported done by Daksh Agarwal on 2026-12-12; reviewer names still to add
- [x] `report_data` table (§6.5), `Database.reset()` clears it before incidents — proof: `tests/unit/test_db.py` (one row per incident and stage, foreign key, reset, existing database)
- [x] `PUT /api/v1/incidents/{incidentId}/report-data/{stage}` + audit `REPORT_DATA_STORED`, removed from `NOT_YET_IMPLEMENTED` — proof: `tests/acceptance/test_reports.py` (404, 400 stage/field/type/JSON/Content-Type, replace, nothing stored on error, audit details). Agreed with Team 2: P5-Q1, Q3, Q4, Q5
- [x] `GET /api/v1/incidents/{incidentId}/reports/{stage}`, removed from `NOT_YET_IMPLEMENTED` — proof: `tests/acceptance/test_reports.py` (read-only, `generated_at` = clock, survives a restart). Agreed with Team 2: P5-Q1, Q2, Q5, Q6
- [x] Contract commit (`0b3432d`): PUT 200 body (P5-Q3), GET 400 invalid stage (P5-Q5), `x-fields-by-stage` on `ReportData` (Phase 2 grader 5.1) — proof: contract test; `tests/unit/test_reports.py::test_contract_fields_by_stage_match_the_table`
- [x] Team 2 agrees the contract commit and applies it to their copy — proof: Team 2's answers in `docs/decisions.md` ("Phase 5", recorded 2026-11-22)
- [x] Make the tester checks that rest on the Phase 5 answers required now that Team 2 has agreed (CLAUDE.md §7 rule 4): `ac08.*.put_body`, the AC-08 edge cases (and their `required` flags in `fixtures/report_cases.json`), `ac09.actions`, `ac09.entity_types` — done in Phase 6 together with the agreed Phase 3 and Phase 4 decision checks (22 in all; no informational checks remain) — proof: `tests/tester/test_phase5.py::test_our_system_passes_every_phase5_check`, `::test_every_report_edge_case_is_required`, `tests/tester/test_tester.py::test_our_system_passes_every_check`
- [x] AC-08 acceptance test from `fixtures/report_cases.json` — proof: `tests/acceptance/test_reports.py::test_ac08_reports_from_the_fixture`. The fixture is still a DRAFT
- [ ] `fixtures/report_cases.json` verified by one checker per team — proof: names and date in `docs/decisions.md` and `fixtures/README.md`. Moved to Phase 6 (**G5**: Team 6's AC-08 checker, Team 2's sign-off)
- [x] AC-09 acceptance test (four events in order, clock timestamps, rejected request adds nothing, PATCH/DELETE 405 leave the log unchanged) — proof: `tests/acceptance/test_ac09_audit.py`. Action names agreed with Team 2 (P5-Q7)
- [x] `docs/audit-immutability.md`: write-route inventory, triggers, INSERT-only `audit.py`, 405 routes, gated `reset()`, known limits — proof: each claim names its test
- [ ] A team member reviews `docs/audit-immutability.md` (AC-09 code-inspection evidence)
- [x] G7: `tests/unit/test_audit_immutability.py` (static scan of `app/` + triggers raise `IntegrityError`) — proof: test green; G7 row in `docs/metrics.md`. Found that `INSERT OR REPLACE` could overwrite an entry; fixed with the `audit_no_replace` trigger
- [x] Route-audit coverage test: every POST/PUT/PATCH/DELETE outside `/api/v1/test` and `/test` has an expected audit action and writes exactly one entry — proof: `tests/acceptance/test_audit_coverage.py` (fails when an operation is missing from the inventory)
- [x] AC-10: `scripts/container_smoke.py` seed/verify covers Phase 5 state (SBOM replace, CVE records + query, incident with fix and submission, report data + three reports, full audit log), exact JSON compare under the same test clock — proof: `tests/tester/test_ac10.py`, `tests/unit/test_container_smoke.py`; CI stage F; a real uvicorn restart locally on 2026-11-18 (AC-10 PASS)
- [x] AC-10 cross-team: `python -m tester.ac10 snapshot|verify <url> <file>` in `tester/ac10.py`, the one implementation `container_smoke.py` also runs — proof: `tests/tester/test_ac10.py`. Agreed with Team 2: P5-Q8
- [x] README: the two-step AC-10 procedure for Team 2 ("AC-10 across teams")
- [x] `tester/phase5.py` (AC-08, AC-09; required vs informational), `tester/coverage.py` `ACCEPTANCE_CRITERIA` (AC-01..AC-09) — proof: `tests/tester/test_phase5.py` (our system passes all; faulty targets fail the right checks); local HTTP run 89/89 required, 22/22 informational
- [x] Both `/test/run` harnesses run AC-08/AC-09 (they call `tester.checks.run`); `system` coverage is AC-01..AC-09 and stays 100%, so CI stage F's assertion holds — proof: `tests/test_harness.py`
- [x] Decide how AC-10 counts in the harness `system` coverage: in scope, so a single run reports 9 of 10 (spec v2: criteria "in scope"; matches Team 2's tester) — proof: `tests/test_harness.py`
- [x] Harness to the course's testing-interface spec v2 (Phases 5 and 6): `{message, source}` errors; system `POST /test/setup {session_id, setup}` (409 on a reused id) and `GET /test/report` with `coverage.code`; tester setup that prepares the system with the same session id, one run per session (409 after), report 409 before the end; suite report with `test_id`/`outcome`/`message` results and `{covered, total, basis}` coverage (code, component, system, and model for our own system) — proof: `tests/test_harness.py`, `tests/unit/test_model_coverage.py`, `scripts/check_harness_run.py` in CI stage F
- [ ] The team reviews the draft design requirements behind model coverage (`docs/design-requirements.md`, `tester/model.py`)
- [ ] Per-session runtime code coverage on the system (today null, with the reason in `basis`, as spec v2 allows)
- [ ] Deploy the spec v2 harness and run `scripts/check_harness_run.py` against the live tester and system; update the registry notes if the run limits changed
- [x] `post_deploy_check.sh --full --confirm-reset [--restart-cmd] [--report]` (tester AC-01..AC-09, smoke.sh, AC-10 snapshot → restart → verify, re-seed at real time; PASS/FAIL per step; report with `Result`, `**AC-10:**`, `Latency`) and `deploy/gcp.sh full`; the report operations are in the non-destructive checks via `app/contract_status.py` — proof: `tests/unit/test_post_deploy_full.py`; local end-to-end run with a real restart and a stub-gcloud dry run of `gcp.sh full` (2026-11-18)
- [x] README (Phase 5 scope, report and audit models, known limitations, full live run), `docs/decisions.md`, `fixtures/README.md` Phase 5 section — proof: the files; a team member's review is still welcome
- [x] Full live run (AC-01..AC-10) on `c188b54`: 97/97, AC-10 PASS across `docker compose restart api` — proof: `docs/test-reports/2026-11-18-deploy-full-c188b54.md`; rerun on `271da8e` (main): `docs/test-reports/2026-11-18-deploy-full.md`
- [x] Final cross-team run, ours → Team 2 (AC-01..AC-09) — proof: `docs/test-reports/2026-11-22-cross-team-ours-to-team2.md` (89/89); rerun 2026-12-06 for the Phase 4 regrade, 89/89
- [ ] Final cross-team run, Team 2 → ours — ran 2026-11-22 (393/395); the written report moved to Phase 6 (**G3**)
- [x] Tag `phase5` on the deployed commit (human, 2026-11-18): `phase5` → `c188b54` — proof: `git ls-remote --tags origin`; G6 row met. Move it if a later code change is redeployed
- [x] Bring live up to `main`: deployed `271da8e` and reran `gcp.sh full` (97/97, AC-10 PASS; both `/test` pages say AC-01..AC-09) — proof: `docs/test-reports/2026-11-18-deploy.md`, `2026-11-18-deploy-full.md`
- [x] Move the `phase5` tag from `c188b54` to the live `271da8e` (2026-11-18, at Daksh's request) — proof: `git ls-remote --tags origin`; G6 row met

## Human tasks (CLAUDE.md §9, §10, §8)

Status summary with evidence: `docs/PHASE5_PROGRESS.md`.


- [x] Send `docs/pod-questions-phase5.md` to Team 2 and record the answers in `docs/decisions.md` (P5-Q1..Q11) — Team 2 agreed to all; recorded 2026-11-22. Their fixture checkers, final URL and run window are still to come (below)
- [ ] Save the Phase 5 assignment text as `docs/phase5_assignment.md` (§5.2)
- [ ] One checker per team verifies `fixtures/report_cases.json` (P5-Q11); names and date in `docs/decisions.md` and `fixtures/README.md`
- [ ] Team 2's final live URL and an agreed run window (P5-Q10)
- [x] A team member reviews the timestamp formatter change (`2591c73`, needs-human-review) and, once built, the report logic — reported done by Daksh Agarwal on 2026-12-13; reviewer names still to add

- [x] Team 2 confirms the answers in `docs/decisions.md` (Q1–Q8), including the two contract additions — 2026-11-01
- [ ] Update the shared diagrams for "no push alerts" and the deadline status names (CLAUDE.md §10)
- [ ] Name Team 6's AC-04 fixture reviewer (decision Q7) and get Team 2's reviewer to check the same values before the Phase 4 submission — Team 6: Donovan Baran checked them 2026-11-18; **still open:** Team 2's reviewer (P5-Q11)
- [ ] Spec housekeeping list in CLAUDE.md §10 (Phase 2 grader points 5.1, 3.2, 7.1, 3.1, 2.3, 9.1, 10, and the report text fixes)
- [x] Uptime monitor on `/health` — Google Cloud uptime check `releasegate-health`, 2026-12-13 (`docs/test-reports/2026-12-13-deploy-full.md`)
- [x] Re-seed the live demo release (ExampleGateway 1.0.0 + `fixtures/sbom_25_components.json`, CVE records, one incident) — 2026-11-01

## Phase 6

Goals: `docs/goals.md` (G2–G9 confirmed 2026-12-10; G1 waits for the assignment text). Items
come from `docs/PHASE6_PREP.md` §3 (Phase 2 commitments still open) and §4 (what we need from
the team). Each item starts with its goal in bold; `scripts/metrics.py` counts the **G5** and
**G6** items for `docs/metrics.md`. **human task** marks work only a person can do.

### Built and tested here

- [x] **G2** `scripts/metrics.py` measures the Phase 6 goals; `docs/metrics.md` regenerated — proof: `tests/unit/test_metrics.py` (`b819900`)
- [x] **G4** 3b SBOM upload with **no** `Content-Type` → 400 `INVALID_REQUEST` `Content-Type must be application/json` (P5-Q9, agreed); every helper, script and tester check sends one — proof: `test_missing_content_type_*` in `tests/acceptance/test_sbom_media_type.py`; G4 row met in `docs/metrics.md`
- [x] **G6** Draft the replacement text for every Phase 2 grading deduction and report text fix, with the open questions for the team — proof: `docs/spec-updates-phase6.md`
- [x] **G7** Deploy 3b, post-deploy checks pass, live `/health` commit = deployed commit — proof: `docs/test-reports/2026-12-10-deploy.md` (`43f0306`, 8/8). Later Phase 6 code needs its own deploy (ask first)
- [x] **G4** Every agreed pod decision the tester checks is required: the 22 informational checks (Phase 3, Phase 4, Phase 5 answers) now count, 111 required in all; keeps the Phase 5 report's LIM-01 commitment — proof: `tests/tester/test_phase5.py`, `tests/tester/test_tester.py::test_our_system_passes_every_check` (`2bfd108`)
- [x] **G3** The system's `GET /test/report` measures code coverage per session (was null, which the Phase 5 autograder's Q2.5 credited as 0% and capped at 8/10): lines of `app/` the session's project requests ran since its setup, via `sys.monitoring` (`app/line_coverage.py`); `/test` requests aren't counted, so reading the report doesn't change it; a full suite session covers about 83% (580/698) — proof: `tests/unit/test_line_coverage.py`, `tests/test_harness.py`. Needs a deploy (ask first)
- [x] **G3** The tester waits up to 60 s per call to the target (was 15 s). Team 2's Cloud Run system took 16.2 s to answer after idling, so the Phase 5 autograder's outgoing setup timed out (Q4, 0/8); registry limits raised to match (`docs/registry.md`) — proof: `tests/tester/test_target_timeout.py`. Needs a deploy (ask first)
- [x] **G3** The tester checks the agreed SBOM media types (P5-Q9, issue 3b), so a cross-team run catches a target that gets them wrong: `text/plain` and no `Content-Type` → 400 with nothing changed, `application/vnd.cyclonedx+json; charset=utf-8` accepted; required (114 checks in all); mapped to DR-04 — proof: `tests/tester/test_tester.py::test_media_type_checks_are_required_and_pass_on_our_system`, `::test_a_target_ignoring_the_media_type_fails_the_rejection_checks`, `::test_a_target_refusing_the_cyclonedx_type_fails_its_check`. Needs a deploy (ask first)
- [x] **G3** Spec v2 "include every planned test exactly once": the planned tests are listed in `tester/plan.py`; a run that stops early marks the test it prevented as `error` (source `communication` when the target stopped answering) and the rest `skip`; a tester abort keeps the recorded results (source `tester`) — proof: `tests/unit/test_suite_results.py`, `tests/tester/test_plan.py`, `tests/test_harness.py::test_a_target_lost_mid_run_still_lists_every_planned_test`, `::test_a_tester_abort_keeps_the_recorded_results`. Needs a deploy (ask first)
- [x] **G7** Draft the endpoint-registry row with maximum times for tester setup, tester run and system setup (spec v2, "Register your services") — proof: `docs/registry.md`, `tests/unit/test_registry_notes.py`
- [x] **G3** Model coverage names the Phase 6 design (spec v2: the requirements listed for this milestone); Phase 6 adds none, and `docs/design-requirements.md` says why — proof: `tests/unit/test_model_coverage.py::test_the_basis_names_this_milestones_design_version`. The team's review of the list is still the G5 item below
- [x] **G3** Spec v2 "keep target state and coverage available through the suite": a second `/test/setup` before the first session's run no longer leaves that session's code coverage at 0/698 (found by checking spec v2 against the code, 2026-12-13); the last 8 sessions keep counting — proof: `tests/unit/test_line_coverage.py::test_a_session_set_up_before_an_earlier_ones_suite_keeps_that_suites_count`; deployed 2026-12-13, live overlap run 580/698 (`docs/test-reports/2026-12-13-deploy.md`)
- [ ] **G7** Confirm the limits and the intra-pod specification link in `docs/registry.md`, then paste the row into the course's endpoint registry spreadsheet. **human task**
- [x] **G7** Try the README restore steps once on the VM (backups run nightly; restore never tried) — proof: a Phase 6 deploy report with a `**Restore test:** PASS` line. **Ask before touching the VM** — done 2026-12-13: `**Restore test:** PASS` in `docs/test-reports/2026-12-13-deploy-full.md`
- [x] **G2** Full live run (AC-01..AC-10) on the deployed Phase 6 commit; re-seed the demo — proof: `docs/test-reports/YYYY-MM-DD-deploy-full.md` with `Result:`, `**AC-10:** PASS` and `Latency:` (G2, G9). **Resets the live system: ask first** — done 2026-12-13 on `28c0281`: 122/122, AC-10 PASS (`docs/test-reports/2026-12-13-deploy-full.md`)

### Interoperability (G3)

- [x] **G3** Written report of Team 2 → ours with every failure and its owner: the 393/395 run of 2026-11-22 (missing `Content-Type`: ours, issue 3b; "a null report field": owner not yet known, since our null-is-missing behavior is the agreed P5-Q2 answer), or a new run after 3b is deployed — proof: `docs/test-reports/YYYY-MM-DD-cross-team-team2-to-ours.md` with `Result: X/Y passed (in scope)`. **blocked: Team 2's written results (PHASE6_PREP §4)** — done 2026-12-13: Team 2's suite on `cdf86de`, 394/395 (the one failure was Team 2's test on a null field; they fixed it, then 395/395 on a local copy) — `docs/test-reports/2026-12-13-cross-team-team2-to-ours.md`
- [x] **G3** Final cross-team run ours → Team 2 for Phase 6, if the assignment asks for a new one (latest: 89/89, 2026-12-06) — proof: `docs/test-reports/YYYY-MM-DD-cross-team-ours-to-team2.md`. **blocked: the Phase 6 assignment text and a run window with Team 2** — done 2026-12-14 UTC: 114/114, session `f783d5d0-1f4d-40b1-a914-9c752063af09` (`docs/test-reports/2026-12-13-cross-team-ours-to-team2-phase6.md`)

### Human-verified correctness (G5)

- [x] **G5** Team 6 checks the AC-04 fixtures — proof: Donovan Baran, 2026-11-18, in `docs/decisions.md` and `fixtures/README.md`
- [ ] **G5** Team 2 checks the AC-04 fixtures (named checker: Pataraphol Keeraswangporn) — proof: name and date in `docs/decisions.md` and `fixtures/README.md`. **human task**; **blocked: Team 2's sign-off (P5-Q11)**
- [ ] **G5** Team 6 names its AC-08 checker, who checks `fixtures/report_cases.json` — proof: name and date in `docs/decisions.md` and `fixtures/README.md`. **human task**
- [ ] **G5** Team 2 checks `fixtures/report_cases.json` (named checker: Chris Feng) — proof: name and date in `docs/decisions.md` and `fixtures/README.md`. **human task**; **blocked: Team 2's sign-off (P5-Q11)**
- [x] **G5** A team member reviews the deadline logic (`0f2e32e`, needs-human-review) and its tests — proof: reviewer's name and date here. **human task** — reported done by Daksh Agarwal on 2026-12-12; reviewer names still to add
- [x] **G5** A team member reviews the timestamp formatter change (`2591c73`, needs-human-review) — proof: reviewer's name and date here. **human task** — reported done by Daksh Agarwal on 2026-12-13; reviewer names still to add
- [x] **G5** A team member reviews the report logic (`app/services/reports.py`, needs-human-review) and `tests/unit/test_reports.py` — proof: reviewer's name and date here. **human task** — reported done by Daksh Agarwal on 2026-12-12; reviewer names still to add
- [x] **G5** A team member reviews `docs/audit-immutability.md` (AC-09 code-inspection evidence) — proof: reviewer's name and date here. **human task** — reported done by Daksh Agarwal on 2026-12-12; reviewer names still to add
- [ ] **G5** The team reviews the design requirements behind model coverage (`docs/design-requirements.md`, `tester/model.py`) — proof: reviewer's name and date here. **human task**

### Specification and docs current (G6; Phase 2 grading deductions)

Each line: the replacement text is drafted in `docs/spec-updates-phase6.md`; a person applies it
to the shared specification (Phase 2 report and diagrams) and ticks it here.

- [ ] **G6** 2.3 (−0.25) Hour estimates as ranges, per team — proof: shared spec §2.3 updated. **human task** (the estimates come from the team)
- [ ] **G6** 3.1 (−0.25) Security and quality requirements in detail, with what is left out and why — proof: shared spec §3.1 updated. **human task**
- [ ] **G6** 3.2 (−0.25) Deadline status names in the diagrams: `pending` / `met` / `overdue` / `not_applicable`, no `Waiting` / `Late` — proof: shared diagrams updated. **human task**
- [~] **G6** 5.1 (−0.25) Required fields per report stage — done in `docs/openapi.yaml` (`x-fields-by-stage`, contract 1.1.0); proof: shared report text §5 updated. **human task**
- [ ] **G6** 7.1 (−0.25) Diagrams 2.1, 3.1, 7.1: no timer service, no deadline alerts, no "return the stored SBOM"; 7.1 routes match the contract — proof: shared diagrams updated. **human task**
- [ ] **G6** 9.1 (−0.25) An owner for each risk — proof: shared spec §9.1 updated. **human task** (the owners come from the team)
- [ ] **G6** 10 (−0.25) References numbered in order of first use — proof: shared spec §10 updated. **human task**
- [ ] **G6** Report text fixes: `awareness_time` → `awareness_at` (§1.3); AC-05 uses `PUT /test/vulnerability-source` with `mode: unreachable` (§4.3); §6.4 scope-cut sentence → "any scope change needs both teams and instructor sign-off" — proof: shared spec updated. **human task**
- [ ] **G6** README "Known limitations" and scope match the deployed Phase 6 system — proof: README checked against live `/health` commit and `/openapi.json` after the Phase 6 deploy

### Operations (G7)

- [x] **G7** Uptime monitor on `/health` — proof: a Phase 6 deploy report with a `**Uptime monitor:** PASS` line naming the service. **human task** (needs an account) — done 2026-12-13: Google Cloud Monitoring uptime check `releasegate-health` (HTTP `GET :8080/health`, body contains `"status":"ok"`, every 5 min, default regions; within the free 1 million executions a month); `**Uptime monitor:** PASS` in `docs/test-reports/2026-12-13-deploy-full.md`; an alerting policy emails Daksh Agarwal when it fails in more than one region
- [x] **G7** Tag `phase6` on the deployed commit (`git tag phase6 <sha> && git push origin phase6`) — proof: `git ls-remote --tags origin`; G7 row. **human task** — done 2026-12-13: `phase6` → `28c0281`, then moved to `0b6b5b7` after its deploy and full live run, then to `cdf86de` after its deploy and the cross-team runs on it (each approved by Daksh Agarwal)

### Needed from people (PHASE6_PREP §4)

- [ ] **G1** Save the Phase 6 assignment text as `docs/phase6_assignment.md`, then set G1 in `docs/goals.md` and write the Phase 6 handoff — **human task**; **blocked: the assignment text**. Until then, no change to `app/harness.py`, `tester/harness.py` or the `/test` endpoints
- [ ] Phase 4 and Phase 5 grades and grader feedback recorded; each piece of feedback becomes an issue here — **human task**
- [ ] Phase 6 deadline, and whether (and how long) the VM must stay up — **human task** (billing)
- [ ] Production vulnerability source (OSV snapshot instead of Dependency-Track) — proof: decision in `docs/decisions.md`. **not built**; no instructor sign-off needed (confirmed 2026-12-13)
