## TEI master completion plan

**Audit date:** 2026-12-14
**Baseline:** `main` at `837e9f7`
**Working branch:** `feat/master-recovery-and-nav`
**Evidence boundary:** Repository inspection, open-PR inspection, completion/roadmap documents, CI scripts, application modules and migration inventory. No production database, secrets, deployment or production data were changed.

## 1. Repository and Git state

- The authoritative repository is public and has a clean `main` baseline.
- A feature branch was created locally for this work: `feat/master-recovery-and-nav`.
- PR #138 is merged and implemented immutable academic calculation snapshots.
- PR #139 is open and implements version-pinned deterministic replay for the three registered academic calculations.
- Open work also includes issuer report extraction PRs (#121-125), academic publication/governance, company research, and market-data integration. These remain separate until reviewed and merged.

## 2. Architecture observed

- `apps/web`: Next.js 16, React 19, TypeScript.
- `apps/api`: FastAPI and framework-independent financial/governance domains.
- `packages/contracts`: shared TypeScript contracts.
- `supabase/migrations`: identity, issuer governance, market-data and evidence migrations.
- `apps/api/tests`: calculation, governance, HTTP, market-data and workflow tests.
- `apps/web/src/features`: route-specific workspaces with partially duplicated navigation and page shells.

## 3. Completion matrix

| Feature | Existing implementation | Missing / blocked work | Acceptance criteria | Test evidence | Dependencies | Status |
|---|---|---|---|---|---|---|
| Shared layout | Homepage and several route workspaces have local shells/sidebar implementations | Shared route shell, consistent active navigation and mobile behavior | Every route has the same sidebar/topbar, active path, responsive drawer and no dead controls | Web lint/typecheck/build and UI tests | Route inventory; shared component | **Incomplete** |
| Dashboard | Homepage cards and module cards exist | Cards backed by live/verified status; some planned/blank copy and decorative controls | Cards show real platform status or explicit unavailable states; every action routes to a working route | Web build; route smoke tests | API readiness; source registry | **Partially complete** |
| Search/filter/sort | Some feature workspaces have local controls | Not consistent across routes or datasets | Working search/filter/sort with empty states and accessible controls | Feature tests; browser smoke tests | Typed API/domain contracts | **Not consistently complete** |
| Authentication | Supabase password sign-in exists in issuer and market workspaces | Shared sign-in/session controls and sign-out consistency; hosted Auth accounts/role grants pending | Sign-in, session expiry, sign-out and role-denied states work without exposing secrets | Web tests; API auth tests | Public Supabase config; approved accounts/roles | **Code exists / infrastructure blocked** |
| Issuer reports | Domain, application, PostgreSQL, private storage, HTTP, frontend and DCF bridge | Configured staging dependencies, automated extraction, staged E2E and formal concept taxonomy | Upload to approved observation succeeds in isolated staging with audit/provenance; unapproved rows never appear as approved | 32+ workflow tests plus API suite; migrations/RLS checks | Database URL, service role key, ClamAV, shared secret, approved operators | **Partially complete / blocked for production** |
| Extraction jobs | Manual/import/extraction-run recording exists | Running job lifecycle, automated PDF/CSV extraction, OCR, confidence review | Submission, status transitions, source-page/revision lineage and failure states all work | Open PRs #121-125 | Storage, scanner, approved extraction model | **Open implementation / not main baseline** |
| Revisions/review | Immutable candidate revisions, validation, maker-checker, approved selection and audit events | Full valuation-run persistence, formal role/taxonomy approval and live staging | Exact revision decisions, independent actor enforcement and approved-only reads | API governance/workflow tests | Approved schema/roles | **Code complete / production gate open** |
| Equity calculations | DCF, DDM, CAPM, WACC, comparables, statements, earnings quality and scenarios exist | Remaining independent audits and persistent authenticated workspace/snapshots | Deterministic outputs, validated inputs and independent benchmarks | 640 API tests reported in completion register; formula suites | API health/configuration | **Implemented / verification ongoing** |
| Fixed income | Bond price/YTM/risk/credit-spread/day-count modules and API workspaces exist | Broader independent edge-case audit and live API readiness | Multi-cash-flow, convention and invalid-input behavior covered | Fixed-income and independent benchmark suites | Calculation API | **Implemented / edge audits ongoing** |
| Portfolio | Returns, covariance, risk, stress, XIRR and Markowitz engines/workspaces exist | Broader constraints, persisted workspaces and E2E browser checks | Rejected invalid covariance/constraints; independent frontier/reference tests pass | Portfolio, Markowitz and stress suites | Calculation API | **Implemented / verification ongoing** |
| Liquidity | Turnover, Amihud, zero-trading and liquidity diagnostics exist | Live DSE data and end-to-end workspace validation | Uses source observations and explicit unavailable states | Liquidity and independent benchmark tests | DSE rights/data | **Implemented / market data blocked** |
| DSE market intelligence | Rights-filtered provider/import/read API, migrations and authenticated frontend exist | DSE access/rights, historical ingestion, corporate actions, freshness and reconciliation | Source rights gate, import quarantine and point-in-time coverage enforced | Market-data tests and migration/RLS smoke checks | External DSE permissions and credentials | **Architecture complete / external data blocked** |
| Academic research | Workspaces, statistics, projects and immutable calculation snapshots exist | Deterministic replay UI is open PR #139; export and revision-diff completeness need audit | Save/load, owner isolation, replay pinned versions, export and source notes | Snapshot validation tests and replay route in PR #139 | Supabase staging; approved project schema | **Partially complete** |
| Investment thesis | Ledger domain, demo workspace and thesis ledger UI exist | Durable governance, revisions, scenarios and reproducible report export | Created revisions remain immutable; scenarios and assumptions carry provenance | Thesis ledger/API tests | Approved Supabase/application contract | **Partially complete** |
| Infra/security | RLS migrations, private bucket and readiness gates exist | Live database/service credentials, malware host, shared secret, staging, backup and monitoring | `/ready` 200 in staging; private evidence and role tests pass | Migration smoke scripts; issuer/market security tests | Owner-approved infrastructure | **Blocked by server-only dependencies** |

## 4. Highest-priority verified defect

The primary verified UX defect is route-specific shell duplication: the homepage has a complete sidebar but other workspaces create their own shells or headers. Navigation is therefore inconsistent, and several top-level controls are decorative or route-specific. The first implementation step is a shared application shell and route-aware navigation.

## 5. Immediate implementation sequence

1. Add a shared client application shell with consistent sidebar, mobile drawer, breadcrumb, sign-in/account control and active route state.
2. Update the dashboard to show real repository/status values and remove decorative controls/dead links.
3. Replace route-local sidebar duplication by wrapping existing workspaces in the shared shell, preserving their working panels.
4. Add focused route/navigation tests.
5. Re-run web quality gates and API tests.
6. Audit remaining open PRs before integrating them; do not merge or alter production.

## 6. Explicit blockers

- `TEI_DATABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TEI_CLAMD_HOST`
- `TEI_API_SHARED_SECRET`

These names are recorded only. Values were not retrieved, printed or changed. No production secrets or configuration were modified.

## 7. Verification completed for this milestone

- Web lint: passed, with no warnings after removing the two identified unused declarations.
- Web TypeScript typecheck: passed.
- Web Vitest suite: 5 files, 31 tests passed.
- Next.js production build: passed; all 23 routes generated/static or server-rendered as expected.
- API suite: 666 tests passed in an isolated local virtual environment.
- Browser smoke check: dashboard and `/equity-valuation` render; the shared sidebar and active route state are visible, route-local topbars are suppressed, and the mobile navigation drawer is responsive.
- Local dev server and dashboard route HTTP checks: passed.

## 8. Remaining milestone

The next verified priority is issuer-report extraction and workspace integration. Continue with open PRs #121-125 only after comparing their diffs to `main`, and do not merge or merge into main without owner approval. Live staging remains blocked until the four server-only dependencies are configured by the owner/operator.

## 9. Additional completion audit — 14 December 2026

### Frontend responsiveness

- Added a root-level Playwright suite covering 6 critical routes at 6 required
  viewport sizes: 36/36 route checks passed.
- Fixed `/portfolio-risk` horizontal overflow at 1024 × 768 by changing the
  at-a-glance value card to a wrapping 1250 px breakpoint grid.
- Verified shared sidebar, top navigation and mobile drawer behavior.

### Database staging

- PostgreSQL 16 isolated staging container: passed clean application of all 11
  repository migrations.
- Final clean staging schema: 24 public tables, 24 RLS-enabled tables,
  25 policies and 61 indexes.
- Identity RLS smoke: passed.
- Issuer workflow RLS/issuer-scope smoke: passed.
- Market-data migration/rights gate smoke: passed.
- No production database or configuration was changed.

### Research-capture staging validation

- 32 existing reference JSON files parsed and validated.
- 408 pending candidates created in memory for staging validation.
- 0 approved candidates, 0 duplicate observations and 0 conflicts.
- Classification remained `research_capture_not_approved_for_publication`.
- Import summary: `docs/data/issuer-research-capture-import-summary.json`.

### Synthetic DSE fixtures

- Added synthetic equity bar, index level, market-cap and market-summary CSV
  fixtures under `data/test-fixtures/dse/`.
- DSE official source remains `unassessed`.
- No real, licensed or official DSE market observation was created or claimed.

### External blockers

Live browser E2E workflows remain blocked by the missing server-only
dependencies and approved staging Auth users/issuer roles listed in this plan.

## 10. Follow-on implementation — shared auth, issuer research and market intake

### Implemented

- Added registration, login, password recovery/reset, account profile and
  session endpoints using Supabase Auth and HttpOnly access/refresh cookies.
  Role grants remain server-managed; profile updates only change display name.
- Added company research profile and fundamental observation screener pages.
  Both call the approved-observation API and preserve source, period, scope and
  rights lineage through a cookie-authenticated server proxy; the screener
  filters raw observations without scoring.
- Added both routes to shared navigation and dashboard modules.
- Routed market-data API access through a same-origin server proxy that reads
  the existing cookie session; browser JavaScript no longer handles market
  access tokens. The existing CSV endpoint is connected to the UI with source
  code, four series schemas, batch hash/counts, quarantine rows, and clear
  rights warnings. Rights-filtered close-price results render a responsive
  chart, and result tables preserve currency and source-record references.
- Routed the issuer-report workflow through the same HttpOnly session and
  same-origin API proxy. The workspace restores session/report state without
  keeping access tokens in browser component state.
- Corrected frontend market-source, coverage and price field mappings to the
  API's actual response contracts.

### Evidence

- `npm run lint`, `npm run typecheck`, `npm test` (31 tests), and production
  build passed.
- API suite: 666 passed; focused market CSV parser suite: 8 passed.
- Playwright: 144/144 responsive, mocked Auth/profile, issuer-report session
  restoration, approved company research/screener, and mocked market CSV
  import checks passed, including unauthenticated proxy rejection, across
  1920×1080, 1366×768, 1024×768, 768×1024, 390×844, and 360×800.
- Browser authentication and market-import workflows use mocked API responses.
  No hosted Auth session, staging import, or role assignment was exercised.

### Still blocked / incomplete

- No authorized DSE files, access method, explicit terms or hosted staging API
  credentials were supplied to the runtime; no real market observations were
  imported. `DSE_OFFICIAL` remains `unassessed`.
- Live Auth email confirmation, password recovery delivery, session expiry,
  and server role denial require a non-production Supabase environment.
- Approved-only profile/screener views remain empty until governed issuer
  observations exist. Captured research facts have not been approved or
  persisted to a staging workspace.
- Remaining end-to-end report approval, academic persistence/export, portfolio
  saved-workspace and DSE rights-filter workflows still require configured
  isolated staging dependencies. Production was not changed.

## 12. Portfolio efficient-frontier integration — 14 December 2026

- Exposed the existing Markowitz efficient-frontier engine through the
  service-protected calculation API. The endpoint derives sample covariance
  and arithmetic expected returns from caller-supplied aligned periodic
  returns, then calculates only the explicitly requested target returns.
- Connected the portfolio-risk workspace to the same-origin calculation
  proxy. Users can enter identifiers, aligned returns, and target returns;
  results show achieved return, volatility, and asset weights. The interface
  discloses the arithmetic-mean assumption and unconstrained short selling/
  leverage. It does not retrieve or fabricate market data.
- Added API contract tests for valid outputs, unaligned-return rejection and
  strict unknown-field rejection, plus a mocked browser workflow at each
  required viewport.
- Verification: 669 API tests, web lint/typecheck and 31 Vitest tests passed;
  production build passed; Playwright passed 150/150 across
  1920×1080, 1366×768, 1024×768, 768×1024, 390×844 and 360×800.
- Boundaries: the browser calculation workflow uses mocked responses.
  Portfolio input persistence, saved calculation snapshots, and live
  authenticated staging API behavior remain unverified; no market data or
  production configuration was changed.

## 13. Issuer report index 405 repair — 14 December 2026

- Reproduced a frontend/API method mismatch: issuer-report session restore
  calls `GET /api/issuer-reports`, but FastAPI exposed only `POST
  /api/v1/issuer-reports`. The existing listing service and both persistence
  adapters already supported listing; the route was missing.
- Added authenticated `GET /api/v1/issuer-reports`, which delegates to the
  existing role-filtered service. Added `list_reports` to the persistence
  protocol so both adapters satisfy the contract. Kept report creation on
  `POST`.
- API regression creates a report with `POST`, verifies `GET` returns only an
  issuer-scoped actor's allowed report, and preserves the existing 405
  behavior for unsupported resource/method combinations.
- Verification: 670 API tests passed; web lint, typecheck and 31 Vitest tests
  passed; production build passed; Playwright passed 150/150 across all six
  supported viewport sizes. The report-list browser assertion confirms a GET
  request. Browser workflow API responses remain mocked; no production
  configuration or data was changed.
