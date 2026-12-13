# Endpoint registry row (spec v2, "Register your services")

**Status: DRAFT (Claude, 2026-12-10).** A team member confirms the limits and the specification
link, then pastes the row into the course's endpoint registry spreadsheet (human task: nobody edits
the spreadsheet from this repo). `tests/unit/test_registry_notes.py` keeps the numbers quoted from
the code in line with it.

| Field | What to enter |
|---|---|
| System base URL | `http://136.116.160.182:8080` |
| Tester base URL | `http://136.116.160.182:8081` |
| Intra-pod specification URL | **[TO FILL]** the pod's shared specification (project API, preparation, resets, cleanup, acceptance criteria); the same link as Team 2's row |
| Access / run notes | the text below |

Both URLs have no `/test` suffix, query, fragment or credentials, and differ by port, as the spec
requires.

## Access / run notes (paste as is)

> No authentication. Maximum times: tester setup 150 s, tester run 300 s, system setup 30 s. Tester
> times include target preparation, project calls and coverage retrieval. A tester run resets the
> target's data at its start and end; one run per target at a time (a concurrent run against the
> same target gets 409). System setup resets all data and the test clock; the optional `setup.now`
> (RFC 3339) sets the clock. Our system's `/test/report` gives the lines of `app/` the session's project
> requests ran since its setup (runtime measurement; reading the report doesn't change it; a later
> session's setup doesn't wipe it, though overlapping sessions share data and count each other's
> requests, so run one suite at a time against our system). AC-10 needs a restart, so it runs outside a single
> session (README, "AC-10 across teams").

## How the limits were chosen

| Call | What it does | Measured | Bound in the code | Limit |
|---|---|---|---|---|
| System setup | Reset all data and the clock; set `setup.now` if given | 0.08 s in-process; about 0.05 s round trip to the VM | none needed | 30 s |
| Tester setup | The target's `POST /test/setup`, then one `GET /test` (model coverage only for our own system) | one round trip each; 16.2 s when Team 2's Cloud Run service was waking from idle (2026-12-11) | each call times out after 60 s, so about 120 s at worst when the target answers | 150 s |
| Tester run | 114 planned tests, 148 HTTP calls, then the target's `GET /test/report` | 2.2 s in-process; 7 s for both live runs on our VM together (2026-11-18); 13 s against Team 2's Cloud Run (2026-12-06) | each call times out after 60 s; the suite stops at the first call that gets no answer, and the tests it didn't reach are reported (`error`, then `skip`) | 300 s |

The per-call timeout was 15 s until 2026-12-11. Team 2's service took 16.2 s to answer its first
request after idling, so tester setup against it failed with a communication error (the Phase 5
autograder's Q4, 0/8); it is now 60 s (`tester/main.py`, `tests/tester/test_target_timeout.py`).
The run limit is about 23 times the slowest run so far; a target that averages more than about
2 s per call would exceed it. Change
the limits here and in the spreadsheet together, and recheck them against the run times in each
new live or cross-team report (`started_at` and `finished_at` in the suite report).
