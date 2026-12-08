# Production readiness and recovery runbook

## Current release posture

The application has deterministic unit/API tests, CI migration smoke tests,
and explicit rights gates. This is not a production go-live certificate.
Hosted migrations, production secrets, live bucket configuration, deployment,
public data publication and external integrations remain gated.

## Required pre-release gates

1. Apply migrations only to a reviewed staging project first.
2. Confirm all tables have RLS enabled and direct browser writes remain denied.
3. Verify issuer-scoped grants with two test identities and a global
   administrator; test revocation and role expiry.
4. Configure a private evidence bucket and ClamAV on a private network.
   Upload a harmless clean fixture and the standard EICAR test file in a
   non-production environment; verify clean acceptance and infected rejection.
5. Approve a retention schedule and legal-hold process. Do not enable purge
   automation until a retention policy and audit path are approved.
6. Complete browser end-to-end tests against a staging deployment using
   synthetic accounts and data.
7. Complete backup/restore rehearsal and record measured recovery time.
8. Review error monitoring, rate limits, secrets exposure, access logs,
   incident contacts and rollback procedure.
9. Confirm DSE and other third-party source rights before enabling analytics.

## Backup and restore rehearsal

Use the provider's managed backup/PITR facility where available, plus a
separately controlled encrypted export for disaster recovery. The repository
includes `scripts/backup/backup-db.sh` and `scripts/backup/restore-db.sh`.
The backup script streams a custom-format dump directly through age encryption
and writes a SHA-256 manifest. The restore script verifies that manifest,
requires a separate restore URL, refuses a target identical to
`TEI_DATABASE_URL`, and requires the explicit
`TEI_RESTORE_CONFIRMATION=ISOLATED_NON_PRODUCTION` acknowledgement. Both require the operator to supply the recipient or
identity; no key is stored in the repository.

A PostgreSQL logical export can also be created manually with:

```bash
pg_dump --format=custom --no-owner --no-acl "$TEI_DATABASE_URL" > tei-staging.dump
pg_restore --list tei-staging.dump
```

Never place production credentials or unencrypted backups in the repository,
CI artifacts, shared folders or a developer laptop. Store backups under
separate access control and verify encryption, retention and integrity.

Restore only into an isolated staging project first:

```bash
createdb tei_restore_test
pg_restore --clean --if-exists --no-owner --no-acl \
  --dbname="$TEI_RESTORE_TEST_URL" tei-staging.dump
```

Then verify:
- schema migration version and object counts;
- issuer report, evidence metadata, revisions, validations and decisions;
- source registry, import batches, quarantined rows and provenance hashes;
- RLS policies and role-scope tests under non-owner roles;
- evidence object availability and SHA-256 hashes against metadata;
- representative calculation API smoke tests;
- application health and read-only pages.

Record the backup timestamp, restore timestamp, data loss window, elapsed
restore time, failed checks, operator and remediation. The scripts back up
PostgreSQL only: evidence objects in Supabase Storage require a separate
private-bucket backup/replication plan and object-hash reconciliation. Do not
report recovery objectives as met until a real rehearsal has passed.

## Rollback principles

- Prefer a reversible application deployment rollback before database rollback.
- Do not drop or rewrite append-only governance history to roll back an app.
- Treat schema rollback as a separately reviewed migration; preserve data.
- Disable affected write endpoints if data integrity is uncertain.
- Keep rights-gated analytics closed if the source register or terms become
  uncertain or expire.
