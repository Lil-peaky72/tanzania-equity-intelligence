# TEI completion register and duplicate-prevention checklist

**Baseline:** `main` at `b7e5b97` (2026-12-08), 499 API tests passing before this work.
**Rule:** an item is listed as complete only where the repository shows code and tests for it. Areas not yet inspected are marked **Not yet audited**, not "not started".

## 1. Duplicate-prevention checklist (verified on `main`)

Do not recreate or duplicate these. Extend them.

| Existing capability | Where it lives | Notes |
|---|---|---|
| Evidence artifact, extraction run, candidate, validation, review domain models | `apps/api/app/domains/governance/{models,evidence,validation,review}.py` | Frozen Pydantic models; maker-checker rules in `review.py` |
| Immutable analyst correction revisions | `domains/governance/revisions.py` | Separate from issuer restatements |
| Issuer restatements and as-of selection | `domains/governance/restatements.py` | Do not merge with revisions |
| Approved-observation lineage bundle | `domains/governance/valuation_lineage.py` | Re-verifies the review chain; callers must load from a trusted repository |
| Point-in-time approved selection | `domains/governance/observation_selection.py` | Fails closed on ambiguity |
| Calculation HTTP routes | `app/api/calculations.py`, `app/api/extended_calculations.py` | Service-credential protected; stateless |
| Identity / personal-workspace migration and RLS CI test | `supabase/migrations/20261208000100_*.sql`, `quality.yml` | Personal workspaces only; no issuer-report tables |
| Issuer dataset capture, 9 issuers FY2020-FY2025 | `data/reference`, `docs/data-sources/*` | `research_capture_not_approved_for_publication` |
| Issuer-report frontend demonstration | `apps/web/src/features/issuer-reports/` | Demo adapter only (`storageState: "demo-only"`) |
| Design documents | `docs/phase-3-*.md`, `docs/database/schema-design-proposal.md` | Proposals, not approved schema |

Verified absent before this work: an `IssuerReport` entity, any application-service or repository-port layer, any actor/authorisation context, and any HTTP route for the evidence workflow (`app/main.py` mounts only the two calculation routers).

## 2. Completion register

### Completed (code and tests on `main`)
- Governance domain: candidates, revisions, validation, maker-checker review, lineage, restatements, point-in-time selection (`test_governance.py`, `test_valuation_lineage.py`, `test_observation_selection.py`, `test_restatements.py`).
- Calculation engines and routes for the families listed in `docs/methodology/` (existence confirmed; independent-reference audit **not yet audited**, see below).

### Completed in this change (non-production, in-memory only)
- `IssuerReport` domain entity.
- Application layer for report registration, evidence registration (server-side hash, size, signature check, rights `unassessed`), extraction-run recording, candidate recording with server-derived provenance and identity, and a workspace read model that never exposes private storage keys.
- Repository and object-store ports, an in-memory adapter with all-or-nothing transactions, and append-only audit events with correlation IDs.
- 32 tests including role matrix, atomic rollback, server-derived values and provenance copying. Rollback, role-gate and hash-check tests were mutation-checked.

### Partially completed
- Issuer-report vertical workflow: intake to unreviewed candidates exists as application code; everything after candidates (below) does not.
- Frontend: workspace UI exists but runs on demonstration data.

### Not started (verified absent)
- Application services for correction revisions, revision-bound validation, validation-review, final decision, lineage query and approved-only selection (domain rules exist; orchestration does not).
- HTTP routes for the issuer-report workflow and the authenticated-actor dependency that must feed `ActorContext`.
- Persistence adapter, migrations and RLS for issuer/evidence/observation/review/audit tables.
- Real private object-storage adapter, malware scanning, signed access.
- Idempotency keys and optimistic-concurrency tokens.
- Typed frontend API adapter replacing `demo-adapter.ts`.
- Decision register and ERD proposal (work-programme item 3).

