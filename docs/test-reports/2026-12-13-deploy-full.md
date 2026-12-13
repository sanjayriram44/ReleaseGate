# Full live run, 2026-12-13

**Commit:** `0b6b5b7878f960e8e7ead3e13897f842c7f9edf7`
**Target:** `http://136.116.160.182:8080`
**Mode:** full (destructive: tester run, smoke test and an AC-10 restart; the demo data was re-seeded afterwards)
**Result:** 122/122 passed (required tester checks, AC-01..AC-09 and the contract, plus the run steps; 0/0 informational)
**AC-10:** PASS
**Latency:** slowest AC-04 query 0.03 s; slowest AC-05 error 0.13 s (limits 10 s and 15 s)

| Step | Result | Detail |
|---|---|---|
| health | PASS | ok, commit 0b6b5b7878f9 |
| openapi | PASS | all 20 built contract operations listed |
| test-endpoints | PASS | on (GET /test answered 200) |
| malformed-request | PASS | 400 INVALID_REQUEST: product is required |
| cve-query | PASS | 404 CVE_UNKNOWN in 0.09 s |
| tester | PASS | 114/114 required, 0/0 informational |
| smoke | PASS | ALL CHECKS PASSED |
| ac10-restart | PASS | state unchanged after restart (same clock, exact JSON) |
| reseed | PASS | demo data at real time: release rel-1806c24f, incident inc-2521be06 |

**Main problem / owner:** none. Run by Claude with Daksh Agarwal's approval after the `0b6b5b7`
deploy (`2026-12-13-deploy.md`); the live data was reset and re-seeded as above. Earlier the same
day the same run passed 122/122 on `28c0281` (demo `rel-2369e1c8`, `inc-b211ec61`); the operations
checks below are from that morning and still apply (`0b6b5b7` changes only the per-session code
coverage).

## Operations (G7)

**Restore test:** PASS. The README restore steps were run on the VM against a scratch copy, not
the live database: the newest nightly backup (`/opt/releasegate/backups/releasegate-20261213T033003Z.db`,
one of 7, Dec 7–13) was copied into a throwaway container from the deployed `api` image
(`docker compose run --rm --no-deps`), checked with `PRAGMA integrity_check` (`ok`), and served by
the app with test endpoints off. `/health` 200; the audit log had the 5 events of the previous demo
data (`RELEASE_REGISTERED`, `SBOM_STORED`, `INCIDENT_CREATED`, 2 × `REPORT_DATA_STORED`); release
`rel-9eb62c80` with 25 components; incident `inc-dabf3e7f` with its deadlines computed; `PATCH` on
an audit event 405. The live `api` container was not stopped (no restart after the AC-10 step) and
still held the newly seeded demo data.

**Uptime monitor:** PASS. Google Cloud Monitoring uptime check `releasegate-health`
(`releasegate-health-KKGbCIUoi6o` in project `project-13c0e17b-3f88-45f0-be0`), created
2026-12-13 04:31 UTC: HTTP `GET http://136.116.160.182:8080/health`, passes when the body contains
`"status":"ok"`, every 5 minutes, 10 s timeout, from the default regions (Asia Pacific, Europe,
North America, South America). First results passed in all four regions (São Paulo first, at 04:32 UTC;
all green in the Cloud console by about 04:36). Cost: uptime checks are free up to 1 million executions per project a
month (this one makes about 54,000), per the Google Cloud Observability pricing page read on
2026-12-13. Alerting (added 2026-12-13, approved by Daksh Agarwal): policy
"ReleaseGate /health uptime check failing" fires when the check fails in more than one region
for a minute, and emails Daksh Agarwal (email notification channel "ReleaseGate alerts (Daksh)").
Alerting is free until 2027-09-01; after that it would be $0.35 a month for this policy's one
metric reference.
Side effect: the checks are project requests, so during a harness session they add the
`/health` route's lines to the system's per-session code coverage.

