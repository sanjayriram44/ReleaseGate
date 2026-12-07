# Cross-team rerun: our tester against Team 2's system, 2026-12-06 (for the Phase 4 regrade)

**Tester:** `http://136.116.160.182:8081`, commit `2106a7692d8e2c3956b2f58b6af1796ba5250858` (tag `phase5`; `/health` on our system reported it)
**Target:** `https://cra-phase3-api-456725640364.us-central1.run.app` (Team 2's system)
**Session:** `0d321b19-69af-4a27-a577-a89f03f9c7dc`, suite 2026-12-07T01:32:44Z to 01:32:57Z (UTC)
**Result:** 89/89 passed (in scope: every required check, AC-01..AC-09 and the contract; 0 failed, 0 errors, 0 skipped). Informational: 22/22 passed. 111 results in all.

Run in the window agreed with Team 2, after their tester's run against our system. The run reset
Team 2's data.

## Harness behavior (the points course staff raised on Phase 4)

| Step | Status | Expected |
|---|---|---|
| `POST /test/setup {"target_url"}` | 201 `{"session_id"}` | 201 |
| `GET /test/report` before the run | 409 `{"message", "source": "tester"}` | 409 |
| `POST /test/run` | 200, suite report | 200 |
| `GET /test/report`, twice | 200, both identical to the run response | 200, same body |
| `GET /test/report?session_id=no-such-session-regrade` | 404 `{"message", "source": "tester"}` | 404 |

Every result has `test_id` and `outcome` (0 missing).

## Coverage (as reported)

- **Code:** 331/964 statements, from Team 2's system `/test/report` (their basis and provenance are in `run.json`).
- **Component:** 14/14 contract operations.
- **System:** 9/10 acceptance criteria (AC-10 needs a restart, run separately with the two-step snapshot/verify).

## Files

In `2026-12-06-cross-team-ours-to-team2-rerun/`: `run.json` (the `POST /test/run` body),
`report.json` (the `GET /test/report` body), and the raw capture of every step with time, URL
and status (`1-setup.json` … `6-report-unknown-session.json`, `summary.json`).
