# Cybersecurity case

**System:** ReleaseGate, release `cdf86de` (tag `phase6`, deployed 2026-12-14 UTC), on one Google Compute Engine VM
at `http://136.116.160.182` (system `:8080`, tester `:8081`).
**Status:** draft, written 2026-12-12; needs a team member's review.
**Related:** deployment topology (report Q5.1 figure; defined by `docker-compose.yml` and `deploy/`),
FMEA and fault tree (report Q7), compliance case (`docs/compliance-case.md`),
audit-log evidence (`docs/audit-immutability.md`).

## 1. Claim and assumptions

**Claim.** For the evaluation deployment (synthetic data only), ReleaseGate protects the
**integrity of its compliance evidence** against anything an API caller can do: no request can
edit or remove audit entries, no rejected request changes state, and malformed or hostile input
is refused without crashing the service. It does **not** claim confidentiality or authenticated
identity: the pod specification leaves authentication out of scope (Phase 2 report §5), and the
deployment uses plain HTTP.

**Assumptions** (the claim holds only while these do):

- A1. The deployment holds synthetic data only. Real incident data (details of actively
  exploited, unpatched vulnerabilities) would need authentication and TLS first (§5).
- A2. Only the team can log in to the VM or the Google Cloud project; their Google accounts are
  protected (not verified by us).
- A3. Test endpoints (`ENABLE_TEST_ENDPOINTS=true`) are on only for the evaluation deployment;
  the default is off.
- A4. Dependencies come from PyPI and the official `python:3.12-slim` image, pinned in `uv.lock`.

## 2. Data-flow diagram

```mermaid
flowchart LR
  subgraph Internet["Untrusted: the internet"]
    U["Users / demo callers<br/>(X-User-Id, no auth)"]
    G["Course autograder"]
    T2T["Team 2's tester"]
    T2S["Team 2's system<br/>(Cloud Run, HTTPS)"]
    ATK["Any client that knows the URL"]
  end
  subgraph Admin["Team-controlled"]
    OP["Operator machine<br/>(gcloud, deploy/gcp.sh)"]
    GH["GitHub repo + CI"]
    PYPI["PyPI / Docker Hub<br/>(dependencies, base image)"]
  end
  subgraph VM["Trust boundary: GCE VM (firewall allows TCP 8080, 8081)"]
    subgraph API["Process: api container (non-root)"]
      R["Project API /api/v1/*"]
      TE["Test endpoints /api/v1/test/*, /test/*<br/>(only if ENABLE_TEST_ENDPOINTS)"]
    end
    TS["Process: tester container (non-root)"]
    DB[("Data store: SQLite<br/>releases, SBOM components,<br/>incidents, report data, audit log")]
    BK[("Data store: nightly backups")]
    LG[("Data store: JSON request logs")]
  end
  U -- "HTTP JSON" --> R
  ATK -- "HTTP" --> R
  ATK -- "HTTP" --> TE
  G -- "HTTP /test/*" --> TE
  G -- "HTTP /test/*" --> TS
  T2T -- "HTTP" --> R
  T2T -- "HTTP reset/clock" --> TE
  TS -- "HTTP to any target_url" --> R
  TS -- "HTTPS" --> T2S
  R -- "SQL (parameterised)" --> DB
  TE -- "reset / clock" --> DB
  DB -- "online backup 03:30 UTC" --> BK
  R --> LG
  OP -- "SSH via gcloud" --> VM
  GH -- "git checkout at deploy" --> VM
  PYPI -- "build time" --> VM
```

