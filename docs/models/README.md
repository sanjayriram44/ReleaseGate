# ReleaseGate system models (Phase 6)

**Release:** `28c0281` (tag `phase6`, deployed 2026-12-12). **Contract:** `docs/openapi.yaml` 1.1.0.
**Drawn:** 2026-12-13, from the code at that release. These replace the Phase 2 diagrams (§2.1,
§3.1, §7.1 of `docs/phase2_report.pdf`), which still show a timer service, deadline alerts, the
`Waiting`/`Late` states and routes that the contract doesn't have (`docs/spec-updates-phase6.md`
C and E).

GitHub renders each diagram below. Readable exports of each one (SVG, and PNG at 2× or more)
are in `exports/`, rendered from these sources with Mermaid 11 (default theme, plain SVG text
labels). To change a diagram, change it here and export it again.

| # | Model | Kind | Checked against |
|---|---|---|---|
| 1 | Architecture | Components and data flow | `app/main.py`, `app/routers/`, `app/services/`, `tester/` |
| 2 | Deployment topology | Deployment | `docker-compose.yml`, `deploy/gcp.sh`, `deploy/releasegate-backup.cron`, `.github/workflows/ci.yml` |
| 3 | Component dependencies | Module and library dependencies | imports in `app/`, `pyproject.toml`, `uv.lock` |
| 4 | Information model | Data (entity–relationship) | `app/db.py` schema and triggers; `docs/openapi.yaml` schemas |
| 5 | SBOM upload | Behavior (activity) | `app/routers/sbom.py`, `app/services/sbom_validation.py`, `app/services/sbom.py` |
| 6 | CVE query | Behavior (activity) | `app/routers/vulnerabilities.py`, `app/services/matching.py` |
| 7 | Deadline status | Behavior (state machine) | `app/services/deadlines.py`, `app/services/incidents.py` |
| 8 | Report data and generation | Behavior (activity) | `app/routers/reports.py`, `app/services/reports.py` |
| 9 | Incident and report workflow | Behavior (sequence) | `app/routers/incidents.py`, `app/routers/reports.py` |

**Previous version:** the Phase 5 figures, as delivered in Phase 5, are in `phase5/`
(architecture §7.1, information schema §3.2, behavior model §3.2). These Phase 6 models carry
the same content, checked again against the code, with the Phase 6 changes: a missing
`Content-Type` on an SBOM upload is 400; the stage field lists are agreed (contract 1.1.0); the
system's `/test/report` measures code coverage per session; an uptime check watches `/health`.

The interface model is the contract itself, `docs/openapi.yaml` (20 operations), with the pod's
decisions in `docs/decisions.md`.

## 1. Architecture

<!-- export: 01-architecture -->
```mermaid
flowchart LR
  subgraph Clients
    ENG["Engineer / CI pipeline"]
    CMP["Compliance staff"]
    T2["Team 2 tester /<br/>course autograder"]
  end

  subgraph API["ReleaseGate system: FastAPI service (app/), port 8080"]
    MW["Middleware: request log (JSON lines),<br/>slash collapsing, harness-not-measured"]
    subgraph Routers["Routers (app/routers/)"]
      R1["releases.py<br/>sbom.py"]
      R2["vulnerabilities.py"]
      R3["incidents.py<br/>reports.py"]
      R4["audit.py<br/>health.py"]
      R5["test_support.py, harness.py (/test),<br/>line_coverage.py (per-session code coverage)<br/>mounted only when test endpoints are enabled"]
    end
    subgraph Services["Services (app/services/)"]
      S1["releases, sbom,<br/>sbom_validation"]
      S2["matching,<br/>vulnerability_source"]
      S3["incidents, deadlines,<br/>reports, report_store"]
      S4["audit (INSERT only)"]
    end
    CLK["Clock (app/clock.py):<br/>real time or test-set"]
    DB[("SQLite (app/db.py)<br/>WAL, append-only audit triggers")]
  end

  subgraph TST["ReleaseGate tester (tester/), port 8081"]
    SUITE["suite: AC-01..AC-09 checks<br/>+ spec v2 /test harness"]
  end

  ENG -- "releases, SBOMs, CVE queries" --> MW
  CMP -- "incidents, submissions, report data, reports, audit log" --> MW
  T2 -- "/test/setup, /test/report, project API" --> MW
  MW --> Routers
  R1 --> S1
  R2 --> S2
  R3 --> S3
  R4 --> DB
  R5 --> DB
  R5 --> CLK
  S1 --> S4
  S3 --> S4
  S1 & S2 & S3 & S4 --> DB
  S1 & S2 & S3 & S4 --> CLK
  SUITE -- "HTTP: any system URL<br/>(ours or Team 2's)" --> MW
```

