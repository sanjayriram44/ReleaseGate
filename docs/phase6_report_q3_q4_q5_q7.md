# Phase 6 report: draft answers for Q3, Q4, Q5 and Q7

**Status: DRAFT, 2026-12-11.** Written by Claude from the repository at `28c0281`; a team member
reviews it before it goes into Gradescope. Placeholders:
- `[AFTER DEPLOY]`: `28c0281` is live since 2026-12-12 (`docs/test-reports/2026-12-12-deploy.md`); the remaining placeholders need a live run or VM access. The list is at the end.
- `[TEAM]`: only a person knows it (billing, the course credit).

Sources are cited as S1–S8 (listed at the end); renumber them to match Section 11 when the report is
assembled (the Phase 2 grader took 0.25 for references not numbered in order of first use).

Repository: `https://github.com/sanjayriram44/ReleaseGate`. File links below are relative to it.

---

## Q3.1 Final implementation traceability

**Source / release:** `main` at commit `28c0281` (2026-12-11) of
`https://github.com/sanjayriram44/ReleaseGate`. The tag `phase6` goes on the deployed commit
(deployed 2026-12-12; `/health` reports `28c0281`; a person adds the tag). The system is a FastAPI
service in `app/`; the automated test runner is a separate service in `tester/`. Both run as
Docker containers from `Dockerfile` and `tester/Dockerfile`. The shared contract is
`docs/openapi.yaml`, version 1.1.0.

**Core operation → requirement IDs → implementing modules:**

| Operation (contract 1.1.0) | Requirements | Route (`app/routers/`) | Logic (`app/services/`, `app/`) |
|---|---|---|---|
| `POST /api/v1/releases` | REQ-01, REQ-08 | `releases.py` | `services/releases.py` (support status computed on read from `clock.py`), `services/audit.py` |
| `GET /api/v1/releases/{releaseId}` | REQ-01 | `releases.py` | `services/releases.py` |
| `PUT /api/v1/releases/{releaseId}/sbom` | REQ-02, REQ-08 | `sbom.py` | `services/sbom_validation.py` (media type, JSON, CycloneDX 1.4–1.6 schema, nesting flattened), `services/sbom.py` (atomic replace), `services/audit.py` |
| `GET /api/v1/releases/{releaseId}/components` | REQ-02 | `sbom.py` | `services/sbom.py` |
| `GET /api/v1/vulnerabilities/{cveId}/affected-releases` | REQ-03, REQ-04 | `vulnerabilities.py` | `services/vulnerability_source.py` (503 when unreachable), `services/matching.py` (purl match, grouping by support status) |
| `POST /api/v1/incidents` | REQ-05, REQ-06, REQ-08 | `incidents.py` | `services/incidents.py`, `services/deadlines.py` (pure deadline functions) |
| `GET /api/v1/incidents/{incidentId}` | REQ-05, REQ-06 | `incidents.py` | `services/incidents.py`, `services/deadlines.py` |
| `PATCH /api/v1/incidents/{incidentId}` (fix available) | REQ-06, REQ-08 | `incidents.py` | `services/incidents.py`, `services/deadlines.py` |
| `POST /api/v1/incidents/{incidentId}/submissions` | REQ-06, REQ-08 | `incidents.py` | `services/incidents.py`, `services/deadlines.py` |
| `PUT /api/v1/incidents/{incidentId}/report-data/{stage}` | REQ-07, REQ-08 | `reports.py` | `services/reports.py` (one stage-field table, validation), `services/report_store.py`, `services/audit.py` |
| `GET /api/v1/incidents/{incidentId}/reports/{stage}` | REQ-07 | `reports.py` | `services/reports.py` (`missing_fields`, report built on every read) |
| `GET /api/v1/audit-logs` | REQ-08 | `audit.py` | `db.py` (append-only table and triggers) |
| `PATCH`, `DELETE /api/v1/audit-logs/{eventId}` | REQ-08 | `audit.py` | always 405 `AUDIT_IMMUTABLE` |
| `POST /api/v1/test/reset`, `PUT /api/v1/test/clock`, `PUT /api/v1/test/vulnerability-source` | test support (§5.3 of the shared spec) | `test_support.py` | `db.py` (`reset()` refuses unless test endpoints are enabled), `clock.py`, `services/vulnerability_source.py` |
| `/test`, `/test/setup`, `/test/report` (course spec v2) | autograder interface | `harness.py` | `line_coverage.py` (per-session code coverage) |

