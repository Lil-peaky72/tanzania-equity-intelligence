# TEI staging schema verification

## Verification date

2026-12-14

## Environment

PostgreSQL 16 in an isolated Docker staging database. Supabase-specific auth
objects were provided only by a local test shim. Production Supabase and
Vercel configuration were not inspected or changed.

## Migration result

All 11 migration files in `supabase/migrations/` applied successfully in filename
order. The migration set produced:

- 24 public tables
- 24 RLS-enabled public tables
- 25 RLS policies
- 61 indexes

The clean staging database had no existing TEI rows before migration.

## Smoke verification

| Check | Result |
|---|---|
| Identity personal-workspace RLS | Passed |
| Cross-user profile/workspace/project isolation | Passed |
| Immutable project revisions/audit write blocking | Passed |
| Issuer role and issuer-scope isolation | Passed |
| Anonymous/unauthenticated table access | Blocked |
| Market-data rights gate | Passed |
| Unassessed source excluded from analytics views | Passed |
| Permitted source visible after rights update | Passed |

## Schema compatibility

The migration set is compatible with the existing issuer, market-data,
academic-project and calculation-run application contracts. Live application
reads/writes remain blocked until staging credentials and server dependencies
are provided by the owner.

## Final schema version

The final applied migration in staged verification is
`20261208154652_tei_optimize_research_calculation_run_history_index.sql`.

No pending repository migration is known beyond the migration set above.
Production migration history must be rechecked by an operator before use.
