# Cross-team run: our tester against Team 2's system, 2026-12-13 (Phase 6)

**Tester:** `http://136.116.160.182:8081`, commit `cdf86de16366e5bc32e613d8997dd12f47b266c9` (`/health` on our system reported it)
**Target:** `https://cra-phase3-api-456725640364.us-central1.run.app` (Team 2's system)
**Session:** `f783d5d0-1f4d-40b1-a914-9c752063af09`, suite 2026-12-14T00:44:13Z to 00:44:26Z (UTC)
**Result:** 114/114 passed (all required: AC-01..AC-09 and the contract; 0 failed, 0 errors, 0 skipped).

Run after Team 2's suite against our system (their session f3c24266-877b-43fe-aa6a-b3fbee64a34e).
The run reset Team 2's data.

## Harness behavior

| Step | Status | Expected |
|---|---|---|
| `POST /test/setup {"target_url"}` | 201 `{"session_id"}` | 201 |
| `GET /test/report` before the run | 409 `{"message", "source": "tester"}` | 409 |
| `POST /test/run` | 200, suite report | 200 |
| `GET /test/report`, twice | 200, both identical to the run response | 200, same body |
| `GET /test/report?session_id=no-such-session-phase6` | 404 `{"message", "source": "tester"}` | 404 |

Every result has `test_id` and `outcome` (0 missing).

## Coverage (as reported)

- **Code:** 333/964 statements, from Team 2's system `/test/report` (their basis is in `run.json`).
- **Component:** 14/14 contract operations.
- **System:** 9/10 acceptance criteria (AC-10 needs a restart, run separately with the two-step snapshot/verify).

## Files

In `2026-12-13-cross-team-ours-to-team2-phase6/`: `run.json` (the `POST /test/run` body),
`report.json` (the `GET /test/report` body), and the raw capture of every step with time, URL
and status (`1-setup.json` … `6-report-unknown-session.json`, `summary.json`).
