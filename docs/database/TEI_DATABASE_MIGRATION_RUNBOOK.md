# TEI database migration runbook

## Safety boundary

Migrations are applied only to isolated staging. This runbook does not apply,
reset or modify production. No production table, credential or data operation
is performed.

## Staging procedure

1. Start an isolated PostgreSQL 16 container.
2. Create a dedicated `tei_staging` database.
3. Create the local `pgcrypto` extension and minimal Supabase-compatible
   `auth.users`, `auth.uid()`, `anon` and `authenticated` objects.
4. Apply migrations in filename order:

   - `20261208000100_tei_identity_personal_workspaces.sql`
   - `20261208000200_tei_issuer_workflow_governance.sql`
   - `20261208000300_tei_issuer_review_maker_checker.sql`
   - `20261208000400_tei_issuer_review_workflow_hardening.sql`
   - `20261208000500_tei_dse_market_data_ingestion.sql`
   - `20261208000600_tei_dse_market_capitalisation.sql`
   - `20261208000700_tei_market_data_series_expansion.sql`
   - `20261208000800_tei_evidence_retention_controls.sql`
   - `20261208154431_tei_reproducible_research_calculation_runs.sql`
   - `20261208154456_tei_index_research_calculation_run_owner_fk.sql`
   - `20261208154652_tei_optimize_research_calculation_run_history_index.sql`

5. Run `identity-rls-smoke.sql`, `issuer-workflow-rls-smoke.sql` and
   `market-data-migration-smoke.sql` from separate clean staging databases.
6. Verify tables, RLS, policies, grants, foreign keys and indexes.
7. Stop or remove only the named isolated staging container after tests.

## Verified staging result

- All 11 migrations applied in order to PostgreSQL 16.
- Identity RLS smoke: passed.
- Issuer workflow RLS and issuer-scope smoke: passed.
- Market-data rights-filter smoke: passed.
- Final clean schema: 24 public tables, 24 RLS-enabled tables,
  25 policies and 61 indexes.

## Forward repair

- Migration history is additive; do not modify an applied migration.
- Use a new timestamped forward migration for a schema change.
- Record pre/post table and row counts for the migration.
- Re-run all RLS smoke scripts after changing policies or grants.
- Do not use `DROP`, `TRUNCATE`, or destructive reset SQL against production.

## Rollback

No automatic destructive rollback exists. Revert application code first if a
forward migration is not required. For staging only, recreate the isolated
database/container. Production rollback or data correction requires the owner's
explicit approval and a reviewed forward-repair migration.

## Server-only dependencies

The following remain owner-provided and were not retrieved or printed:

- `TEI_DATABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TEI_CLAMD_HOST`
- `TEI_API_SHARED_SECRET`
