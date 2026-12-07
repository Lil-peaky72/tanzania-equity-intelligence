# Phase 2 — Data Governance Domain Foundation

**Status:** Application-domain implementation; persistence and identity enforcement remain pending.

## Scope delivered in this phase

The API now has framework-independent governance primitives for:
- immutable source references, privately retained evidence-artifact metadata, and observation candidates;
- extraction-run lineage including method, extractor version, actor, timestamps, and output hash;
- candidate-to-artifact and candidate-to-extraction references, plus review decisions linked to the exact validation report;
- source-rights assessment state, defaulting to `unassessed`;
- explicit missing-value reasons (missing is never silently converted to zero);
- deterministic validation reports with versioned rulesets;
- human approval/rejection decisions with documented rejection reasons;
- maker-checker enforcement in the domain service.

## Data lifecycle

`Source reference → Immutable candidate → Validation report → Independent human decision → Approved or rejected outcome`

A validation pass is not approval. A zero value remains zero and receives an informational review signal; it is never rewritten as null. A missing value requires an explicit reason.

## Important security boundary

Evidence-artifact metadata records a SHA-256 digest, media type, byte size, and opaque private-storage key. It does not upload or store file bytes. Source URLs are validated as HTTP(S) URLs, and storage keys reject path traversal patterns. Rights default to `unassessed`; this must not be treated as permission to redistribute.

The current maker-checker checks are domain-level safeguards only. They are not a substitute for authenticated identities, server-side authorisation, PostgreSQL constraints, row-level security, or immutable persisted audit events. Do not expose these functions as unauthenticated write endpoints.

## Persistence deliberately deferred

No Supabase tables, SQL migrations, storage buckets, secrets, or production data are changed by this phase. Before persistence is implemented, the project must approve:
1. identity and role mapping from Supabase Auth to TEI roles;
2. reviewer permissions and separation-of-duties matrix;
3. immutable source-document retention and licensing rules;
4. observation versioning and correction/supersession semantics;
5. typed observation tables and shared workflow relationship strategy;
6. audit-event write guarantees and retention;
7. RLS policy matrix and negative access tests.

## Validation policy

Validation rules are deterministic and versioned. They report issues without silently changing submitted values. Warnings and informational findings are not automatically errors. A reviewer remains accountable for the final decision.

## Tests

The domain tests cover immutable candidate records, required provenance, missing-value semantics, reporting-period order, zero-value handling, timezone-aware timestamps, source-artifact integrity metadata, extraction lineage, rights defaults, maker-checker rejection, and approval blockers.
