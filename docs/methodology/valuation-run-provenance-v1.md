# Valuation Run Provenance — Version 1

**Status:** Deterministic domain helper; no persistence or API integration.  
**Implementation:** `apps/api/app/domains/quantitative_finance/valuation_provenance.py`  
**Tests:** `apps/api/tests/test_valuation_provenance.py`

## Purpose

A valuation output should be reproducible from the exact assumptions, model implementation, currency and valuation date used at the time. A displayed target price without that context is not a complete research record.

## Contract

`create_valuation_provenance` accepts:

- model name and method version;
- valuation date (calendar date, not an ambiguous timestamp);
- ISO-style three-letter uppercase currency code;
- a non-empty named mapping of explicit model inputs;
- the calculation result, preferably the immutable result dataclass returned by a TEI calculation.

It returns canonical JSON snapshots for the inputs and result plus SHA-256 fingerprints. Both fingerprints bind the model name, method version, valuation date and currency. The input snapshot preserves named assumptions; the result snapshot preserves the returned calculation fields.

## Canonical serialization

- Decimal values are serialized as strings; binary floats are rejected.
- Non-finite Decimal values are rejected.
- Mapping keys are sorted, so insertion order does not change the fingerprint.
- Sequence order is preserved because forecast period order is economically meaningful.
- Dates, timezone-aware datetimes and UUIDs use stable textual representations.
- Unsupported object types and non-string mapping keys are rejected rather than silently stringified.
- Decimal scale is preserved: `1.0` and `1.00` produce different input fingerprints.

## Operational use

The helper is suitable for attaching to a future calculation-run record. A persistence layer should store both snapshots and hashes, not hashes alone. The snapshots allow reviewers to inspect assumptions; the hashes allow later integrity checks.

A hash is not proof that the source inputs were true, that a user was authorized, or that a calculation was approved. Source evidence, actor identity, approval workflow and immutable storage remain separate controls.

## Scope boundary

This release does not change DCF/DDM formulas, select assumptions, fetch issuer or DSE data, persist valuation runs, or expose a new API endpoint. Currency and valuation date are mandatory context supplied by the caller; the helper cannot infer or verify them from monetary amounts.
