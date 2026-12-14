# TEI end-to-end test results

## Executed automated evidence

| Test area | Result |
|---|---|
| Web lint/typecheck/Vitest | Passed |
| API pytest suite | 666 passed |
| Next.js production build | Passed |
| Playwright responsive suite | 36/36 passed |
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
| 3 DSE CSV → quarantine → rights-filtered dashboard | Infrastructure tested; browser E2E blocked | DSE rights remain unassessed; staging auth/hosted API not configured |
| 4 Portfolio → assets → returns → risk → frontier | Calculation tests pass; browser E2E partial | Calculation suite passed; live saved-workspace persistence is not configured |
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
