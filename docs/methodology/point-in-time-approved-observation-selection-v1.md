# Point-in-time approved-observation selection v1

## Purpose

Valuation inputs must reflect only information that was available and had
completed governance approval at the valuation timestamp. Selecting the
latest financial period alone is insufficient: a later-published report,
later retrieval, validation, or approval can introduce look-ahead bias.

## Eligibility

For a requested issuer, concept, and valuation timestamp, an observation is
eligible only when all of the following hold:

- Its reporting period end is on or before the valuation date.
- Its source publication date, when known, is on or before the valuation date.
- Its source evidence was retrieved no later than the valuation timestamp.
- Its validation was completed no later than the valuation timestamp.
- Its final approval was completed no later than the valuation timestamp.

The selector then chooses the latest eligible reporting period independently
for each requested concept. If multiple eligible candidates share that latest
period end, selection fails with an ambiguity error; it never picks by input
order, UUID, or an arbitrary tie-breaker. Results are ordered by concept code.

## Missing concepts

Concepts with no eligible observation are omitted from the returned tuple.
A caller that requires a complete valuation input set must compare the returned
concept codes with its required concept set and fail if any are missing.

## Trust boundary

The selector accepts immutable ApprovedObservationLineage domain objects.
This type and the selector do not authenticate users, load records, or prove
that caller-supplied objects came from an approval repository. Production
callers must load lineage bundles server-side from trusted persisted records.
Do not expose this selector as an endpoint that accepts arbitrary lineage
objects from a browser.

## Scope

This is a pure domain-selection function. It adds no persistence, database
schema, market-data ingestion, HTTP endpoint, or production configuration.