Outside the system, handled by a person and never by ReleaseGate: compliance staff submit each
generated report to ENISA or the CSIRT by hand, and give SBOM data to the market surveillance
authority and to importers when asked. There is no timer service, no alerting and no outbound call: deadlines and reports are computed
when they are read, from stored timestamps and the clock. The vulnerability source is the
fixture records loaded through `PUT /api/v1/test/vulnerability-source`.

## 2. Deployment topology

<!-- export: 02-deployment -->
```mermaid
flowchart LR
  subgraph DEVS["Team 6"]
    DEV["Developer laptop<br/>deploy/gcp.sh update, full, rollback"]
    GH["GitHub repository<br/>sanjayriram44/ReleaseGate<br/>main, tags phase3..phase6"]
    CI["GitHub Actions CI<br/>lint, types, unit, acceptance, tester,<br/>coverage, docker build,<br/>container smoke with a restart"]
  end

  subgraph GCP["Google Cloud project, us-central1"]
    subgraph VM["Compute Engine VM releasegate"]
      HOST["Host: e2-medium, Debian 12,<br/>static IP 136.116.160.182,<br/>/opt/releasegate checkout, Docker Compose"]
      CRON["cron 03:30 UTC<br/>deploy/backup.sh"]
      API["container api<br/>python:3.12-slim, uvicorn<br/>port 8080, test endpoints on"]
      TES["container tester<br/>python:3.12-slim, uvicorn<br/>port 8081"]
      VOL[("named volume releasegate-data<br/>/data/releasegate.db")]
      BK[("/opt/releasegate/backups<br/>newest 7 copies")]
    end
    UP["Cloud Monitoring uptime check<br/>GET /health every 5 min, 4 regions,<br/>email alert policy"]
  end

  T2["Team 2 on Cloud Run<br/>system and tester"]
  GRD["Course autograder"]

  DEV -- "git push" --> GH
  GH -- "every push" --> CI
  DEV -- "gcloud compute ssh" --> HOST
  HOST -- "git fetch, checkout commit" --> GH
  HOST -- "docker compose up --build" --> API
  HOST -- "docker compose up --build" --> TES
  API --- VOL
  CRON -- "exec api: python -m app.backup" --> API
  API -- "online SQLite backup" --> BK
  TES -- "HTTP via public IP" --> API
  TES -- "HTTP" --> T2
  T2 -- "HTTP" --> API
  GRD -- "/test on 8080" --> API
  GRD -- "/test on 8081" --> TES
  UP -- "HTTP" --> API
```

Firewall: TCP 8080 and 8081 open to the internet (evaluation deployment, synthetic data only),
SSH through `gcloud`. `ENABLE_TEST_ENDPOINTS=true` on this VM only.

## 3. Component dependencies

