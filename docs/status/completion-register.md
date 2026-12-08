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