### Blocked by approval or external rights
- Any production migration, hosted Supabase change, secret rotation or deployment change: requires explicit approval.
- Role names in `application/issuer_reports/context.py` are provisional pending the identity and role security review.
- DSE, BoT and NBS market-data ingestion: rights and access method not yet established in this register; README states DSE rights must be cleared first.
- Evidence storage region, retention and audit retention: undecided.

### Not yet audited (no claim made either way)
- Market-data provider code (`domains/market_data/providers.py`) against source rights.
- Independent reference-calculation coverage per financial family.
- Dashboard route-by-route UX audit (placeholders, loading/empty/error states, accessibility).
- Open-source attribution document currency.

## 3. Known gaps in the new application layer

- Role set and permissions are provisional.
- Candidate concept codes are only pattern-checked; the statement taxonomy is an open decision.
- Duplicate-evidence detection is per report by SHA-256 only.
- No upload scanning; extraction runs are recorded only once finished (no running state).


## 4. Superseding status update — 8 December 2026 (PR #106)

The sections above record an earlier baseline and must not be used as the current status for the issuer-report vertical workflow. PR #106 subsequently added the authenticated HTTP workflow and production adapter implementations. The current code includes:

- `apps/api/app/api/issuer_reports.py`: authenticated report registration/workspace, evidence intake, manual extraction-run and candidate submission, revision and validation history, revision creation, validation, review decisions, and approved-observation routes.
- `apps/api/app/api/issuer_auth.py`: authenticated actor resolution and issuer-scoped role context.
- `apps/api/app/application/issuer_reports/postgres.py`: durable PostgreSQL workflow store, including report/evidence/extraction/candidate/revision/validation/review/audit persistence and transaction-scoped operations.
- `apps/api/app/application/issuer_reports/supabase_storage.py`: private evidence storage adapter with private-bucket and malware-scanner readiness checks.
- `apps/api/app/main.py`: mounts the issuer-report router and fails closed when required workflow adapters are not configured; `/ready` checks PostgreSQL, private storage, and malware scanning.
- `apps/web/src/features/issuer-reports/`: authenticated browser API workflow; the page is no longer limited to the old demonstration adapter.

Accordingly, the earlier statements that issuer-report HTTP routes, the authenticated actor dependency, the PostgreSQL adapter, private storage adapter, revision/review orchestration, and typed frontend API adapter were absent are historical and superseded.

### Still not production-ready / still outstanding

- Hosted database migrations and RLS have not been applied or approved for production.
- Vercel frontend environment variables are not configured; the FastAPI service has not been deployed/configured with its secrets and dependencies.
- The durable adapters have not passed a live `/ready` probe against operator-provided infrastructure.
- Supabase Auth users, role grants, private bucket, PostgreSQL schema, and ClamAV network service require setup and security review.
- Manual extraction is supported; automated document extraction is not implemented.
- Role names and the statement-concept taxonomy still require formal review.
- Evidence rights remain `unassessed` until reviewed; DSE market-data licensing remains a separate external gate.
- End-to-end browser testing against an isolated staging database, security testing, backup/restore rehearsal, and independent calculation-reference audits remain outstanding.

The frontend's successful Vercel build proves compilation and static generation only. It does not prove API availability, authentication, database readiness, or the end-to-end evidence-to-approved-observation workflow.

## 9. Follow-on implementation status — auth, issuer research and market intake

Implemented on the recovery branch:

- Cookie-backed Supabase Auth registration, login, recovery/reset, profile
  update, refresh and logout routes; UI controls and account routes.
- Approved-only issuer profile and raw-concept screener pages, using the
  shared HttpOnly session through a server-side API proxy.
- Same-origin cookie-authenticated market-data API proxy, rights-filtered
  history reads, and browser CSV intake with import summary and quarantine
  display.
- Same-origin cookie-authenticated issuer-report API proxy; the report
  workspace restores the shared session rather than managing access tokens
  in component state.