<!-- export: 03-dependencies -->
```mermaid
flowchart TB
  UVI["Uvicorn 0.54.0 (ASGI server)"]

  subgraph APP["app/ (system)"]
    MAIN["main.py: create_app"]
    ROUT["routers/*"]
    HAR["harness.py, line_coverage.py<br/>(/test, only when test endpoints are on)"]
    subgraph SVC["services/"]
      REL["releases"]
      SB["sbom, sbom_validation"]
      MAT["matching, vulnerability_source"]
      INC["incidents, deadlines"]
      REP["reports, report_store"]
      AUD["audit (INSERT only)"]
    end
    CORE["clock, db, models, errors, deps, config"]
  end

  subgraph TST["tester/"]
    TMAIN["asgi, harness, suite, plan"]
    TCHK["checks, phase4, phase5, coverage, model, ac10<br/>+ fixtures/*.json"]
  end

  subgraph LIB["Libraries (versions from uv.lock), Python 3.12"]
    FA["FastAPI 0.143.2, Starlette 1.8.0"]
    PY["Pydantic 2.14.1"]
    CDX["cyclonedx-python-lib 11.12.0,<br/>jsonschema 4.26.0"]
    HX["httpx 0.28.1"]
    SQ["sqlite3 (standard library)"]
  end

  UVI --> MAIN
  UVI --> TMAIN
  MAIN --> ROUT
  MAIN --> HAR
  ROUT --> SVC
  SB --> REL
  MAT --> REL
  REL --> AUD
  SB --> AUD
  INC --> AUD
  REP --> AUD
  SVC --> CORE
  HAR -- "session limits" --> TMAIN
  TMAIN --> TCHK
  ROUT --> FA
  TMAIN --> FA
  CORE --> PY
  CORE --> SQ
  SB --> CDX
  TCHK --> HX
  TCHK -. "HTTP only, to any system URL" .-> ROUT
```

`app/harness.py` imports the session store limits from `tester/harness.py` (shared spec v2
code); nothing in `app/` calls the tester over HTTP.

## 4. Information model

<!-- export: 04-information -->
```mermaid
erDiagram
  RELEASE ||--o{ COMPONENT : "has (latest valid SBOM only)"
  INCIDENT ||--o{ SUBMISSION : "has at most one per stage"
  INCIDENT ||--o{ REPORT_DATA : "has at most one per stage"
  VULNERABILITY_RECORD ||--o{ VULNERABILITY_PURL : "affects"
  COMPONENT }o..o{ VULNERABILITY_PURL : "matched by purl (on read)"

  RELEASE {
    text release_id PK
    text product "unique with version"
    text version
    text support_end_date "YYYY-MM-DD"
    text created_at
    text sbom_stored_at "nullable"
  }
  COMPONENT {
    int id PK
    text release_id FK
    int position
    text name
    text version
    text purl "nullable"
  }
  INCIDENT {
    text incident_id PK
    text cve_id "nullable"
    text awareness_at "UTC, human-supplied"
    text created_by
    text classification "mandatory or voluntary"
    text rationale
    text fix_available_at "nullable"
    text created_at
  }
  SUBMISSION {
    text incident_id PK,FK
    text stage PK "early_warning, vulnerability_notification, final_report"
    text submitted_at
    text recorded_by
    text recorded_at
  }
  REPORT_DATA {
    text incident_id PK,FK
    text stage PK
    text data "JSON object, stored as sent"
    text updated_by
    text updated_at
  }
  VULNERABILITY_RECORD {
    text cve_id PK
  }
  VULNERABILITY_PURL {
    text cve_id PK,FK
    text purl PK
  }
  VULNERABILITY_SOURCE_STATE {
    int id PK "always 1"
    text mode "available or unreachable"
  }
  AUDIT_LOG {
    int seq PK
    text event_id "unique"
    text timestamp "clock time"
    text user_id "X-User-Id"
    text action
    text entity_type "release or incident"
    text entity_id
    text details "JSON"
  }
```

Derived on every read, never stored: a release's support status (supported ⇔ the clock's date ≤
`support_end_date`); each deadline's `deadline_at` and status; each stage report's `data` and
`missing_fields`; the CVE query's affected releases. `AUDIT_LOG` has no foreign keys and is
append-only: triggers reject UPDATE, DELETE and a colliding INSERT; the only writer is
`app/services/audit.py`, in the same transaction as the change it records.
Actions: `RELEASE_REGISTERED`, `SBOM_STORED`, `SBOM_REPLACED` (entity `release`);
`INCIDENT_CREATED`, `FIX_AVAILABLE_RECORDED`, `SUBMISSION_RECORDED`, `REPORT_DATA_STORED` (entity
`incident`). Reads and the test endpoints write none.

