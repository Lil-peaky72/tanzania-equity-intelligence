# Approved observation lineage for valuation research

**Status:** Stateless domain assembly; no persistence or calculation-API integration.  
**Module:** `apps/api/app/domains/governance/valuation_lineage.py`

## Purpose

Create a single immutable representation of the exact issuer observation that a valuation research record may cite. It carries the normalized value, reporting period, source locator, source/evidence hash, rights status, validation ruleset, validator and final reviewer.

The builder accepts the existing governance domain objects:

- original `ObservationCandidate`;
- optional exact `ObservationRevision`;
- `ValidationReport`;
- validator `ReviewOutcome`;
- final approved `ReviewOutcome`;
- optional retained `EvidenceArtifact`.

## Controls

The builder does not trust an approval-shaped object by itself. It checks that the final decision is approved and refers to the same candidate, exact revision and validation report, then re-runs the existing final-review transition checks. The existing maker-checker, chronology and validation-error rules therefore remain in force.

When a candidate refers to a retained evidence artifact, the matching artifact must be supplied. If the source reference carries a document SHA-256, it must match the artifact hash. The lineage records the artifact's rights status without silently treating unassessed material as cleared.

The source candidate and correction revision remain unchanged. The lineage is a frozen snapshot of the value actually approved.

## Important boundary

This is a pure domain assembly function, not an approval database or an authorization boundary. It cannot establish that objects supplied by an arbitrary HTTP client are genuine. Production callers must load candidate, report, review outcomes and artifact from a trusted server-side repository after authenticating and authorizing the current user.

No DCF endpoint currently consumes these lineage objects. No persistence, database migration, source ingestion, frontend change, market-data claim or production deployment is included. The next integration step requires a trusted repository/persistence layer that can resolve approved observation IDs and their review chain transactionally.