- Shared sidebar and dashboard links for company research and screening.

Verification: web lint, typecheck, 31 Vitest cases, production build, all 666
API tests, 8 focused market CSV tests, and 144/144 responsive/browser-mocked
workflow checks passed. The six required viewport sizes were covered.

This is not a claim of live-service readiness: Supabase email flows, staging
role enforcement, hosted market import, approved financial facts, DSE market
rights and production deployment remain unverified. No real DSE observations
were imported and `DSE_OFFICIAL` remains `unassessed`. Browser workflow tests
mock API responses and do not replace isolated staging E2E.


## 5. Superseding status update — 8 December 2026 (PR #108)

PR #108 connected the approved-observation workflow to the FCFF DCF engine and added initial independent formula benchmarks. The current code now includes:

- `apps/api/app/application/issuer_reports/valuation.py`: explicit concept-code mapping and period/currency/unit/scale validation, historical FCFF anchoring, analyst-supplied forecast growth assumptions, DCF calculation, and source/reviewer lineage snapshots.
- `POST /api/v1/issuer-reports/{report_id}/valuations/dcf`: issuer-scoped analyst/data-admin authorization, approved-only reads, transactional candidate row locks and re-read to prevent a concurrent correction from feeding a stale approval, plus append-only valuation audit events.
- PostgreSQL approved-observation selection now excludes an approval if a newer correction revision exists but has not itself been approved.
- `apps/web/src/features/issuer-reports/`: explicit concept selection and DCF assumptions form, result display, and source-hash lineage display.
- `apps/api/tests/test_approved_observation_valuation.py`: bridge validation, access-control, audit, and stale-revision tests.
- `apps/api/tests/test_independent_calculation_benchmarks.py`: independent formula benchmarks for CAPM, WACC, DCF, Gordon/multistage DDM, bond price/YTM, duration/convexity/DV01, and portfolio stress.
- The merged PR's CI run completed with **621 API tests passing**, frontend lint/tests/typecheck/production build passing, and the identity, issuer-scoped authorization/RLS, and market-data rights-gate database checks passing.

### Still outstanding / not production-ready

- Live `/ready` was tested on the deployed API preview and returned HTTP 503 with `workflow_service_configured=false`, `postgres=false`, `private_evidence_storage=false`, and `malware_scanner=false`. `/health` returned HTTP 200. This is expected until the operator configures the approved infrastructure.
- Vercel frontend and API projects have preview deployments; project environment variables and hosted Supabase/PostgreSQL/Storage/ClamAV are not configured. The frontend sign-in page currently reports missing public Supabase/API configuration.
- No hosted migrations, production RLS changes, service-role keys, or secrets were applied in this work.
- The DCF endpoint logs run ID, method version, selected candidate IDs, and input/result hashes, but does not yet persist a full valuation-run table or full snapshot record in durable storage.
- Concept codes are intentionally not inferred or standardised; formal statement-concept taxonomy review remains open.
- The DCF bridge currently supports an explicitly selected historical FCFF base with analyst-supplied annual growth rates, net debt, and diluted shares; it does not yet build ratios, derive net debt from debt/cash, or support automated extraction.
- Independent benchmarks are an initial audited set, not a complete audit of all financial families. Portfolio covariance/frontier, XIRR, capital-budgeting, FX, and further edge cases remain.
- DSE source rights, data publication rights, end-to-end staging tests, backup/restore rehearsal, security/performance/accessibility testing, and operational monitoring remain release gates.

A preview build or successful CI run proves code/build checks, not production readiness or permission to publish source data.


## 6. Superseding calculation-audit update — 8 December 2026 (PR #110)

PR #110 expanded independent formula-reference coverage. The API suite now reports **636 passing tests** (including the approved-observation bridge tests from PR #108). New synthetic benchmarks independently check:

- NPV and MIRR using period-zero discounting, financing, and reinvestment equations.
- XIRR for a dated one-year investment with a 365-day basis.
- Sample covariance/correlation and portfolio variance, volatility, and Euler risk contributions.
- Benchmark beta, Jensen alpha, and Treynor ratio.
- Trading multiples, peer median, and implied share price.
- Direct and inverse FX translation under the stated quote convention.
- Equity liquidity diagnostics including zero-trading days, Amihud illiquidity, and turnover.
- Common-size financial statements and the accounting equation.
- Earnings accrual, cash-conversion, and operating cash-flow margin.
- Descriptive statistics, Pearson correlation, and simple OLS regression.
- Credit-spread CS01, spread duration, and shocked repricing.

These are deterministic synthetic checks, not a substitute for validating source data, day-count choices, accounting policies, model suitability, or market conventions.

### Still outstanding

- Efficient-frontier/optimisation algorithms and broader portfolio constraints need independent reference tests.
- Additional multi-cash-flow bond, credit-spread, XIRR non-conventional-flow, and edge-case tests remain useful.
- This benchmark set does not yet prove every calculation family is fully audited; continue checking untested modules and alternative conventions.
- Full production workflow readiness remains blocked by missing Vercel environment variables and hosted Supabase/PostgreSQL/private-storage/ClamAV configuration. The live API `/health` is HTTP 200 while `/ready` is HTTP 503.
- Full durable valuation-run snapshot persistence, concept taxonomy approval, automated extraction, source rights, staging E2E, recovery, security, performance, accessibility, and monitoring remain open.

The earlier PR #108 audit entry remains historically accurate for its commit; this section supersedes its list of outstanding calculation families and test count.


## 7. Superseding Markowitz audit update — 8 December 2026 (PR #112)

PR #112 added four independent Markowitz reference tests in `apps/api/tests/test_markowitz_independent_benchmarks.py`:

- Global minimum-variance weights and portfolio variance checked against the closed-form two-asset solution.
- Three efficient-frontier target-return portfolios checked against independently solved weights and quadratic portfolio variances.
- Non-positive-semidefinite covariance matrices are rejected rather than silently repaired.
- Singular KKT systems and infeasible target returns when all asset means are equal are rejected.

The API suite now reports **640 passing tests**. Frontend lint, tests, TypeScript, production build, identity RLS, issuer-scoped authorization/RLS, and market-data rights-gate CI checks passed for the PR.

### Remaining audit work

- Extend the optimisation benchmarks to more assets, constraints, short-selling boundaries, singular-but-feasible edge cases, and alternative covariance inputs.
- Add more multi-cash-flow bond and XIRR non-conventional-flow cases; verify all remaining financial calculation families and conventions.
- Production workflow readiness remains separate: Vercel deployments are READY, but both projects have no environment variables; live API `/health` is HTTP 200 and `/ready` is HTTP 503 until approved infrastructure is configured.
- Full valuation-run snapshot persistence, concept taxonomy approval, automated extraction, source rights, staging E2E, recovery, security, performance, accessibility, and monitoring remain open.

This section supersedes the earlier PR #110 note that efficient-frontier reference tests were outstanding.


## 8. Superseding live-infrastructure update — 8 December 2026

A read-only check of the dedicated Supabase project `Tanzania Equity Intelligence` (project ref `arsxsdlljazdoxggpkgj`) confirmed that the hosted database is active and has **13 recorded migrations applied**. The migration history includes the core TEI schema, identity/personal workspaces, issuer workflow governance, maker-checker review, workflow hardening, market-data ingestion/expansion, evidence retention, and private evidence-storage setup.

Read-only table inspection confirmed RLS is enabled on the public issuer/evidence/observation/review/audit tables. The private Storage bucket `tei-evidence-private` exists with `public = false`. The issuer workflow tables currently have zero rows; there are no registered issuer reports, candidates, review decisions, or role assignments. The DSE market-data source registry contains its existing source record.

### Vercel production configuration now present