## 5. Behavior: SBOM upload (`PUT /api/v1/releases/{releaseId}/sbom`)

<!-- export: 05-sbom-upload -->
```mermaid
flowchart TD
  A["PUT .../sbom"] --> U{"X-User-Id present?"}
  U -- no --> E0["400 INVALID_REQUEST<br/>missing X-User-Id"]
  U -- yes --> R{"release exists?"}
  R -- no --> E1["404 RELEASE_NOT_FOUND"]
  R -- yes --> M{"Content-Type is application/json<br/>or application/vnd.cyclonedx+json?"}
  M -- "no, or missing" --> E2["400 INVALID_REQUEST:<br/>Content-Type must be application/json"]
  M -- yes --> J{"UTF-8 JSON object?"}
  J -- no --> E3["400 INVALID_JSON"]
  J -- yes --> S{"valid CycloneDX 1.4-1.6 schema,<br/>no repeated entries,<br/>nesting within the limit?"}
  S -- no --> E4["400 INVALID_SBOM with the reason<br/>(the field, or which entries repeat)"]
  S -- yes --> V{"every component,<br/>at any depth, has a version?"}
  V -- no --> E5["400 INVALID_SBOM naming the path,<br/>e.g. components[3].components[0]"]
  V -- yes --> F["flatten nested components"]
  F --> T["one transaction: replace the release's components,<br/>set sbom_stored_at, audit SBOM_STORED or SBOM_REPLACED"]
  T --> OK["200 with the component count"]
  E0 & E1 & E2 & E3 & E4 & E5 --> N["nothing stored, no audit entry"]
```

## 6. Behavior: CVE query (`GET /api/v1/vulnerabilities/{cveId}/affected-releases`)

<!-- export: 06-cve-query -->
```mermaid
flowchart TD
  A["GET .../affected-releases"] --> F{"CVE ID matches<br/>^CVE-[0-9]{4}-[0-9]+$ ?"}
  F -- no --> E1["400 INVALID_REQUEST"]
  F -- yes --> R{"vulnerability source<br/>reachable?"}
  R -- no --> E2["503 VULNERABILITY_SOURCE_UNREACHABLE"]
  R -- yes --> K{"CVE known<br/>to the source?"}
  K -- no --> E3["404 CVE_UNKNOWN"]
  K -- yes --> M["match: component purl = affected purl,<br/>qualifiers and subpath removed;<br/>a component without a purl never matches"]
  M --> G["group matched releases by support status<br/>at the clock's current time"]
  G --> OK["200 { supported, unsupported }<br/>empty arrays = known CVE, no match"]
```

A failure is never an empty result. The query is read-only: no write, no audit entry.

## 7. Behavior: deadline status (computed on read)

<!-- export: 07-deadline-status -->
```mermaid
stateDiagram-v2
  [*] --> not_applicable : voluntary incident, or final report<br/>with no fix_available_at
  [*] --> pending : mandatory, no submission,<br/>clock at or before deadline_at
  [*] --> overdue : no submission,<br/>clock after deadline_at
  not_applicable --> pending : PATCH fix_available_at<br/>(final report only)
  not_applicable --> overdue : PATCH fix_available_at,<br/>fix + 14 days already past
  pending --> met : submission with<br/>submitted_at at or before deadline_at
  pending --> overdue : clock after deadline_at<br/>(from one second later)
  overdue --> overdue : late submission<br/>(submitted_at kept)
  met --> [*]
  overdue --> [*]
```

`deadline_at`: early warning = `awareness_at` + 24 h; vulnerability notification =
`awareness_at` + 72 h; final report = `fix_available_at` + 14 days. No state is stored: every
`GET /api/v1/incidents/{incidentId}` evaluates these rules against the clock, so a restart can't
lose or change a deadline. `met` and an `overdue` with a submission are final; an `overdue` with
no submission becomes nothing else until a submission is recorded (it then stays `overdue`).

