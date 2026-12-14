# Issuer candidate revision, validation and review workflow

This increment completes the application/API layer for the next issuer workflow
state transitions. It does not apply database migrations or enable hosted
storage.

## Endpoints

All endpoints require a Supabase-verified bearer token and database-backed
workflow roles. Actor IDs, timestamps, revision numbers, validation identity,
and reviewer identity are server-derived.

- `GET /api/v1/issuer-reports`
  - Lists only reports visible to the authenticated actor's global or
    issuer-scoped workspace grants.
- `POST /api/v1/issuer-reports`
  - Registers report intake metadata for an authorized analyst.
- `POST /api/v1/issuer-reports/candidates/{candidate_id}/revisions`
  - Analyst creates an immutable correction revision.
  - Requires either a numeric value or a missing reason.
  - Requires a substantive correction reason and source locator.
  - The original candidate is never overwritten.
- `POST /api/v1/issuer-reports/candidates/{candidate_id}/validations?revision_id=...`
  - Validator runs the versioned structural/provenance rules against the
    selected original candidate or correction revision.
  - Persists a validation report with immutable findings.
  - Results are `passed`, `warning`, or `failed`; validation never approves.
- `POST /api/v1/issuer-reports/candidates/{candidate_id}/review-decisions`
  - Reviewer submits `approved` or `rejected` against a specific validation
    report. Rejection requires a reason.
  - Failed validation cannot be approved.
  - Maker-checker prevents the submitter, validator, or revision author from
    making the final decision.
- `GET /api/v1/issuer-reports/{report_id}/approved-observations`
  - Returns only the latest approved decision for each candidate.
  - Pending, rejected, and unreviewed candidates are excluded.
  - Corrected values are read from the approved revision; the immutable
    original remains available for lineage.

## Persistence and concurrency

The PostgreSQL adapter writes revisions, validation reports, review decisions,
and audit events in the same transaction. Database triggers enforce maker-
checker rules and immutable history. The additional migration serializes
revision numbering by locking the parent candidate and adds unique constraints
for one final decision per original candidate or revision. Approved selection
uses a deterministic latest-decision ordering.

## Safety boundaries

- The new migration is additive and is not applied to hosted Supabase.
- No production secrets were changed.
- Evidence uploads remain disabled until malware scanning is implemented.
- The current authentication dependency only projects global role grants.
  Issuer-scoped grants remain fail-closed; do not assign them expecting this
  API increment to honor them.
- Structural validation checks consistency and provenance, not the economic
  truth of a financial figure. Human approval remains separate.
- This API increment does not publish approved observations into the public
  research dataset; it only exposes a report-scoped approved-observation
  selection endpoint.

## Remaining integration gates

Before production use, run the migration against an isolated PostgreSQL/Supabase
test project, exercise RLS and maker-checker with real database roles, add
concurrency/idempotency integration tests, connect the frontend to these
endpoints, and obtain source redistribution rights before public release.
