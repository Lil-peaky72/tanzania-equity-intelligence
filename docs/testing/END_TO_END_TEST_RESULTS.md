# TEI end-to-end test results

## Executed automated evidence

| Test area | Result |
|---|---|
| Web lint/typecheck/Vitest | Passed |
| API pytest suite | 670 passed |
| Next.js production build | Passed |
| Playwright responsive/auth/issuer-report/market-import/company-research/portfolio suite | 150/150 passed |
| Market CSV import parser tests | 8 passed |
| Identity RLS staging smoke | Passed |
| Issuer workflow RLS staging smoke | Passed |
| Market-data migration/rights smoke | Passed |
| Full clean staging migration | Passed |
| Existing issuer JSON validation | 32/32 accepted, 408 candidates |

## Workflow status

| Workflow | Result | Evidence/blocker |
|---|---|---|
| 1 Dashboard → issuer search/profile/statements/ratios | Blocked for live staging | No hosted staging issuer records or public issuer search contract |
| 2 Issuer upload → evidence → entry → validation → approval | Blocked | Database URL, service role, malware scanner and shared secret remain unavailable |
| 3 DSE CSV → quarantine → rights-filtered dashboard | Parser and mocked browser workflow passed; live staging blocked | DSE rights remain unassessed; staging auth/hosted API not configured |
| 4 Portfolio → assets → returns → risk → frontier | API and mocked browser workflow passed | Efficient-frontier endpoint validates aligned input and renders allocations; live saved-workspace persistence is not configured |
| 5 Academic → dataset → analysis → snapshot → export | Unit/routes present; browser E2E blocked | Staging Supabase auth and owner-scoped snapshot endpoint unavailable |
| 6 Mobile sign-in → dashboard → analysis → issuer review | Blocked | Approved staging accounts and issuer roles unavailable |

## External owner dependencies

- `TEI_DATABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TEI_CLAMD_HOST`
- `TEI_API_SHARED_SECRET`
- Approved staging Supabase Auth users and issuer-role assignments
- DSE historical data access and written rights

No secret value was retrieved or changed, and no production operation was
performed.

## Current implementation increment

- Account registration, login, password recovery/reset, profile update and
  cookie-backed session/logout routes are implemented. Browser workflows use
  mocked Auth API responses; no real Supabase account was used.
- Company research profile and observation-screener routes display only
  approved-observation API results through a cookie-authenticated server proxy
  and are reachable from shared navigation.
- Market and issuer-research data proxies reject requests without an active
  shared session (HTTP 401 in the browser integration check).
- Issuer-report workspace restores the shared cookie session and loads its
  report through the authenticated issuer-report proxy in mocked browser
  coverage. The browser test asserts that report-index loading uses `GET`.
- Fixed the issuer-report index `405 Method Not Allowed`: the frontend used
  `GET /api/v1/issuer-reports`, while the API previously exposed only `POST`
  at that path. The API now lists only reports permitted by the existing
  role-filtering service; `POST` report registration remains supported.
- Market intelligence now uses the shared HttpOnly-cookie session through a
  server-side API proxy. It shows source/coverage records, uses the API's
  actual field names, supports rights-filtered price queries and exposes the
  existing CSV importer with batch hashes, accepted counts and quarantined
  row details. Permitted price queries render a responsive source-data chart
  and preserve currency and source-record references in the table.
- The CSV browser test uses a mocked API response; the eight importer tests
  exercise parser/quarantine/duplicate behavior. No staging import was
  executed and no DSE market data was loaded.
- Portfolio risk and efficient-frontier browser workflows use mocked
  calculation responses. The efficient-frontier API is independently covered
  for valid calculation output, unaligned series rejection, and strict request
  fields; no live market observations or saved portfolio workspace were used.
- The efficient-frontier calculation derives sample covariance and arithmetic
  expected returns from aligned user-supplied periodic returns and displays
  unconstrained short/leveraged allocations. It does not fetch or assume
  DSE observations.
- No migration or production configuration was changed. Hosted Supabase Auth,
  live role authorization, backend connectivity and actual issuer/report
  workflows remain unverified without approved staging credentials and
  server-only dependencies.