Error exits: a second submission for a stage is 409 `SUBMISSION_EXISTS`; a submission for a
`not_applicable` stage is 400; `submitted_at` or `fix_available_at` earlier than `awareness_at`
is 400; an unknown incident is 404.

## 8. Behavior: report data and generation

<!-- export: 08-report-data -->
```mermaid
flowchart TD
  P["PUT /incidents/{id}/report-data/{stage}"] --> PU{"X-User-Id present?"}
  PU -- no --> PE0["400 INVALID_REQUEST"]
  PU -- yes --> PI{"incident exists?"}
  PI -- no --> PE1["404 INCIDENT_NOT_FOUND"]
  PI -- yes --> PS{"stage is early_warning,<br/>vulnerability_notification<br/>or final_report?"}
  PS -- no --> PE2["400 unknown stage"]
  PS -- yes --> PC{"JSON Content-Type<br/>and a JSON object?"}
  PC -- no --> PE3["400 INVALID_REQUEST"]
  PC -- yes --> PF{"every field belongs to this stage<br/>and has the right type?"}
  PF -- no --> PE4["400 naming the field"]
  PF -- yes --> PT["one transaction: replace the stage's data<br/>(stored exactly as sent) + audit REPORT_DATA_STORED"]
  PT --> POK["200 with the generated report"]

  G["GET /incidents/{id}/reports/{stage}"] --> GI{"incident exists?"}
  GI -- no --> GE1["404 INCIDENT_NOT_FOUND"]
  GI -- yes --> GS{"stage valid?"}
  GS -- no --> GE2["400 unknown stage"]
  GS -- yes --> GB["build on read: data = the stage's supplied fields;<br/>missing_fields = required fields absent, null,<br/>blank or an empty array; generated_at = clock now"]
  GB --> GOK["200, nothing stored, nothing audited"]
```

Fields per stage come from one table (`app/services/reports.py` `STAGE_FIELDS`, CRA Art. 14(2),
agreed with Team 2; `ReportData` `x-fields-by-stage` in contract 1.1.0): early warning
`member_states`; vulnerability notification `product_information`, `exploit_nature`,
`vulnerability_nature`, `corrective_measures_taken`, `user_mitigations` (optional
`sensitivity`); final report `vulnerability_description`, `severity`, `impact`,
`corrective_measure_details` (optional `malicious_actor_information`).

## 9. Behavior: incident and report workflow

<!-- export: 09-incident-report-sequence -->
```mermaid
sequenceDiagram
  autonumber
  actor C as Compliance staff
  participant API as ReleaseGate API
  participant DB as SQLite
  C->>API: POST /api/v1/incidents (awareness_at, classification, rationale, cve_id)
  API->>DB: insert incident + audit INCIDENT_CREATED (one transaction)
  API-->>C: 201 incident with 3 deadlines (computed)
  C->>API: PUT /incidents/{id}/report-data/early_warning {member_states}
  API->>API: validate against the stage-field table
  API->>DB: replace stage data + audit REPORT_DATA_STORED
  API-->>C: 200 generated report (data, missing_fields)
  C->>API: GET /incidents/{id}/reports/vulnerability_notification
  API->>DB: read stored stage data (no write, no audit)
  API-->>C: 200 report, missing_fields lists every empty required field
  Note over C: A person submits the report to the authority outside ReleaseGate
  C->>API: POST /incidents/{id}/submissions {stage, submitted_at}
  API->>DB: insert submission + audit SUBMISSION_RECORDED (409 if the stage has one)
  API-->>C: 201 incident, that stage now met or overdue
  C->>API: PATCH /incidents/{id} {fix_available_at}
  API->>DB: update incident + audit FIX_AVAILABLE_RECORDED
  API-->>C: 200 incident, final report deadline = fix + 14 days
  C->>API: GET /api/v1/audit-logs
  API-->>C: 200 every change in order, with user and time
```