Trust boundaries: (1) internet → VM (firewall, ports 8080 and 8081 open to `0.0.0.0/0`,
`deploy/gcp.sh`); (2) API caller → data store (only through the API's validation and
transactions); (3) build-time supply chain → running images; (4) operator → VM (SSH through
gcloud; the default network's SSH rule is not managed by our scripts).

## 3. Assets, entry points and attacker capabilities

**Assets.**

| ID | Asset | Property that matters |
|---|---|---|
| AS1 | Audit log | Integrity, completeness (it is the compliance evidence, REQ-08) |
| AS2 | Incident, deadline and report data | Integrity (wrong deadlines or report content mislead staff); confidentiality in real use |
| AS3 | Releases and SBOM components | Integrity (they decide which releases a CVE affects, REQ-03) |
| AS4 | Service availability | Staff need the deadlines when an incident is open |
| AS5 | The clock ("now") | Integrity: support status and deadline statuses depend on it |
| AS6 | The VM, images and deploy access | Integrity of everything above |

**Entry points.** E1 project API on `:8080`; E2 test endpoints on `:8080` (evaluation only);
E3 tester on `:8081` (`/test/setup` takes any `target_url`); E4 SSH and the Google Cloud console;
E5 dependencies and base image at build time; E6 the SQLite file and backups on the VM disk.

**Attacker capabilities considered.**

- C1 Unauthenticated internet client: knows the URL (it is in the course endpoint registry), can
  send any HTTP request, any headers and any body.
- C2 On-path network attacker between a client and the VM (traffic is plain HTTP).
- C3 Malicious or vulnerable dependency.
- Out of scope: an attacker with the team's Google credentials or shell access on the VM (A2);
  such an attacker controls everything and is only limited by backups.

## 4. Threats → security requirement → control or gap

| ID | Threat (STRIDE) | Asset and path | Security requirement | Control or gap | Rationale and assumptions |
|---|---|---|---|---|---|
| TH1 | Tampering / repudiation: edit or delete audit entries | AS1 via E1 (`PATCH`/`DELETE /audit-logs/{id}`) or any SQL path | REQ-08: entries can't be edited | **Control:** 405 on PATCH/DELETE; DB triggers reject UPDATE, DELETE and INSERT OR REPLACE; one INSERT path; audit written in the same transaction as each change | Holds for every API caller; not against E6 (file access), see TH9 |
| TH2 | Spoofing: claim another user's identity | AS1, AS2 via E1 (`X-User-Id`) | REQ-08: log the user | **Gap (accepted):** `X-User-Id` is required and logged but not authenticated; the pod spec puts authentication out of scope (Phase 2 §5) | Acceptable only under A1; real use needs authentication |
| TH3 | Tampering: unauthorised writes (register releases, replace SBOMs, record submissions, change report data) | AS2, AS3 via E1 | Integrity of compliance records | **Partial:** no authorisation (same gap as TH2); every write is validated fully before anything is stored and is audited with time and claimed user, so changes are detectable | Detection, not prevention |
| TH4 | Tampering / DoS: wipe all data through the test reset | AS1–AS3 via E2 (`POST /api/v1/test/reset`, `/test/setup`) | Test controls must not reach production | **Control:** test routes mounted only when `ENABLE_TEST_ENDPOINTS=true` (default false); `Database.reset()` refuses otherwise. **Accepted risk** on the evaluation deployment, where they are on | The course harness needs reset; data there is synthetic (A1, A3) |
| TH5 | Tampering: move the clock | AS5 via E2 (`PUT /api/v1/test/clock`) | Deadlines computed from the true time | **Control:** same gating as TH4; every log line records `clock_overridden`. Gap: `/health` doesn't show an overridden clock (Q7.1 F5) | Same as TH4 |
| TH6 | Information disclosure: read incident and report data; sniff traffic | AS2 via E1 (C1), and on the wire (C2) | Confidentiality of unpatched-vulnerability details in real use | **Gap (accepted for evaluation):** no authentication, no TLS. Report text is never copied into the audit log (field names only), and request logs record only error codes and messages, which name fields, not values | Acceptable only under A1 |
| TH7 | Tampering / DoS: malformed or hostile input (bad JSON, wrong types, deep nesting, trailing newlines, huge SBOMs) | AS3, AS4 via E1 | Reject invalid input with a reason; never crash | **Control:** strict validation (400, never 422 or 500); timestamp and CVE regexes use `fullmatch`; nesting too deep → 400; CPU-heavy validation runs off the event loop. **Gap:** no request-size limit and no rate limit | A very large upload can still exhaust memory or CPU (Q5 L1, L5, L8) |
| TH8 | Tampering: injection | AS1–AS3 via E1 | Stored text can't change queries | **Control:** every query uses SQLite parameters; no SQL is built from request data. The API returns JSON only and renders no HTML | A client that renders report text as HTML must escape it |
| TH9 | Tampering: edit the SQLite file or drop the triggers on the host | AS1 via E6 | Audit immutability | **Gap (stated limit):** anyone with write access to the file can do it; mitigation is restricted VM access (A2) and nightly backups outside the volume; restoring the newest backup was tested on 2026-12-13 | Phase 2 report Q8.1 already states this limit |
| TH10 | Misuse of the tester as a request relay (server-side request forgery) | Third-party services via E3 | The tester should only test intended systems | **Gap:** `/test/setup` accepts any http(s) `target_url` and then sends test traffic, including reset calls, to it. Requests carry no credentials or cloud metadata headers, so the Google metadata server (which requires a `Metadata-Flavor` header) is not reachable through it | The course interface requires arbitrary targets; an allowlist of registered pod URLs would close it |
| TH11 | Vulnerable or malicious dependency | AS4, AS6 via E5 | Known-vulnerable components are found and fixed | **Partial:** versions and hashes pinned in `uv.lock`, installed with `--locked`; pip-audit in CI fails the build on any known advisory in the locked runtime dependencies (the 3 found on 2026-12-12 in certifi and opentelemetry-api were fixed by upgrades in `cdf86de`). **Gap:** no image scan | See §6 |
| TH12 | Elevation of privilege inside a container | AS6 via any code-execution bug | Limit damage of a compromise | **Control:** both containers run as non-root users; no secrets in the repository or images (`.env` is git-ignored) | Doesn't stop access to the data volume the api can write |
| TH13 | DoS: service down and nobody notices | AS4 | Availability while incidents are open | **Partial:** restart on crash, health checks, startup script after reboot, and an external uptime check on `/health` every 5 minutes from 4 regions that emails the team when it fails. Since `cdf86de`, `deploy/autoheal.sh` (cron, every 2 minutes) restarts a container Docker marks unhealthy, so a hung api recovers without a person (Q7.1 F1, Q7.3). **Gap:** up to about 45 s to be marked unhealthy plus up to 2 minutes before the restart | The alert path is configured but has not been triggered by a real failure |

## 5. Evidence for each claimed control

Implemented and verified controls (final release `28c0281`, CI run
https://github.com/sanjayriram44/ReleaseGate/actions/runs/48919669361 unless stated):

| Control | Method and scope | Result / evidence | Limitations |
|---|---|---|---|
| Audit entries can't be edited or deleted (TH1) | Unit tests on a real SQLite file; static scan of every `.py` under `app/` for SQL on `audit_log` | Pass: `tests/unit/test_audit_immutability.py` (`test_triggers_reject_changes`, `test_replace_by_event_id_is_rejected_too`, `test_only_the_gated_reset_changes_or_removes_audit_rows`, `test_the_only_insert_is_audit_record`) | The text scan would miss SQL assembled from fragments at runtime (none exists) |
| 405 on audit edits through the API (TH1) | Acceptance tests and the tester over HTTP | Pass: `tests/acceptance/test_audit.py::test_patch_and_delete_are_405`; tester `ac09.immutable`, `contract.audit_patch`, `contract.audit_delete` (AC-09 9/9) | |
| Change and audit entry in one transaction; rejected requests write nothing (TH1, TH3) | Acceptance tests | Pass: `test_audit.py::test_failed_requests_write_no_events`, `::test_each_state_change_writes_one_event_with_user`; `test_audit_coverage.py` (every state-changing route has an audit test) | |
| `X-User-Id` required on every write (TH2, TH3) | Acceptance tests | Pass: `test_releases.py::test_missing_user_id_is_400`, `test_incidents.py::test_missing_user_is_400`, `test_sbom.py::test_put_sbom_requires_user_id` | Presence only; identity is not verified |
| Test endpoints absent and reset refused in production configuration (TH4, TH5) | Unit tests building a production-configured app | Pass: `tests/unit/test_reset_gate.py` (`test_production_app_mounts_no_test_routes`, `test_production_database_refuses_to_reset`, `test_production_reset_routes_are_absent_and_the_log_survives`) | Evaluation deployment runs with them on (A3) |
| Input validation without crashes (TH7) | Unit, acceptance and tester checks with malformed input | Pass: `unit/test_sbom_validation.py` (`test_too_deeply_nested_components_are_rejected_not_a_crash`, `test_too_deeply_nested_json_is_rejected_not_a_crash`), `test_trailing_whitespace.py`, `test_sbom_media_type.py`; AC-03 and AC-06 failure paths; tester `contract.invalid_keeps_existing` | No test with very large bodies; size and rate limits absent |
| Parameterised SQL only (TH8) | Code review (search of `app/` for SQL built with f-strings or `format`) | None found (2026-12-12) | Review, not a tool; no SAST rule set (Ruff's security rules are not enabled, Q4.4) |
| Non-root containers, no secrets in repo (TH12) | Configuration review | `Dockerfile` `USER app`, `tester/Dockerfile` `USER tester`; `.gitignore` covers `.env` | No image scan |
| Pinned dependencies; known-vulnerability scan (TH11) | `uv sync --locked` in CI; CI job `dependency-audit`: pip-audit 2.10.1 `--strict` on the exported locked runtime dependencies | Lockfile check passes; 0 advisories on `cdf86de` (CI run 49184502174). The 3 advisories in 2 packages found by hand on 2026-12-12 (Q4.4) were fixed by the upgrades in `cdf86de` | Python packages only; no image scan |
| External uptime check and alert (TH13) | Google Cloud Monitoring check `releasegate-health`, created 2026-12-13 | Passed in all 4 regions on its first runs; alert policy emails the team after more than one region fails for a minute (`docs/test-reports/2026-12-13-deploy-full.md`) | The alert has not yet fired on a real outage; detection only, no automatic recovery |
| Automatic restart of a hung api (TH13, Q7.3) | CI container-smoke on `cdf86de`: `scripts/check_autoheal.sh` freezes the api with SIGSTOP, waits for Docker to mark it unhealthy, runs `deploy/autoheal.sh`, then checks `/health` and that the data is unchanged | Pass (CI run 49184502174); on the VM the cron job is installed and both containers healthy (`docs/test-reports/2026-12-14-deploy.md`) | Not yet triggered on the VM; a restart loses the test clock and per-session code coverage |
| Backups can be restored (TH9) | Restore of the newest nightly backup into a scratch container on the VM, 2026-12-13 | PASS: `PRAGMA integrity_check` ok; app served it with the audit log and data intact; PATCH on an audit event 405 (same report) | Tested on a copy, not by replacing the live database |
| Firewall exposes only the two service ports (boundary 1) | Configuration review of `deploy/gcp.sh` | Rules allow TCP 8080 and 8081 from anywhere | SSH rule of the default network not managed or checked by us |

Proposed or untested controls (not claimed as working): authentication and TLS (TH2, TH3, TH6);
request-size and rate limits (TH7); a target allowlist for the tester (TH10); image scanning
(TH11).

## 6. Unresolved risks

| Risk | Consequence | Proposed treatment |
|---|---|---|
| No authentication or authorisation (TH2, TH3, TH6) | Anyone with the URL can read and change records and claim any identity | Accepted for the synthetic-data evaluation deployment; before real use, put an authenticating proxy with TLS in front of the API and map identities to `X-User-Id` |
| Test reset reachable on the evaluation deployment (TH4) | Anyone can wipe the data and audit log, possibly during grading | Accepted (the course harness requires it); runs are announced to Team 2; turn the flag off after grading |
| No size or rate limits (TH7) | A large upload or request flood can slow or stop the service | Body-size limit (413) and a per-client rate limit at the proxy |
| Tester relays requests to any URL (TH10) | Third parties can be sent reset traffic from our IP | Restrict `target_url` to the registered pod URLs once grading is over |
| New dependency advisories (TH11) | A package in a deployed release can gain a published vulnerability after the release (3 did between Phase 5 and 2026-12-12) | CI fails on any advisory at the next build; upgrade and redeploy, as in `cdf86de` |
| Host-level tampering (TH9) | Audit log can be altered by someone with VM access | Restricted access (A2) and nightly backups with a tested restore (2026-12-13) |

## 7. Conclusion

**Supported:** integrity of the audit log against every API path, atomic validated writes,
robust rejection of malformed input, and test controls that a production configuration doesn't
expose. Each of these has passing automated tests on the final release.

**Assumed, not shown:** that the VM and the team's cloud accounts are not compromised (A2), and
that only synthetic data is stored (A1).

**Not supported, by design of the course prototype:** confidentiality and authenticated
identity. The deployment is fit for evaluation with synthetic data, not for real incident data,
until authentication, TLS and request limits are added.
