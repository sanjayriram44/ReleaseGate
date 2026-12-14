# Cross-team run: Team 2's suite against our system, 2026-12-13 (Phase 6)

**Commit:** `cdf86de16366e5bc32e613d8997dd12f47b266c9` (`/health` reported it before and after the run, per Team 2)
**Target:** `http://136.116.160.182:8080`
**Runner:** Team 2's 395-case suite (revision not stated by Team 2), session
`f3c24266-877b-43fe-aa6a-b3fbee64a34e`, 2026-12-14 about 00:28:41–00:29:14 UTC (our api log:
the only `/test/setup` and test requests after the deploy).
**Result:** 394/395 passed (1 failed, 0 errors, 0 skipped)

Source: Team 2's written results, sent to Daksh Agarwal by message on 2026-12-13 (EST). Team 2
also recorded our AC-10 evidence (`2026-12-13-deploy-full.md` and CI on `cdf86de`) in their
report.

## The failure

| Test | What happened | Contract | Owner |
|---|---|---|---|
| `test_ac08_blank_or_null_required_string_is_missing[null]` | `"severity": null` was listed in `missing_fields` by both systems; Team 2's test also expected the `severity` key to stay in `data`, and ours leaves it out. | PUT report-data: "A null value counts as not supplied"; `data` "holds only the stage's supplied fields"; `ReportData.severity` is a non-null string (P5-Q6) | Team 2's test. Team 2 agreed (2026-12-13), changed the assertion to accept the absent key, and deployed the matching change to their report generator |

After that fix Team 2's suite passed 395/395 against a local copy of `cdf86de`. That run was not
against our live system.

## Earlier attempt

Session `041d8c0d-0752-4bf6-a6ff-8ce41d5522a4`: 393 passed, 1 failed (the same null case),
1 error. The error was an XML upload that got the expected 400, then a connection refusal while
checking the component list: our `cdf86de` deploy restarted the containers at 00:27:31–00:27:38
UTC during that run (`2026-12-14-deploy.md`). The case passed in the run above.

## Coverage

As measured by Team 2's suite; not sent to us.