Shared pieces: `app/models.py` (request and response schemas, input rules), `app/errors.py` (the
shared error shape, 400 instead of FastAPI's 422), `app/db.py` (SQLite schema, transactions),
`app/request_log.py` (one JSON log line per request), `app/main.py` (assembly).
`app/contract_status.py` lists contract operations not built yet; it is empty.

**Major dependencies / versions:** pinned in `uv.lock`, installed with `uv sync --locked` in CI
and both images. Runtime: Python 3.12 (`python:3.12-slim`; `.python-version`), FastAPI 0.143.2,
Starlette 1.8.0, Uvicorn 0.54.0, Pydantic 2.14.1, cyclonedx-python-lib 11.12.0 (schema
validation), jsonschema 4.26.0, httpx 0.28.1 (the tester's HTTP client), SQLite from the Python
standard library. Development: pytest 9.1.1, pytest-cov 7.1.0, coverage 7.17.0, ruff 0.17.1,
mypy 2.4.0. Hosting: Docker Compose on a Google Compute Engine `e2-medium` VM (Q5).

**Design choice → engineering record → changes in the final implementation:** deadlines are
computed on every read from stored timestamps and one injectable clock, with no timer service.
Record: Phase 2 report §7.2 Decision 2 (`docs/phase2_report.pdf`), `docs/decisions.md`, and
`docs/PHASE4_HANDOFF.md` §3. Unchanged in the final implementation: `app/services/deadlines.py`
holds pure functions of (awareness, fix, submission times, now), and nothing derived is stored.
The same reasoning was extended in Phase 5 to generated reports, which are also built on read
(`app/services/reports.py`). One deviation from the Phase 2 decision text: it named PostgreSQL;
we use SQLite in WAL mode on a Docker named volume, because one instance is enough for the
course workload and the file is simple to back up (`docs/PHASE4_HANDOFF.md` §3).

---

## Q3.2 Interface conformance

**Shared interface contract / version:** `docs/openapi.yaml`, version 1.1.0, agreed with Team 2
(Phase 5 contract change `0b3432d`, which Team 2 agreed to apply to their copy; `docs/decisions.md`). Team 2's service
reports the same version in its `/openapi.json` (`docs/test-reports/2026-11-22-cross-team-ours-to-team2.md`).

**How conformance is checked for every operation:**
- `tests/contract/test_openapi_contract.py` compares the OpenAPI document FastAPI generates with
  `docs/openapi.yaml`: same paths, methods and status codes, with none missing and none extra.
- Our tester (`tester/`, 114 planned tests) checks behavior over HTTP against any URL. It passed
  114/114 against our system in-process at `e2b21c9` and runs in CI stage F against our
  containers on every push.
- `tests/acceptance/` (127 test functions) drive each operation's normal and failure paths in-process.

Error shape everywhere: `{"error": {"code", "message"}}`, invalid input 400 (never 422).

| Operation | Input / output | Status / error behavior | State effects | Check / evidence | Discrepancy or unverified |
|---|---|---|---|---|---|
| `POST /releases` | `ReleaseCreate` in, `Release` out with computed `support_status` | 201; 400 missing/blank field or bad date; 409 duplicate product+version | inserts release + `RELEASE_REGISTERED` audit entry in one transaction; nothing on error | tester `ac01.*`, `contract.duplicate`; `tests/acceptance/test_releases.py`, `test_ac01_fixture.py` | none |
| `GET /releases/{id}` | `Release` | 200; 404 unknown | none | `contract.unknown_release`; `test_releases.py` | none |
| `PUT /releases/{id}/sbom` | CycloneDX 1.4–1.6 JSON; `application/json` or `application/vnd.cyclonedx+json` | 200 `{release_id, component_count}`; 404 unknown release (checked first); 400 other or missing `Content-Type`, invalid JSON (`INVALID_JSON`), schema violation, missing version, nesting too deep | replaces all components + `SBOM_STORED`/`SBOM_REPLACED` atomically; an invalid upload changes nothing | `ac02.*`, `ac03.*`, `contract.replace`, `contract.invalid_keeps_existing`, `decision.sbom_*`; `test_sbom.py`, `test_sbom_media_type.py` | Phase 3 proposals on `metadata.component` and repeated nested components never formally agreed (README "Known limitations"); no maximum SBOM size (Q5.2 L8) |
| `GET /releases/{id}/components` | `{release_id, components[]}` | 200 (empty list if no SBOM); 404 | none | `ac02.*` | none |
| `GET /vulnerabilities/{cveId}/affected-releases` | grouped `supported` / `unsupported` with matched components | 200; 400 malformed ID; 404 `CVE_UNKNOWN`; 503 source unreachable (checked first) | none (read-only) | `ac04.*` (fixture ground truth), `ac05.*`; `test_cve_query.py`, `test_ac04_fixture.py` | AC-04 ground truth checked by Team 6 (Donovan Baran) but not yet by Team 2's checker; only the fixture source exists (Q1.2) |
| `POST /incidents` | `IncidentCreate`; `Incident` with deadlines | 201; 400 missing rationale, bad classification, bad timestamp or CVE ID (trailing newline rejected, lowercase `t`/`z` accepted) | inserts incident + `INCIDENT_CREATED` | `ac06.*`; `test_incidents.py`, `test_trailing_whitespace.py`, `test_lowercase_t_z.py` | none |
| `GET /incidents/{id}` | `Incident`, deadlines computed on read | 200; 404 | none | `ac07.*`; `tests/unit/test_deadlines.py` (every boundary) | none |
| `PATCH /incidents/{id}` | `{fix_available_at}` | 200; 400; 404 | sets fix time + `FIX_AVAILABLE_RECORDED` | `ac07.*` | none |
| `POST /incidents/{id}/submissions` | `{stage, submitted_at}` | 201; 400; 404; 409 duplicate stage | inserts submission + `SUBMISSION_RECORDED` | `ac07.*`, `ac09.*` | none |
| `PUT /incidents/{id}/report-data/{stage}` | stage's fields only; returns that stage's `GeneratedReport` | 200; 404 incident (first); 400 bad stage, other stage's or unknown field, wrong type | replaces the stage's data + `REPORT_DATA_STORED` (field names only) | `ac08.*`; `test_reports.py`, `tests/unit/test_reports.py` | AC-08 fixture checked by neither team's named checker yet |
| `GET /incidents/{id}/reports/{stage}` | `GeneratedReport` with `missing_fields` | 200; 400 bad stage; 404 | none (no audit, nothing stored) | `ac08.*` | as above |
| `GET /audit-logs` | `{events[]}` in recorded order | 200 | none | `ac09.*`, `contract.audit_list`; `test_ac09_audit.py`, `test_audit_coverage.py` | none |
| `PATCH` / `DELETE /audit-logs/{eventId}` | — | always 405 | none; triggers also reject UPDATE/DELETE in SQL | `ac09.immutable`, `contract.audit_patch`, `contract.audit_delete`; `tests/unit/test_audit_immutability.py`; `docs/audit-immutability.md` | file-level access can drop the triggers (Q1.2) |
| `POST /test/reset`, `PUT /test/clock`, `PUT /test/vulnerability-source` | per contract | 204 / 200; 400 bad clock or source body | reset clears everything incl. the audit log; clock and mode in memory | `setup.*`, `teardown.*`, `ac09.reset`; `test_test_support.py`, `tests/unit/test_reset_gate.py` | mounted only when `ENABLE_TEST_ENDPOINTS=true` (on for the evaluation deployment) |

Cross-team conformance evidence is in Q4.2 and Q6. Our tester passed 89/89 required checks
against Team 2's system (2026-12-06). Team 2's suite passed 393/395 against ours on 2026-11-22.
One of the two failures (an SBOM with no `Content-Type`) was ours and is fixed since `43f0306`.
The other (a null report field) has no written report from Team 2 yet. See Q1.2/Q6.2.

---

## Q4.1 Automated test runner and execution instructions

**Runner location / version:** `tester/` in the repository, at the same commit as the system
(`28c0281`). It is deployed at `http://136.116.160.182:8081` (`/health` answered 200 on 2026-12-12). 114 planned tests (`tester/plan.py`) covering AC-01..AC-09, the contract and the
agreed pod decisions. AC-10 has its own two-step command, because it needs a restart.

**Prerequisites and test access:** **no credentials are required.** The system and the tester
have no authentication. The target system must have its test endpoints enabled
(`ENABLE_TEST_ENDPOINTS=true`), because a run resets it. To use the deployed tester you need
only HTTP access (`curl`). To run it yourself: Docker with Compose, or Python 3.12 with `uv`:

```bash
git clone https://github.com/sanjayriram44/ReleaseGate && cd ReleaseGate
docker compose up --build -d          # system on :8080, tester on :8081
# or, without Docker:
uv sync --locked
uv run uvicorn tester.asgi:app --port 8081
```

**Run command and target-URL configuration (course spec v2 interface):**

```bash
# 1. Create a session against any system that implements docs/openapi.yaml
curl -X POST http://136.116.160.182:8081/test/setup \
  -H 'Content-Type: application/json' -d '{"target_url": "<system base URL>"}'
#    -> 201 {"session_id": "<id>"}
# 2. Run the whole suite once
curl -X POST http://136.116.160.182:8081/test/run \
  -H 'Content-Type: application/json' -d '{"session_id": "<id>"}'
# 3. Read the stored report (same body as the run response)
curl 'http://136.116.160.182:8081/test/report?session_id=<id>'
```

The target URL is the only per-run setting (`target_url`). Configuration variables:
- Tester: `TESTER_DEFAULT_TARGET` (target when `target_url` is omitted; our own system),
  `TESTER_FIXTURES_DIR` (shared fixtures; `/srv/fixtures` in the image).
- System: `ENABLE_TEST_ENDPOINTS`, `DB_PATH`, `PORT`, `VULN_SOURCE` (only `fixture` is built),
  `CODE_COVERAGE` (`off` disables per-session coverage), `GIT_SHA` (commit shown by `/health`).

AC-10 (state survives a restart):
`python -m tester.ac10 snapshot <url> ac10.json`, then the system's owner restarts it, then
`python -m tester.ac10 verify <url> ac10.json`.

**Data preparation / reset, results and output format:** the tester prepares all of its data
itself from the shared fixtures in `fixtures/` (pod-agreed; README "Tester"). `/test/setup` calls
the system's `/test/setup`, which resets all data and the test clock. Each run resets the target
again at its start and end, so **a run wipes the target's data**: coordinate with its owner.

The report follows the course's student-facing spec v2: `session_id`, `target_url`, exactly one
`results` entry per planned test (`test_id`, `outcome` pass/fail/error/skip, `message`, `source`
for errors), and `coverage` entries `{covered, total, basis}` for `code` (from the system's
`/test/report`), `component` (contract operations called, of 14), `system` (ACs evaluated, of
10) and `model` (our design requirements, of 14, only against our own system). If the target
stops answering, the blocked test is `error` (source `communication`) and the rest are `skip`.
Errors are `{"message", "source"}` with 400/404/409/500 as the spec defines.

Format evidence:
- `scripts/check_harness_run.py` drives the harness like the grader and checks the format. CI
  stage F runs it on every push.
- The Phase 5 autograder scored our formats 30/30.

Maximum times registered in the course endpoint registry: tester setup 150 s, run 300 s, system
setup 30 s; each call to the target waits up to 60 s (`docs/registry.md`).

---

## Q4.2 Final functional and system validation

**Acceptance criterion → tests → normal/failure path → level → result.** "Tester" means the
check IDs in `tester/` (system level: real HTTP in CI stage F and live; in-process in
`tests/tester/`). Counts are required tester checks per AC on the deployed release `28c0281`
(`docs/metrics.md`, generated 2026-12-12).

| AC | Tests | Normal path | Failure path | Level | Result |
|---|---|---|---|---|---|
| AC-01 (REQ-01) | tester `ac01.*`; `tests/acceptance/test_ac01_fixture.py`, `test_releases.py`; `tests/unit/test_support_status.py` | past / today / future support dates, boundary + 1 s | missing date → 400, nothing stored; duplicate → 409 | unit, acceptance, system | 9/9 pass |
| AC-02 (REQ-02) | `ac02.*`; `test_sbom.py` | 25-component SBOM → 25 stored, 0 on the other release | — (AC-03) | acceptance, system | 5/5 pass |
| AC-03 (REQ-02) | `ac03.*`, `decision.sbom_*`; `test_sbom.py`, `test_sbom_media_type.py`, `tests/unit/test_sbom_validation.py` | `application/vnd.cyclonedx+json` accepted | malformed JSON, missing CycloneDX fields, plaintext, unregistered release, no/wrong `Content-Type`, too-deep nesting → 400/404 with a stated reason, 0 components stored | unit, acceptance, system | 6/6 pass (+3 media-type decision checks) |
| AC-04 (REQ-03) | `ac04.*`; `test_ac04_fixture.py`, `test_cve_query.py` | 5 fixture CVEs, recall/precision 100%, grouping, < 10 s | malformed ID → 400 | acceptance, system | 6/6 pass; live latency 0.03 s (2026-11-23) |
| AC-05 (REQ-04) | `ac05.*`; `test_cve_query.py` | known CVE affecting nothing → 200 empty | unknown → 404; source unreachable → 503, < 15 s | acceptance, system | 3/3 pass; live 0.02 s |
| AC-06 (REQ-05) | `ac06.*`; `test_incidents.py`, `test_trailing_whitespace.py`, `test_lowercase_t_z.py` | mandatory and voluntary stored with user, UTC time, rationale intact | missing rationale / bad classification / bad timestamp → 400, nothing stored | acceptance, system | 5/5 pass |
| AC-07 (REQ-06) | `ac07.*`; `tests/unit/test_deadlines.py`, `test_clock.py` | +24 h, +72 h, fix +14 d with 0 s tolerance; met at the boundary | 1 s past 72 h → overdue; duplicate submission → 409 | unit, acceptance, system | 6/6 pass |
| AC-08 (REQ-07) | `ac08.*`; `test_reports.py`, `tests/unit/test_reports.py` | complete case: every stage, `missing_fields: []` | incomplete case lists exactly the 2 missing fields; unknown incident 404; bad stage/field/type 400 | unit, acceptance, system | 41/41 pass |
| AC-09 (REQ-08) | `ac09.*`; `test_ac09_audit.py`, `test_audit.py`, `test_audit_coverage.py`, `tests/unit/test_audit_immutability.py`, `test_reset_gate.py` | 4 actions logged in order, user, timestamp = clock | rejected request adds no entry; PATCH/DELETE 405; SQL UPDATE/DELETE raise; static scan of `app/` | unit, acceptance, system, static | 9/9 pass |
| AC-10 (REQ-01,02,05,06,08) | `tests/tester/test_ac10.py`, `tests/unit/test_container_smoke.py`; CI stage F (`docker compose restart api`); live full run | snapshot → restart → identical JSON (0 s drift) | — | system (real container restart) | pass in CI on every push; live PASS on 2026-11-23 (`2106a76`) |
| Contract | `contract.*`; `tests/contract/test_openapi_contract.py` | every operation, every status code | unknown IDs 404, audit 405 | contract, system | 8/8 pass |

Assembled-system tests:
- CI stage F (`container-smoke`) builds both images and starts the Compose stack. It runs
  `scripts/smoke.sh`, the tester from the host, the grader-style harness check, and AC-10 across
  a real restart.
- The live full run (`scripts/post_deploy_check.sh --full`) does the same against the VM.

**Release / environment / date / command:**
- CI: GitHub Actions `ubuntu-latest`, Python 3.12 (pinned), commit `28c0281`, 2026-12-11, run
  `https://github.com/sanjayriram44/ReleaseGate/actions/runs/48919669361`. All 7 stages passed:
  static, unit, acceptance, tester, coverage, docker-build, container-smoke.
- Local: `uv run pytest` on Windows 11, Python 3.12.15, `28c0281`, 2026-12-11.
- Live: [AFTER DEPLOY: grader-style run of our tester against `http://136.116.160.182:8080`
  (resets the live demo data: needs approval), or state that the latest live full run is
  2026-11-23 on `2106a76` (97/97, AC-10 PASS)].

**Passed / failed / skipped:**
- pytest: 537 passed, 0 failed, 0 skipped (1 warning: a Starlette deprecation notice about
  `httpx` in its test client, no effect on results).
- Tester against our own system: every required check passed in-process on `28c0281`
  (`docs/metrics.md`, 2026-12-12; 114/114 planned tests in the grader-style session Daksh ran
  before the deploy, `docs/test-reports/2026-12-12-deploy.md`). [LIVE RUN: live count, if the
  team approves the run.]
- Line coverage of `app/`: 99.44%. The baseline is 99.37% and the CI gate requires ≥ 85% and
  ≥ the baseline.

**Failures, skips and gaps → explanation → effect:**
- No failures or skips in the final run.
- Gaps that limit the conclusions:
  1. AC-04 and AC-08 pass against fixtures whose expected values are still drafts until both
     teams' named checkers sign off. AC-04 is checked by Team 6 (Donovan Baran) only; AC-08 by
     neither. A pass shows agreement with the draft ground truth, not with an independent one.
  2. AC-10 isn't in a single `/test/run`, because a tester can't restart a system over HTTP. It
     runs in CI and in live full runs, and cross-team only through the two-step procedure,
     which Team 2 hasn't run against us.
  3. Only the fixture vulnerability source exists, so AC-04/AC-05 validate matching and error
     handling, not real vulnerability data.
  4. The "human inspection" halves of AC-03, AC-06 and AC-08 are done by people reading the
     messages and reports the tester prints; that review isn't automated.

---

## Q4.3 Regression validation

**Regression suite / earlier behavior covered:**
- The whole `pytest` suite (537 tests) and the tester's 114 checks run on every push. AC-01..AC-03
  cover Phase 3, AC-04..AC-07 Phase 4, AC-08..AC-10 Phase 5.
- Every bug found since Phase 3 left a regression test. Examples:
  - the Team 2 Phase 4 failures: `test_trailing_whitespace.py`, `test_lowercase_t_z.py`,
    `test_sbom_media_type.py`;
  - the INSERT OR REPLACE audit bypass, in `test_audit_immutability.py`;
  - the Phase 5 autograder's two point losses: `tests/tester/test_target_timeout.py` and
    `tests/unit/test_line_coverage.py`;
  - the Python 3.14 annotation miscount: `test_annotations_are_not_measured`.
- `tests/contract/` stops the interface from drifting from `docs/openapi.yaml`.
- `tests/unit/test_ci_split.py` checks that every test file runs in exactly one CI stage, so
  none is silently dropped.

**Final-release run and evidence:** CI run 48919669361 on `28c0281`, all stages green. Locally 537
passed. [AFTER DEPLOY: live run as in Q4.2.]

**Failures or gaps / conclusion:**
- No regression failures on the final release.
- One gap found during Phase 6: CI ran a newer Python (3.14) than the deployed images (3.12).
  It exposed one real difference, which is fixed (`c78fa35`), and CI is now pinned to 3.12
  (`28c0281`, with `tests/unit/test_python_version.py` keeping them in step).
- The conclusion rests on the coverage above. Behavior outside the shared fixtures, such as
  very large SBOMs (Q5), isn't covered by a regression test.

---

## Q4.4 Static validation

| Tool / check | Scope / configuration | Final-release result | Limitations |
|---|---|---|---|
| Ruff lint 0.17.1 | whole repo; rules E, F, I, UP, B; line length 100; target py312 (`pyproject.toml`) | "All checks passed" (CI static stage, `28c0281`) | style and common-bug rules only; no security rule set (Bandit-style `S` rules) enabled |
| Ruff format | whole repo except the verbatim handoff documents | 134 files already formatted | formatting only |
| mypy 2.4.0, `strict = true` | `app/` and `tester/`, Python 3.12 | "no issues found in 45 source files" | `tests/` and `scripts/` aren't type-checked |
| Contract comparison | generated OpenAPI vs `docs/openapi.yaml` (`tests/contract/`) | pass | compares paths, methods, status codes and schemas declared in code, not runtime behavior (Q3.2 covers that) |
| Audit-log SQL scan (goal G7) | every `.py` under `app/` for SQL on `audit_log` other than the one INSERT and the gated reset (`tests/unit/test_audit_immutability.py`) | pass | text scan: it would miss SQL assembled at runtime from fragments (none exists today) |
| Lockfile check | `uv sync --locked` fails if `uv.lock` doesn't match `pyproject.toml` | pass | pins versions; known vulnerabilities are checked separately, below |
| Python version consistency | `.python-version`, both Dockerfiles and mypy agree (`tests/unit/test_python_version.py`) | pass | — |

**Dependency vulnerability scan (run once by hand, not in CI).** `pip-audit` 2.10.1 on the locked
runtime dependencies (`uv export --no-dev`, hashes required), 2026-12-12, commit `28c0281`:
3 advisories in 2 packages.
- `certifi` 2026.7.22, PYSEC-2026-4320 / GHSA-6q48-6c7w-9gw2. The CA bundle still trusts a root
  whose intermediates had compromised keys. Reachable only by the tester's outbound HTTPS calls
  (to Team 2's Cloud Run URL); the system makes no outbound calls. It would let an on-path
  attacker holding a compromised key intercept those calls. Fixed in 2026.11.20.
- `opentelemetry-api` 1.45.1, CVE-2026-126360 / GHSA-mf5v-w3w3-f6cg. A crafted `traceparent`
  header causes slow regex matching (ReDoS) in the trace-context parser. Not reachable in our
  deployment: FastAPI calls the parser only when a tracer provider is configured, and with
  none, a request carrying `traceparent` reached it 0 times (checked by instrumenting the call).
  Fixed in 1.46.1.

Disposition: both fixes are patch-level lockfile upgrades with no code change. They are deferred
to the next deploy, so the deployed release still carries both versions. Adding the scan to CI
(so new advisories fail the build) is part of the same change.

Not used: a container image scanner. The base image is `python:3.12-slim`, rebuilt on each deploy.

---

## Q5.1 Final deployment and operation

**Service URL / environment / deployed release:**
- System `http://136.116.160.182:8080` (test endpoints on, synthetic data only); tester
  `http://136.116.160.182:8081`.
- Google Compute Engine, project [TEAM: project ID if wanted], zone `us-central1-a`, one
  `e2-medium` VM, Debian 12, 20 GB `pd-balanced` boot disk, static external IP.
- Deployed release: `28c0281`, deployed 2026-12-12 by Daksh Agarwal; `/health` reports it.

**Topology and configuration references:**
- `docker-compose.yml`: two containers, `api` and `tester`, each `restart: unless-stopped` with
  a healthcheck. The `api` stores its SQLite database on the named volume `releasegate-data`
  (`/data/releasegate.db`). Backups go to a bind mount outside the volume
  (`/opt/releasegate/backups`).
- `Dockerfile`, `tester/Dockerfile`: `python:3.12-slim`, non-root user, dependencies from `uv.lock`.
- `deploy/gcp.sh`: VM, static IP and firewall rules allowing only TCP 8080 and 8081.
- `deploy/gcp-startup.sh`: installs Docker and starts the stack on every boot.
- `deploy/releasegate-backup.cron`: nightly backup at 03:30 UTC.
- External dependencies at run time: none. The vulnerability source is the built-in fixture
  source; the service calls no external API.

**Startup or redeployment procedure:** README "Deployment (Google Compute Engine)".
`PROJECT=<id> bash deploy/gcp.sh update [ref]` checks out the exact commit on the VM, rebuilds
and restarts the containers, then runs the non-destructive post-deploy checks
(`scripts/post_deploy_check.sh`), printing PASS/FAIL with a rollback hint.
`deploy/gcp.sh rollback <tag>` redeploys an earlier tag, and `deploy/gcp.sh status` shows the VM
state and both `/health` responses. After a VM reboot, `gcp-startup.sh` brings the stack back up.
Every deploy is recorded in `docs/test-reports/<date>-deploy.md`.

**Health and diagnostics / deployment identity evidence:**
- `GET /health` reports `status` (`ok`, or 503 `unavailable` if the database isn't writable,
  checked with a rolled-back write), the running `commit` (built in from `GIT_SHA`), and the
  vulnerability source mode.
- Each container's Docker healthcheck polls `/health` every 15 s.
- Request logs (`docker compose logs api`) hold one JSON line per request: `request_id`,
  `user_id`, method, path, status, `latency_ms`, the clock value and whether it is overridden,
  and the error code and message for errors.
- Identity: `/health` `commit` equals the deployed SHA. CI stage docker-build asserts that the
  image reports its own commit, and the post-deploy check compares it with the expected SHA.
  Evidence: `docs/test-reports/2026-12-12-deploy.md` (post-deploy checks 9/9 on `28c0281`, `/health`
  commit `28c0281c02ca`).
- Backups: `/var/log/releasegate-backup.log` on the VM; nightly copies seen 2026-11-16..18.

---

## Q5.2 Resource-limit inventory

Hard limit = enforced and stops work; soft = a setting we chose that can be changed; "unknown"
where we have no source. Provider and library values were checked against the sources listed
at the end on 2026-12-12 (S1–S8).

| ID | Resource / component | Value and scope | Source | Enforcement / reset |
|---|---|---|---|---|
| L1 Memory | VM RAM shared by the OS, Docker, `api` and `tester` | 4 GB for the VM (e2-medium); **no per-container limit** in `docker-compose.yml` | S1; `docker-compose.yml` | Hard: the Linux OOM killer ends a process when RAM is exhausted (no swap configured in our files). No reset |
| L2 Storage | 20 GB `pd-balanced` boot disk: OS, Docker images and build cache, the data volume (SQLite), 7 backup copies, container logs | 20 GB per VM | `deploy/gcp.sh` (`--boot-disk-size 20GB`) | Hard at 100%: writes fail. Backups keep the newest 7 (`app/backup.py`). Docker's default `json-file` log driver has `max-size` -1 (unlimited) by default (S3), and we configure no rotation; old images aren't pruned by our deploy script, so both grow until someone cleans up |
| L3 Cloud time limits | Per request / function | **None from the provider**: a GCE VM has no maximum request or function runtime, unlike serverless platforms. Uvicorn 0.54.0 sets no request timeout and no concurrency limit by default (keep-alive 5 s). Total runtime hours: **no quota**; the VM bills a 1-minute minimum, then per second, while running | S2; Uvicorn `config.py` defaults (S8) | Not enforced by the provider. Our own timing limits: L4 |
| L4 Our time limits | `api`, `tester` | SQLite busy timeout 10 s (`app/db.py`); tester waits ≤ 60 s per call to the target (`tester/main.py`); registered maxima tester setup 150 s, run 300 s, system setup 30 s (`docs/registry.md`); Docker healthcheck timeout 5 s, 3 retries; required latencies AC-04 ≤ 10 s and AC-05 ≤ 15 s | code and config | Soft (our settings). The registered maxima are enforced by the grader, not by us |
| L5 CPU | VM | 2 vCPUs, each sustained at 50% of a physical core (100% of one core in total); bursts to 100% of both for about 120 s at full load (token bucket), at no extra charge | S1 | Hard (hypervisor throttling); credits replenish continuously |
| L6 Concurrency | `api` | One Uvicorn process, one worker. Blocking work (SBOM and report-data validation) runs in Starlette's thread pool (AnyIO's default limit of 40 threads, S6). SQLite allows **one writer at a time** (`BEGIN IMMEDIATE`); in WAL mode readers and the writer don't block each other (S4). One instance only: the test clock is in memory | `Dockerfile` CMD, `app/routers/sbom.py`, `app/db.py`, README | Hard for SQLite's single writer (waits ≤ 10 s, then an error); soft for the thread pool (requests queue) |
| L7 Database connections | `api` → SQLite file | No server and no connection cap: one connection per unit of work, opened and closed | `app/db.py` | Not applicable as a count; the limit is L6's writer lock |
| L8 Request size / SBOM | `PUT …/sbom`, `PUT …/report-data` | **No maximum body size** configured. Nesting deep enough to exhaust Python's recursion limit → 400 "nested too deeply". Validation time grows with the square of the component count (5,000 components ≈ 9.7 s) | `app/services/sbom_validation.py`; `docs/test-reports/2026-10-15-phase3-review.md` | Nesting: hard (400). Size: none (bounded only by L1/L5) |
| L9 In-memory retention | `tester`, `api` harness | Tester keeps the last 50 runs and 200 harness sessions; the system keeps per-session coverage for 200 sessions. All lost on restart | `tester/main.py`, `tester/harness.py`, `app/harness.py` | Hard (oldest dropped); reset by a restart |
| L10 Network / bandwidth | VM ingress/egress | Firewall opens only TCP 8080, 8081. e2-medium default egress bandwidth up to 2 Gbps (S1). Egress is billed per GB; no quota set by us | `deploy/gcp.sh`; S1 | Billing, not a stop. Unknown bandwidth headroom (not measured) |
| L11 API quotas | external APIs | **Not applicable at run time**: the service calls no external API. GCP project API quotas apply only to deploy commands (`gcloud`) | `app/services/vulnerability_source.py` (fixture only) | — |
| L12 Budget / billing | GCP project | **[TEAM]**: billing account or course credit, its amount, and whether a budget alert exists | — | **Unknown** until filled in. VM, disk and static IP charge continuously while they exist |

Not applicable or unresolved:
- Per-request cloud time limits (L3) don't exist on a VM; this is stated, not assumed unlimited.
- L12 is unknown until a team member fills it in.
- The memory and bandwidth headroom (L1, L10) hasn't been measured.

---

## Q5.3 Behavior at each limit and supporting evidence

Observations are marked **observed**; everything else is **analysis** from configuration or
provider documentation.

**L1 Memory (4 GB, no container limit).**
- Expected at the boundary: the kernel's OOM killer ends the largest process, most likely the
  `api` during a huge SBOM upload. Docker restarts it (`unless-stopped`).
- Can it continue? Yes, after the restart, with no extra charge.
- User / in-flight / data / recovery: the in-flight request fails (connection reset). Committed
  data is safe, because every change is one SQLite transaction (WAL) and a partial upload
  commits nothing. The test clock and the tester's in-memory reports are lost.
- Evidence: analysis plus restart **observed**: AC-10 restart in CI stage F and live 2026-11-23,
  state identical after restart.
- Not exercised: we never drove the VM out of memory. Unverified: how large an SBOM that takes.
  A reduced-limit experiment (`mem_limit: 256m` on `api`, growing SBOMs) would measure it.

**L2 Storage (20 GB).**
- Expected: SQLite writes fail ("database or disk is full"), so write requests return 500, and
  `/health` returns 503 because its probe write fails. Reads still work. Backups fail.
- Can it continue? No, not for writes. It needs cleanup (prune images, rotate logs, delete old
  backups) or a bigger disk, which charges more per GB-month.
- In-flight / data: the failing transaction rolls back, so no partial write; earlier data is kept.
- Evidence: analysis of `app/routers/health.py` and SQLite's `SQLITE_FULL` result ("a write could
  not complete because the disk is full", S5). Not exercised.
  Usage today: [TEAM / AFTER DEPLOY: `df -h /` and `docker system df` on the VM]. The unrotated
  logs and unpruned images are our main growth risk (Q7.1 F4).

**L3 Cloud time limits (none on a VM).**
- Expected: nothing stops a long request on the provider side. A slow request (L8) runs to
  completion, or until the client gives up.
- Can it continue? Yes. The VM bills per second whether busy or idle, so there is no extra
  charge for long requests.
- Evidence: documentation (S2) and configuration (no timeout set in `Dockerfile` CMD; Uvicorn
  default, S8). Not exercised.

**L4 Our time limits.**
- SQLite busy timeout 10 s: a second writer waits up to 10 s for the lock, then fails with 500.
  Not observed at course load: writes take milliseconds, and the fixture SBOM validates in about
  8 ms (2026-10-15 review).
- Tester's 60 s per call: **observed** in `tests/tester/test_target_timeout.py`, a
  reduced-limit experiment.
  - A real HTTP server delaying its answer by D seconds: with the timeout at 3 × D, setup
    succeeds; at D / 4, the tester returns 500 with source `communication` and records the
    session's remaining tests as error/skip.
  - Relationship to production: same code path. Only the timeout and delay are scaled; 60 s
    against Team 2's measured 15.8–16.2 s Cloud Run cold starts.
  - The Phase 5 autograder failure (Q4 0/8) was this limit at its old 15 s value.
- Registered maxima: our runs against Team 2 took 13 s (2026-12-06), well inside 300 s.
- AC-04/AC-05: live 0.03 s and 0.02 s (2026-11-23), far inside 10 s and 15 s.

**L5 CPU (shared core).**
- Expected: CPU-heavy work (large SBOM validation) runs slower when throttled. Other requests
  still get answered, because validation runs in the thread pool, but more slowly.
- Can it continue? Yes, with no extra charge; a bigger machine type costs more.
- Evidence: **observed** before the thread-pool fix: a 5,000-component upload took 9.7 s and
  blocked `/health` for 9.0 s (2026-10-15 review). That problem was fixed by moving validation
  off the event loop. Not re-measured since the fix.

**L6 Concurrency.**
- Expected: concurrent writes are serialized by SQLite, each waiting ≤ 10 s (L4). With more than
  40 blocking requests in flight, further requests queue in the thread pool.
- Second tester run on the same session: 409, **observed** in `tests/test_harness.py`.
- Data: serialized writes keep each change atomic with its audit entry.
- Evidence: configuration plus the 409 tests. Load beyond the course workload wasn't measured.

**L7 Database connections.** Not applicable as a count (see L6); no separate evidence.

**L8 Request size / SBOM.**
- Nesting too deep → 400 `INVALID_SBOM` "nested too deeply", nothing stored, the service keeps
  running. **Observed** in `tests/acceptance/test_sbom.py` and `tests/unit/test_sbom_validation.py`.
- Very large bodies: no 413. The upload is read into memory and validated, taking about 10 s at
  5,000 components (**observed**, before the thread-pool fix); much larger uploads reach L1/L5.
- Data: an invalid or interrupted upload leaves the previous components unchanged
  (`contract.invalid_keeps_existing`, **observed** in every tester run).
- Unverified: the size at which memory runs out.

**L9 In-memory retention.**
- At 200 sessions, the system's oldest coverage record is dropped, and a report for it returns
  the live count. **Observed** in `test_only_the_latest_sessions_counts_are_kept`, a
  reduced-limit experiment with the cap set to 1.
- The tester's caps behave the same way. Analysis: we found no test that fills them.
- On restart all of these are lost; stored data isn't affected.

**L10 Network.**
- Expected: no stop at a quota; egress is billed per GB. At course traffic (KB per request),
  the cost is negligible.
- Evidence: analysis of documentation (S1). Not exercised.

**L11 API quotas.** Not applicable (no external API at run time).

**L12 Budget.**
- [TEAM]: if a budget alert exists, it notifies and doesn't stop the VM. If the course credit
  runs out, GCP stops billable resources [verify against the course's billing terms].
- Unknown until filled in.

**Conclusion and evidence limits:**
- Measured: the tester timeout, nesting, session caps, restarts, latency and the pre-fix large
  SBOM timing.
- Analysis only: memory, disk, CPU throttling, bandwidth and budget.
- The largest unverified risk is disk growth from unrotated logs and unpruned images (L2).

---

## Q7.1 Failure mode and effects analysis (FMEA)

**Scope / model references / exclusions:**
- Boundary: the deployed system as delivered, meaning the `api` container, its SQLite volume,
  the VM and its network path, the `tester` container, and the test-control endpoints. Plus the
  one external dependency our tester needs during cross-team runs: Team 2's Cloud Run service.
- Models: deployment topology (Q5.1, `docker-compose.yml`), architecture and behavior models
  (Q2.1), design requirements DR-01..DR-14 (`docs/design-requirements.md`).
- Excluded:
  - Google Cloud's own regional outages: no mitigation is possible with one VM, beyond noting it.
  - Team 2's internal faults: their system, their analysis.
  - The vulnerability database: no external source is deployed; the fixture source is local.
  - Client-side input mistakes: those are 400s by design and covered in Q3.2.

Severity (S), occurrence (O) and detectability (D) are qualitative: High / Medium / Low. For D,
"Low" means hard to detect.

| # | Component / dependency | Failure mode | System / user effect | Detection | Existing or proposed mitigation |
|---|---|---|---|---|---|
| F1 | `api` process | Hangs (deadlock, stuck thread) or crashes in a loop | Every request times out or is refused; graders and Team 2 see the service as down | Docker healthcheck marks it `unhealthy`, **but restart policies act only when a container exits, not on health status** (S7); no uptime monitor; noticed only when someone calls it | Existing: `restart: unless-stopped` (covers crashes, not hangs). Proposed: external uptime check on `/health` with an alert, and restart-on-unhealthy (Q7.3) |
| F2 | VM / host | VM stopped, rebooted or zone issue | Total outage until it returns | `deploy/gcp.sh status`; no alert | Existing: `gcp-startup.sh` restarts the stack on boot; static IP keeps the URL. Proposed: uptime check (same as F1) |
| F3 | SQLite file on the data volume | Corruption, accidental deletion (`docker compose down -v`) or loss of the volume | Releases, incidents, reports and the audit log lost or unreadable; `/health` 503; requests 500 | `/health` 503; request logs | Existing: nightly online backup (`PRAGMA integrity_check`), 7 copies outside the volume, documented restore. **Gap: the restore has never been tried** |
| F4 | Boot disk (20 GB) | Fills up with unrotated container logs, unpruned images and build cache | All writes fail (500), `/health` 503, backups fail | Only when it happens; no disk alert | Proposed: Docker log rotation (`max-size`/`max-file`), `docker image prune` in `gcp.sh update`, disk-usage line in `gcp.sh status` |
| F5 | Injectable test clock | Left overridden after a test run (as Team 2's 2026-11-02 run did: frozen at 2026-11-01T23:59:59Z) | Support status and deadline statuses shown for the wrong time: wrong `pending`/`overdue` answers | `clock_overridden: true` in every request log line; not shown in `/health` | Existing: our tester resets at the end of every run; a restart returns to real time. Proposed: show the clock override in `/health` |
| F6 | Unauthenticated test endpoints (`ENABLE_TEST_ENDPOINTS=true` on the evaluation server) | Anyone calls `POST /api/v1/test/reset` or `/test/setup` | All data and the audit log wiped; the demo state lost mid-grading | Request log line for the reset; audit log empty | Existing: gated by the flag (off by default; `reset()` refuses when off), synthetic data only, runs announced to Team 2. Accepted risk for the evaluation deployment |
| F7 | Large SBOM upload | CPU and memory consumed by quadratic validation | Slow responses for everyone; at the extreme, OOM (F1) | `latency_ms` in request logs | Existing: validation runs off the event loop. Proposed: a documented maximum component count or body size (413) |
| F8 | External: Team 2's Cloud Run (our tester's target) | Cold start longer than our call timeout | Our tester's setup fails (500), so the graded cross-team run scores 0 (Phase 5 Q4: 0/8) | Tester's 500 with source `communication` | Existing (fixed 2026-12-11): per-call timeout 15 s → 60 s; registered limits raised; tested in `tests/tester/test_target_timeout.py` |

**Severity / occurrence / detectability with basis:**
- **F1:** S High (total outage). O Low (never observed in production logs; inference from a
  single process). D Low (no alert; healthcheck doesn't act). Uncertainty: no long-run
  observation data.
- **F2:** S High. O Low (GCE VMs are not preemptible here). D Medium (`status` shows it, but
  only when someone runs it).
- **F3:** S High (audit evidence lost, REQ-08). O Low. D High (503 right away). The recovery is
  untested, so the real severity is uncertain.
- **F4:** S High. O Medium: two growth sources without cleanup, and each deploy adds images.
  The rate isn't measured (uncertain). D Low.
- **F5:** S Medium (wrong regulatory-deadline statuses, but on synthetic data). O Medium
  (**observed** once, 2026-11-02). D Medium (only in the logs).
- **F6:** S Medium on the evaluation server (synthetic data); it would be High with real data,
  which is why the flag is off by default. O Low–Medium (open URL, but the endpoint isn't
  advertised). D High (logged).
- **F7:** S Medium. O Low (no real SBOM that large in the course). D Medium.
- **F8:** S High for grading. O High before the fix (**observed**: Phase 5 Q4 0/8); Low after.
  D High.

**Priority failure modes:** F1 and F2 first: a silent outage is total, and we'd learn of it from
a grader. F4 next: likely over months, cheap to prevent, and hard to see. F3's untested restore
after that. F8 was the top priority and is now mitigated and tested.

---

## Q7.2 Fault-tree analysis (FTA)

**Representative request and successful completion:**
`GET /api/v1/vulnerabilities/{cveId}/affected-releases` for a known CVE (REQ-03, the core
"which supported releases does this CVE affect" workflow). Success means an HTTP 200 whose
`supported`/`unsupported` groups contain exactly the affected releases, with support status
computed for the real current time, within N seconds.

**N and its reference:** N = 10 s, from AC-04 ("every query completes within 10 seconds"; shared
specification §4.1, REQ-03).

**Fault tree:** figure `docs/figures/fault_tree_q7_2.svg` (upload it, or open it in a browser and
print to PDF). The Mermaid block below is the same tree in text form; GitHub draws it at this
document's URL.

```mermaid
flowchart TD
  TOP["TOP: no successful CVE-query response within 10 s"]
  G0{{"OR"}}
  TOP --- G0
  A["A. Request never reaches the app"]
  B["B. App reached, but no response within 10 s"]
  C["C. Response arrives but is an error"]
  D["D. 200 arrives but the answer is wrong"]
  G0 --- A & B & C & D

  GA{{"OR"}}
  A --- GA
  A1["VM stopped or rebooting (F2)"]
  A2["Zone or network outage (excluded: provider)"]
  A3["Firewall rule or static IP removed"]
  A4["api container down"]
  GA --- A1 & A2 & A3 & A4
  GA4{{"AND"}}
  A4 --- GA4
  A4a["Container crashes or is OOM-killed (F1, F7)"]
  A4b["Restart fails or loops (bad image, disk full F4)"]
  GA4 --- A4a & A4b

  GB{{"OR"}}
  B --- GB
  B1["Process hung (F1); healthcheck doesn't restart it"]
  B2["Server overloaded"]
  GB --- B1 & B2
  GB2{{"AND"}}
  B2 --- GB2
  B2a["Large SBOM validations in flight (F7)"]
  B2b["Shared-core CPU throttled or thread pool full (L5, L6)"]
  GB2 --- B2a & B2b

  GC{{"OR"}}
  C --- GC
  C1["503: vulnerability source unreachable"]
  C2["404: CVE records missing (reset or never loaded, F6)"]
  C3["500: database unreadable"]
  GC --- C1 & C2 & C3
  GC3{{"OR"}}
  C3 --- GC3
  C3a["SQLite file corrupted or volume lost (F3)"]
  C3b["Disk full during WAL checkpoint (F4)"]
  GC3 --- C3a & C3b

  GD{{"OR"}}
  D --- GD
  D1["Wrong support grouping"]
  D2["Components missing (SBOM never stored or wiped, F6)"]
  GD --- D1 & D2
  GD1{{"AND"}}
  D1 --- GD1
  D1a["Test clock left overridden (F5)"]
  D1b["A release's support_end_date lies between the frozen and the real time"]
  GD1 --- D1a & D1b
```

**Main assumptions, recovery mechanisms and shared dependencies:**
- **Shared dependencies.** One VM, one process and one SQLite file sit under branches A, B and
  C. There is no redundancy, so each of them is a single point of failure, and branch A alone
  can cause the top event.
- **The query is read-only.** In WAL mode it isn't blocked by a concurrent writer, so the
  SQLite writer lock (L4/L6) isn't a cause of B. Only database unavailability (C3) is.
- **Recovery mechanisms:**
  - `restart: unless-stopped` turns a crash (A4a) into a short outage unless the restart also
    fails, hence the AND gate.
  - `gcp-startup.sh` recovers A1 after a reboot.
  - Nightly backups bound the data loss in C3a to under 24 hours, if the restore works.
  - Nothing automatic recovers B1 (hang) or D1 (clock).
- **C1 is a designed outcome, not a defect.** REQ-04 requires the explicit 503 instead of an
  empty answer. It counts as "not successful" because the user gets no result. With only the
  fixture source deployed, C1 happens only if the source is set to unreachable by the test
  endpoint.
- Network failures outside GCP and on the client side are outside the system boundary.
- Client errors (a malformed CVE ID → 400) aren't failures.

---

## Q7.3 Reliability decision and validation

**Failure path / effect / FMEA link:** B1 together with A4. The `api` process hangs, or keeps
failing, and nothing notices or recovers it. This is FMEA F1 (and F2 for detection). The effect
is a silent total outage: every request, including the representative CVE query, gets no
response, and the team learns of it only when a grader or Team 2 reports it.

**Mitigation / mechanism / assumptions / tradeoffs:** two parts.
1. **Detect.** An external uptime check calls `GET /health` every minute from outside the VM:
   a Google Cloud Monitoring uptime check, or a free external monitor. It alerts the team by
   email after 2 consecutive failures. The Phase 2 report already committed to an uptime ping
   (§7.3), and it is still open (goal G7).
2. **Recover.** Restart the `api` container when its existing healthcheck reports `unhealthy`.
   This can be a small cron job or systemd timer on the VM, or an auto-heal sidecar container,
   because Docker's restart policies act only when a container exits, not on health status (S7).

Assumptions:
- `/health` reflects real usability. It does a real database write and rolls it back, so it
  catches both a hung server and an unwritable database.
- A restart clears the hang. It doesn't fix a hang caused by bad data, which would loop.

Tradeoffs:
- A restart loses in-memory state: the test clock and per-session coverage. A restart during a
  grader's session would disturb that session, so the restart threshold should be several
  minutes, not one failed check.
- An external monitor sends health-check traffic and, for Cloud Monitoring, may be billed
  beyond the free allowance [verify].
- Alerts go to team email: a person must still act if the restart doesn't help.

**Implementation status / validation method / results:** **not implemented; untested.**

How we would validate it:
1. On a staging copy of the VM, or the evaluation VM after warning Team 2, pause the container
   (`docker compose pause api`) to simulate a hang. Measure the time to the alert and to an
   automatic restart; target under 5 minutes.
2. Kill the process to check the crash path still recovers.
3. Stop the VM to check that the external check alerts with nothing on the VM running.

Evidence of effectiveness: the measured detection and recovery times, plus the alert emails.
Until then we report only the existing evidence: the crash-restart path behaves as expected
across planned restarts (AC-10 in CI and live).

---

## Placeholders to fill

**After the deploy of `28c0281`** (read-only, safe to do as soon as Daksh finishes):
1. Done (2026-12-12): Q3.1 and Q5.1 now cite `/health` on `28c0281` and `docs/test-reports/2026-12-12-deploy.md`.
2. Q4.2: regenerate `docs/metrics.md` on the deployed commit for the per-AC counts.
3. Q4.2 / Q4.3 live evidence: a grader-style run of our tester against our live system. **It
   resets the live demo data**, so it needs the team's OK (and re-seeding afterwards, as
   `deploy/gcp.sh full` does). Otherwise cite the 2026-11-23 full run on `2106a76`.
4. Q5.3 L2: `df -h /` and `docker system df` on the VM (Daksh, since he has `gcloud`).

**Team only:**
- L12: billing account or course credit, its amount, any budget alert.
- The GCP project ID, if you want it in Q5.1.
- Renumber S1–S8 into the report's reference order (Section 11).

**Sources checked on 2026-12-12** (renumber to match Section 11 when the report is assembled):
- S1. Google Cloud. "General-purpose machine family for Compute Engine" (E2 shared-core: e2-medium
  2 vCPUs, 4 GB, each vCPU sustained at 50%, bursts about 120 s at 100%; default egress up to
  2 Gbps). https://cloud.google.com/compute/docs/general-purpose-machines. Accessed 2026-12-12.
- S2. Google Cloud. "VM instance pricing" (1-minute minimum, then per-second billing).
  https://cloud.google.com/compute/vm-instance-pricing. Accessed 2026-12-12.
- S3. Docker. "JSON File logging driver" (`max-size` defaults to -1, unlimited).
  https://docs.docker.com/engine/logging/drivers/json-file/. Accessed 2026-12-12.
- S4. SQLite. "Write-Ahead Logging" (readers and writers don't block each other; one writer at a
  time). https://www.sqlite.org/wal.html. Accessed 2026-12-12.
- S5. SQLite. "Result and Error Codes", `SQLITE_FULL`. https://www.sqlite.org/rescode.html.
  Accessed 2026-12-12.
- S6. AnyIO 4.16.0. "Working with threads" (default worker thread limiter of 40).
  https://anyio.readthedocs.io/en/stable/threads.html. Accessed 2026-12-12.
- S7. Docker. "Start containers automatically" (restart policies act when a container exits; a
  policy takes effect only after the container has run 10 s).
  https://docs.docker.com/engine/containers/start-containers-automatically/. Accessed 2026-12-12.
- S8. Uvicorn 0.54.0, `uvicorn/config.py` in the locked package (no request timeout, no
  concurrency limit, keep-alive 5 s by default). https://github.com/encode/uvicorn. Version pinned
  in `uv.lock`.
- Also cite: the course "Cross-team Testing Interface" spec v2; `docs/phase2_report.pdf` (shared
  specification §4.1 AC-04, §7.2, §7.3); CycloneDX specification v1.6.