The frontend production project has the public TEI Supabase URL, publishable key, and stable API origin configured. The API production project has the Supabase URL, publishable key, private evidence bucket name, and exact TEI web origin allow-list configured. These variables are scoped to **production only**; preview and development environments were deliberately left unconnected to the production Supabase project.

The latest frontend and API production deployments after these settings are both `READY`. The issuer-report page now renders the real Supabase sign-in form rather than the missing-public-configuration state.

### Remaining API readiness blockers

The production API was retested after redeployment:

- `GET /health`: HTTP 200.
- `GET /ready`: HTTP 503 with `workflow_service_configured=false`, `postgres=false`, `private_evidence_storage=false`, and `malware_scanner=false`.

The following server-only configuration is still missing and must be entered securely in Vercel by the project owner/operator:

- `TEI_DATABASE_URL`: Supabase PostgreSQL connection string including the database password (use the appropriate pooler/connection mode for Vercel).
- `SUPABASE_SERVICE_ROLE_KEY`: Supabase service-role/secret key for server-side role lookup and private Storage operations; never expose it with a `NEXT_PUBLIC_` prefix.
- `TEI_CLAMD_HOST`: a reachable private malware-scanner service endpoint. The private bucket exists, but the scanner service is not deployed/configured.
- `TEI_API_SHARED_SECRET`: the sensitive placeholder exists in both Vercel projects but is empty. A strong identical value must be configured in the API and the frontend server-side proxy project.

No service-role key, database password, or shared API secret was retrieved or changed in this work. No production database rows or hosted schema were changed. The production API remains intentionally fail-closed until these dependencies are ready.

### Remaining identity and persistence work

- Create/confirm the Supabase Auth account(s) and grant issuer-scoped analyst/reviewer roles only after the identity/role model is approved.
- Add issuer master records and then perform the full authenticated evidence-to-approved-observation staging test.
- The `tei_valuation_runs` table does not yet exist; valuation outputs are currently fingerprinted in the workflow audit log, not stored as full durable valuation-run snapshots.
- Automated extraction, statement-concept taxonomy approval, source-rights review, DSE historical data permission, security testing, backup/restore rehearsal, performance/accessibility, monitoring, and incident procedures remain outstanding.

This section supersedes earlier statements in Sections 4–7 that the hosted migrations, RLS, or private bucket had not been applied. Those statements were accurate at their respective earlier checks but are no longer current.


## 10. Reproducible Academic Research calculation snapshots — 8 December 2026 (PR #138)

The TEI Supabase project now has an additive `public.research_calculation_runs` table for immutable completed-run snapshots.

### Database implementation applied and verified

- Applied migration `20261208154431_tei_reproducible_research_calculation_runs` to the existing TEI Supabase project.
- Applied migrations `20261208154456_tei_index_research_calculation_run_owner_fk` and `20261208154652_tei_optimize_research_calculation_run_history_index`; the final history index covers project, owner, and descending creation time.
- Verified 15 columns, RLS enabled, two owner-scoped policies, one immutable-mutation trigger, three final indexes (primary key, idempotency uniqueness, and project/owner/history), authenticated SELECT/INSERT grants, and no anonymous grants.
- The table records project/owner, calculation key, method version, engine version, inputs, assumptions, result, source references, metadata, SHA-256 fingerprints, idempotency key, and timestamp.
- No existing rows were changed or deleted. No issuer-governance or market-data access policy was modified.

### Application implementation in PR #138

- Adds authenticated GET/POST routes for calculation-run history.
- Adds server-side payload validation and canonical JSON SHA-256 fingerprints.
- Adds a save-snapshot action and recent immutable-run history to the Academic Research Lab.
- Uses the signed-in user's JWT and existing RLS; no service-role key is used.
- Adds focused validation tests and implementation documentation.

### Limitations / next work

