# Issuer workflow governance implementation

**Approval:** Product-owner technical approval recorded in the project conversation on 2026-12-08.
**Scope:** Technical defaults only. This is not legal approval, source licensing, or production deployment authorization.

## Approved technical defaults

- D-01: typed issuer-report and observation workflow records; no unconstrained polymorphic foreign keys.
- D-02: analyst corrections create immutable linked revisions; issuer restatements remain separately identifiable.
- D-03: versioned concept codes; preserve issuer-reported labels; unmapped concepts remain pending.
- D-04: explicit currency, unit, scale and measurement basis; no silent inference or conversion.
- D-05: derive identity from Supabase Auth and assign scoped roles server-side.
- D-06: enforce maker-checker; submitters cannot validate or approve their own work, and validators cannot make final decisions.
- D-10: append-only validation, revision, review-decision and audit history.
- D-11: use idempotency keys, unique constraints and optimistic concurrency at write boundaries.
- D-12: candidates and approved facts remain distinct; exports select only approved and rights-cleared facts.

## Conditional external gates

- D-07: private object storage is the technical default. Production ingestion remains blocked pending malware scanning, region, retention, backup/restore and deletion evidence.
- D-08: source rights default to unassessed. Product-owner approval does not grant third-party rights; source-by-source permission evidence is required.
- D-09: official market-data channels are preferred, but acquisition and redistribution require documented access terms and permission.

## Migration and release boundary

The additive migration creates scoped role assignments, typed issuer-report/evidence/extraction/candidate records, immutable revision/validation/review/audit records, and read-scoped RLS policies. Browser clients receive no write grants. The migration is not applied to hosted Supabase.

Before production use, complete the PostgreSQL adapter, trusted authenticated actor dependency, private object-store adapter, malware scanning, idempotent command handling, concurrency controls, and RLS integration tests. No production secrets are changed.