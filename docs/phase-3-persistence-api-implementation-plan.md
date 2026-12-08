# Phase 3 — Persistence and API Implementation Plan

**Status:** Engineering plan for review; not an approved schema or implementation authorization.  
**Depends on:** `docs/phase-3-evidence-workflow-contract.md`  
**Target:** First issuer annual-report vertical slice.  
**Current scope:** API and persistence design sequencing. No migrations, Supabase writes, secrets, production data, or frontend edits.  
**Alignment:** Read with [Phase 3 Restatement, Revision and Point-in-Time Alignment](./architecture/phase-3-restatement-point-in-time-alignment-v1.md).

## 1. Delivery objective

Deliver one end-to-end, auditable workflow for a single issuer annual report:

1. Register issuer report metadata.
2. Preserve an original source document in private storage.
3. Record extraction method/version and source locations.
4. Create extracted candidates without implying approval.
5. Allow an analyst to create a correction revision without changing extraction output.
6. run deterministic, versioned validation against a specific revision.
7. Require an independent validator and a different final reviewer.
8. Publish only the exact approved revision to the approved-observation read model.
9. Calculate a small set of financial ratios from approved observation IDs, with reproducible lineage.

The first slice should be deliberately narrow. It should not attempt bulk market-data ingestion, every issuer, every statement taxonomy, or automated financial-statement recognition.

## 2. Recommended application boundaries

Keep the existing modular monolith. Do not introduce microservices or a message broker for this first workflow.

### API layer

FastAPI routers should handle HTTP concerns only:

- parse and validate request/response models;
- obtain the authenticated principal from the server-side authentication dependency;
- enforce request-level authorization;
- pass explicit commands to application services;
- translate known domain errors into stable HTTP responses;
- never implement accounting rules or maker-checker logic inline.

### Application services

Use-case services orchestrate repositories, object storage, validation and audit:

- `CreateIssuerReport`
- `RegisterEvidenceArtifact`
- `StartExtractionRun` / `CompleteExtractionRun`
- `RecordExtractionCandidates`
- `CreateObservationRevision`
- `RunObservationValidation`
- `RecordValidationReview`
- `DecideObservation`
- `GetObservationLineage`

Services receive an authenticated actor context, not actor IDs trusted from request JSON.

### Domain layer

Keep pure rules in the domain:

- allowed state transitions;
- immutable revision semantics;
- maker-checker constraints;
- validation rule evaluation;
- approval eligibility;
- period and unit consistency rules.

Domain services must remain independent of FastAPI, Supabase SDKs, storage SDKs and React.

### Adapters

Define narrow interfaces for:

- issuer/report repository;
- evidence repository;
- observation/revision repository;
- validation/review repository;
- audit-event repository;
- private object storage;
- identity/authorization lookup;
- transaction/unit-of-work boundary.

Start with one persistence adapter and one storage adapter. Avoid speculative adapter frameworks.

## 3. Persistence model — logical entities, not SQL

The logical model should be reviewed before converting it into Supabase/PostgreSQL migrations.

| Entity | Purpose | Important invariants |
|---|---|---|
| issuer | Stable legal/market entity identity | Unique stable issuer code; aliases are separately versioned |
| issuer_report | A particular issuer publication/reporting package | Reporting period, period type, scope, publication metadata |
| evidence_artifact | Original source file metadata | Server-computed SHA-256; private object key; rights status |
| extraction_run | One parser/OCR/manual extraction attempt | Immutable method/version/actor/timestamps/status |
| extraction_candidate | Original extracted text/value and location | Never overwritten by analyst correction |
| observation | Stable conceptual observation identity | No mutable approved value stored as an unversioned field |
| observation_revision | A version of normalized observation data | Immutable after creation; revision sequence |
| correction_event | Why and how a revision changed | Prior/new revision, actor, reason, changed-field summary |
| validation_run | Ruleset result for one exact revision | Immutable ruleset version and issues |
| review_event | Validation-stage and final-review actions | Actor, role, decision, reason, timestamp |
| approved_observation | Exact approved revision exposed to calculations | Unique active approved pointer under explicit supersession policy |
| audit_event | Append-only state-change history | Server timestamp, actor, correlation ID, prior/result state |

Foreign-key relationships, deletion behavior, uniqueness constraints, indexes, retention, and row-level security must be designed before migration. Do not use a JSON blob as a substitute for core relational identity or revision relationships.

### Key design choices to settle

- UUID primary keys for internal records; stable issuer/security codes are separate business identifiers.
- Decimal/numeric storage for financial values, with explicit precision and scale policy.
- Currency as a controlled ISO-style code; unit and scale are explicit and not inferred from labels.
- Period type, statement type, consolidation scope, accounting framework and comparative status are explicit dimensions.
- Use soft retirement/supersession for governed records; do not cascade-delete evidence and audit history.
- Use a transactionally maintained active approved-revision pointer, while preserving prior approvals and calculations for reproducibility.
- Idempotency keys for retryable write operations, with a uniqueness scope and expiry policy to be defined.
- Optimistic concurrency using a revision number or ETag for corrections and review decisions.