- PR #138 is merged into `main` at `837e9f7`; application code is present.
- CI and Vercel status may vary independently of repository build status.
- Full historical replay is not implemented. Snapshots preserve method/engine labels and exact payloads, but replay requires a retained implementation version and source dataset.
- Add a version registry and deterministic replay verifier; report unavailable versions or source data as non-replayable rather than silently substituting current logic.
- PR #139 remains open and provides the initial version-pinned replay implementation for limited academic calculations.

## 11. Shared application navigation and dashboard — 14 December 2026

- Added a route-aware shared TEI application shell with active navigation, mobile drawer, search panel and an authenticated-workspace entry.
- Removed the dashboard's duplicate shell and replaced placeholder dashboard metric values with repository-verified captured issuer/data/migration counts.
- Suppressed route-local duplicate sidebar/topbar shells for the equity and financial workspaces while preserving their working model panels.
- Verified Next.js lint, typecheck, 31 Vitest tests, production build and 666 API tests.

## 12. Portfolio efficient-frontier API and workspace — 14 December 2026

- Added `POST /api/v1/calculations/portfolio/efficient-frontier`, reusing the
  existing aligned-return covariance analysis and Markowitz optimizer.
  Arithmetic sample means are used as explicit period-return expectations;
  unsupported or infeasible targets and invalid covariance systems fail
  through the existing calculation validation.
- Added a typed same-origin proxy allowlist entry and a portfolio workspace
  form for aligned returns, asset identifiers, and target returns. The
  responsive result table shows target/achieved return, volatility, and
  allocations; unconstrained short-selling/leverage and the no-market-data
  assumption are disclosed.
- Tests: API suite **669 passed**; web lint, typecheck, and **31 Vitest tests**
  passed; production build passed; Playwright **150/150 passed** across the
  six supported viewports, including the mocked frontier submission/render.
- Limitation: no live staging API, persistent portfolio workspace, or saved
  frontier snapshot was exercised. The browser test mocks the API; no market
  data or production configuration was changed.

## 13. Issuer report index method mismatch — 14 December 2026

- Traced the issuer-report workspace's `405 Method Not Allowed` to its index
  request: the frontend loads reports using `GET /api/v1/issuer-reports`,
  while the API previously registered only the report-creation `POST` route.
- Added the authenticated GET endpoint, reusing the existing service and its
  global/issuer-role visibility filter. Added the list operation to the
  workflow-store protocol and retained POST registration unchanged.
- Verification: the API regression verifies POST creation and GET listing
  returns only the actor-visible issuer; all **670 API tests** pass. Web
  lint/typecheck and 31 Vitest tests pass, production build passes, and
  Playwright passes **150/150**, including a browser assertion for the GET
  method across six viewport sizes.
- The browser uses mocked API responses; live Supabase auth, roles, hosted
  persistence and deployment were not exercised in this check.

## 14. Company research loading and durable valuation snapshots — 14 December 2026

- Removed the fixed 250-report cap from the PostgreSQL issuer listing query.
- The company screener now limits concurrent approved-observation requests,
  keeps results from reports that succeed if another report fails, and shows
  the affected issuer and API error details.
- Approved-observation DCF runs now persist canonical input/result snapshots,
  model version, selected source lineage, actor and timestamps in the
  append-only `tei_valuation_runs` table, atomically with the audit event.
- Added issuer-scoped `GET /{report_id}/valuations` history and a workspace
  view for saved runs, fingerprints and source lineage.
- Added migration `20261214000100_tei_valuation_run_snapshots.sql` with
  issuer-scoped RLS reads and immutable history.
- Verification: **673 API tests passed**; web lint, typecheck, 31 Vitest
  cases, production build, and all **150 Playwright checks** passed across six
  viewport sizes, including the partial-failure screener and saved-history
  workspace flows.
- The new migration has not been applied to the hosted database, and the API
  code has not been deployed. Live readiness, role assignments, automated
  extraction, data rights, staging E2E, recovery and operational release gates
  remain subject to operator configuration and review.