## 4. Supabase/PostgreSQL security boundary

The browser must never receive a Supabase service-role key or any privileged database credential.

Preferred access path for the first vertical slice:

1. Browser authenticates through the approved identity provider.
2. Browser calls the TEI FastAPI API with its access token.
3. API validates token signature, issuer, audience and expiry.
4. API derives actor identity and role from trusted server-side claims/authorization data.
5. API uses a least-privilege database identity or carefully scoped server-side data-access mechanism.
6. PostgreSQL constraints and RLS provide defence in depth.
7. Privileged operations are isolated and auditable.

Before choosing direct user-scoped PostgREST access versus server-only repository access, document the threat model and test the actual JWT/RLS behavior. Do not assume a role claim is trustworthy merely because it appears in a decoded token.

Minimum security tests:

- anonymous user cannot read private evidence or non-public observations;
- authenticated reader cannot create or approve observations;
- analyst cannot validate their own candidate;
- validator cannot make final decision;
- reviewer cannot approve own submission or own validation;
- user cannot access another user's private upload without authorization;
- client cannot set actor identity, role, approved state or audit timestamp;
- service credential is absent from web bundles and browser network responses;
- direct database access cannot bypass critical separation-of-duties and state constraints.

## 5. Evidence storage lifecycle

Use a private bucket with no public listing or public object URLs.

### Upload sequence

1. API creates a short-lived upload intent for an authorized report.
2. File constraints are checked: maximum size, permitted content types and report ownership.
3. Client uploads to a restricted quarantine location or streams through the API, depending on the chosen threat model.
4. Server verifies actual file signature/media type, size and SHA-256; client-supplied hashes are advisory only.
5. Malware scanning and safe-document checks run before the artifact becomes available to extraction.
6. Evidence metadata and audit event are committed.
7. Object is moved/promoted to its retained private location only after verification succeeds.

### Download sequence

- authorize every access against report/evidence permissions;
- issue a short-lived signed URL or stream through the API;
- never reveal internal object keys;
- log sensitive downloads where appropriate.

Rights status remains unassessed until a designated review records the basis and restrictions. Technical possession of a report does not grant redistribution rights.

## 6. API contract sequence

All routes below are proposed. They are not implemented endpoints.

| Order | Method and route | Success result |
|---:|---|---|
| 1 | `POST /api/v1/issuer-reports` | Report intake record |
| 2 | `POST /api/v1/issuer-reports/{report_id}/evidence-upload-intents` | Restricted upload instructions |
| 3 | `POST /api/v1/issuer-reports/{report_id}/evidence` | Verified evidence metadata |
| 4 | `POST /api/v1/issuer-reports/{report_id}/extraction-runs` | Extraction run ID |
| 5 | `POST /api/v1/extraction-runs/{run_id}/candidates` | Candidate IDs and counts |
| 6 | `GET /api/v1/issuer-reports/{report_id}/workspace` | Report, evidence, candidates and status |
| 7 | `POST /api/v1/observations/{observation_id}/revisions` | New immutable revision |
| 8 | `POST /api/v1/observation-revisions/{revision_id}/validation-runs` | Validation report |
| 9 | `POST /api/v1/observation-revisions/{revision_id}/validation-review` | Validated state or rejection to correction |
| 10 | `POST /api/v1/observation-revisions/{revision_id}/final-decision` | Approved or rejected decision |
| 11 | `GET /api/v1/observation-revisions/{revision_id}/lineage` | Full source, correction, validation and review lineage |
| 12 | `GET /api/v1/approved-observations` | Approved-only query results |

### Request/response rules

- Use explicit request and response Pydantic models with `extra="forbid"`.
- Return stable machine-readable error codes, not stack traces.
- Use 201 for newly created resources, 200 for reads/commands returning representations, 202 only for genuinely asynchronous work, and 409 for stale state/concurrency conflicts.
- Use 401 for missing/invalid authentication and 403 for authenticated but unauthorized actions.
- Use pagination for collection endpoints and deterministic sort order.
- Include correlation/request IDs in responses and logs.
- Require idempotency keys for operations that can be retried after uncertain network outcomes.
- Never return private storage keys, privileged internal metadata or secrets.
- Do not accept authoritative actor, role, approval status or audit timestamps from the client.

## 7. Transaction boundaries

The following transitions must be atomic at the database boundary:

### Final approval

Within one transaction:

1. lock or compare-and-swap the exact observation revision;
2. confirm current status is validated;
3. confirm validation report belongs to that exact revision;
4. confirm there are no blocking validation errors;
5. derive authenticated reviewer identity and role;
6. confirm reviewer differs from submitter and validator;
7. append immutable review event and audit event;
8. set exact revision to approved and update the active approved pointer;
9. commit.

If any check fails, no partial approval or audit state should be written. External notifications happen after commit and must not determine whether approval succeeded.

### Correction

Within one transaction:

1. verify analyst permission and current revision token;
2. insert a new observation revision;
3. append correction event and audit event;
4. leave extraction candidate and prior revisions unchanged;
5. mark prior in-progress review as stale/superseded according to explicit policy;
6. commit.

A correction after approval must create a new revision and repeat validation and review. It must never mutate an already approved revision in place.

## 8. First-slice extraction scope

Start with a single annual report from an issuer for which the report is lawfully accessible and the source provenance can be documented.

Do not preselect an issuer or claim a dataset is available until source research confirms it.

Initial extraction can be manually entered or reviewed from PDF text; OCR/LLM extraction is optional and must not be a dependency for proving the workflow.

A practical initial statement scope is a limited set of income-statement and balance-sheet concepts, selected only after confirming the report's presentation and accounting labels. Every value must have a source page/table/row locator and explicit period/scope.

## 9. Testing strategy

### Domain tests

- valid and invalid state transitions;
- submitter/validator/reviewer identity separation;
- rejection requires reason;
- correction preserves prior revision;
- zero and missing-value behavior;
- decimal precision and rounding;
- period, unit, currency and scope checks;
- stale revision and duplicate command handling.

### Repository and database integration tests

- foreign keys, unique constraints and indexes;
- concurrent approval attempts;
- transaction rollback on failed final checks;
- append-only audit behavior;
- RLS tests using actual authenticated JWT contexts;
- private storage access and signed URL expiry;
- migration up/down or forward-recovery policy as selected.

### API tests

- request validation and stable error responses;
- authenticated role matrix;
- idempotent retries;
- pagination and approved-only filters;
- lineage response completeness;
- no sensitive storage or credential leakage.

### Reproducibility tests

Given an approved observation revision ID and calculation version, reproduce the same ratio output with the same decimal/rounding policy. Store input IDs and formula version in the result.

## 10. Implementation milestones and gates

| Milestone | Deliverable | Gate |
|---|---|---|
| A. Decisions | Identity, issuer taxonomy, period model, roles, rights and retention decisions | Written approval |
| B. Logical schema | ERD, constraints, indexes, state transitions and RLS threat model | Independent design review |
| C. Domain completion | Extraction candidate/revision/correction model and tested transitions | Domain tests pass |
| D. Persistence | Migration(s), repositories and transaction boundary | Migration and DB security tests pass |
| E. Evidence intake | Private upload, verification, hash, scanning and access control | Storage security tests pass |
| F. Workflow API | Intake, extraction, correction, validation, review and lineage endpoints | API/authorization tests pass |
| G. Frontend integration | Replace demo adapter with typed API adapter | End-to-end tests pass |
| H. Research output | Approved-only ratio calculation with lineage | Reproducibility tests pass |

No milestone is complete solely because code compiles or a page renders.

## 11. Proposed repository layout

This is a target, not a command to create all files at once:

```text
apps/api/app/
  domains/
    issuer_reports/
      models.py
      transitions.py
      services.py
      errors.py
    observations/
      models.py
      revisions.py
      validation.py
      review.py
      errors.py
  application/
    issuer_reports/
      commands.py
      queries.py
      ports.py
      services.py
  adapters/
    persistence/
      repositories/
      unit_of_work.py
    storage/
      private_evidence.py
  api/
    v1/
      issuer_reports.py
      observations.py
      dependencies/
  tests/
    unit/
    integration/
    security/
```

Keep this layout proportionate. Do not create empty abstraction layers or split modules merely to match a diagram. Introduce a file when it owns a real responsibility.

## 12. Decisions still required — do not guess

Before Milestone B, obtain explicit decisions for:

1. Auth provider and trusted identity/role mapping.
2. Issuer and security identifiers and alias history.
3. Statement concept taxonomy and mapping versioning.
4. Annual/interim/quarter reporting-period semantics.
5. Consolidated versus separate statements and restatement handling.
6. Source licensing, public display and redistribution restrictions.
7. Evidence storage region, retention, scanning and backup.
8. Audit retention and authorized correction/retirement policy.
9. Numeric precision, currency/unit/scale conventions.
10. Supabase RLS design and API database privilege model.

Until these are decided and reviewed, this document remains an implementation plan. It does not authorize schema changes or production deployment.


## 13. Cross-document restatement and point-in-time alignment

The [Phase 3 Restatement, Revision and Point-in-Time Alignment](./architecture/phase-3-restatement-point-in-time-alignment-v1.md) document is authoritative for the distinction between analyst corrections, issuer restatements, current-approved pointers and historical as-of snapshots.

The persistence model must therefore:
- preserve issuer-published restatements as a separate source-version chain, not as analyst correction events;
- retain immutable analyst observation revisions and the exact validation/review events attached to each;
- distinguish the current-approved revision pointer from a reproducible as-of snapshot at a historical cutoff;
- preserve source publication, retrieval, revision, validation, approval and calculation timestamps independently;
- pin calculations and registered predictions to exact approved revision IDs and method versions;
- keep historical calculation outputs reproducible after a later restatement is approved.

This is a logical requirement only; it does not authorize a schema migration.
