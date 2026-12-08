# Tanzania Market Data Governance Standard v1

**Status:** Proposed product standard; approval required before automated ingestion or public redistribution.

## 1. Governing rule

Every observation used in a TEI chart, ratio, valuation, screen, or report must be traceable to a specific source artifact and extraction event. Preserve what the source reported separately from what TEI normalised, reviewed, corrected, or calculated. A value is not approved merely because it appears online or in a spreadsheet.

Do not imply that a source is official, complete, current, or licensed for redistribution unless those properties have been verified and recorded.

## 2. Source register

Before using a provider, record:

| Field | Required content |
|---|---|
| Source ID | Stable internal identifier |
| Publisher/provider | DSE, BoT, NBS, issuer, or named provider |
| Canonical location | Exact page, file, API endpoint, or publication |
| Source class | Primary official, issuer disclosure, licensed vendor, secondary, or user supplied |
| Data domain | Prices, trades, corporate actions, statements, rates, FX, CPI, GDP, etc. |
| Coverage | Instruments/entities, geography, history, frequency |
| Update pattern | Published frequency and last checked time |
| Access method | Manual download, documented API, licensed feed, or approved method |
| Rights evidence | Terms, licence, permission, attribution, redistribution and derived-use limits |
| Reliability notes | Revisions, gaps, restatements, delays, methodology changes |
| Owner/reviewer | Responsible maintainer and approval date |
| Status | Proposed, approved for internal use, approved for publication, suspended, retired |

Internal analytical use and public redistribution are separate permissions. If rights are unclear, do not automate collection or publish the data.

## 3. Observation contract

Each observation must carry, where applicable:

- Stable observation ID and source-artifact ID.
- Entity ID and security/instrument ID; never rely on ticker alone.
- Metric identifier and definition version.
- Raw reported value and raw text/unit.
- Normalised numeric value, if conversion is deterministic.
- Currency, unit, scale (units/thousands/millions), and sign convention.
- Period start/end, fiscal-period label, and instant-versus-duration classification.
- Observation date, publication date, capture timestamp, and timezone.
- Frequency and aggregation method.
- Accounting basis and consolidation scope for issuer statements.
- Adjustment status: unadjusted, split-adjusted, dividend-adjusted, restated, or not applicable.
- Source locator such as page, table, row, API field, or URL fragment.
- Parser/extraction version and validation-report ID.
- Review status, reviewer, decision timestamp, and correction lineage.

Unknown values remain unknown. A reported zero is valid and must not become null. Missing values require a reason such as not disclosed, not applicable, unavailable, extraction failed, or pending verification. Never use zero as a missing-value placeholder.

## 4. Time, currency, and unit rules

1. Store timestamps in UTC and preserve the source's stated timezone or date semantics.
2. Do not convert a publication date into a trading date or reporting-period end.
3. Distinguish calendar dates, trading sessions, fiscal periods, and instant balance-sheet dates.
4. Store currency explicitly using an ISO 4217 code; do not infer currency from a symbol such as dollar sign.
5. Store scale and unit explicitly. TZS 5,000 million is not interchangeable with TZS 5,000.
6. FX conversion must identify pair, quote convention, rate, rate date, source, and method. Do not translate historical statements using today's FX rate without an explicit analytical reason.
7. Preserve the original value and currency after conversion.

## 5. Market prices and corporate actions

- Preserve raw close/last/trade prices separately from adjusted price series.
- Record the price-field definition, session, timestamp, currency, volume unit, and whether the observation is indicative, delayed, official-close, or transaction-derived.
- A missing trade is not a zero return. Thin trading and stale prices must be visible in liquidity and beta diagnostics.
- Split, bonus, rights, consolidation, dividend, and other corporate actions require dated event records, source evidence, ratio/amount, ex-date, record date, payment date where relevant, and adjustment methodology.
- Never apply an adjustment without retaining the unadjusted series and a reproducible adjustment factor.
- Do not assume providers use identical adjusted-close methods. Record the provider and method.
- Do not forward-fill prices across non-trading days or suspensions without an explicit, labelled analytical policy.

## 6. Issuer financial statements

Capture reported values before mapping them to TEI's standard taxonomy. Store issuer label, note/table reference, statement type, reporting period, consolidation scope, accounting framework if disclosed, currency, and scale.

Normalisation must preserve distinctions such as parent-only versus consolidated; continuing versus discontinued operations; audited versus reviewed versus unaudited; annual versus interim; restated comparative versus originally published; and gross versus net.

A restatement creates a new version linked to the superseded observation. It must not overwrite original source evidence. Judgement-based mapping decisions require review and documentation.

## 7. Validation and review

Validation is layered and versioned:

1. Structural: required fields, identifiers, date formats, units, currencies.
2. Domain: plausible period type, sign, frequency, and metric-specific constraints.
3. Cross-field: statement totals, cash-flow relationships, share-count consistency, and price-volume relationships where meaningful.
4. Temporal: duplicate periods, gaps, unexpected jumps, stale observations, out-of-order publication.
5. Cross-source: compare only when definitions, periods, units, and scopes are comparable.

A failed check creates a review item; it does not silently alter the source value. Tolerances must be metric-specific, documented, and versioned. Maker-checker review is required for material corrections and approvals. The preparer must not approve their own material correction.

## 8. Freshness and status labels

Expose latest source publication date, latest successful capture, and latest approved observation date separately. Use explicit states such as current, delayed, stale, suspended, incomplete, and unverified; define thresholds by source and frequency. Do not label data real-time unless the source contract and observed delivery support that claim.

## 9. Publication and redistribution gate

Before public display or export, verify that the source permits intended access, storage, derived use, display, and redistribution; required attribution and disclaimers are present; delays and limitations are visible; displayed series match approved observations; and calculations identify input observation versions and methodology version.

A public chart must not expose restricted raw data merely because it is technically easy to render. Rights permission is a release gate, not an engineering assumption.

## 10. Incident and correction handling

When a source is corrected, a parser is found to be wrong, or permission is withdrawn:

1. Suspend affected publication if material.
2. Preserve prior artifact, observation, and calculation lineage.
3. Create a correction/retraction event with reason and responsible reviewer.
4. Re-run dependent calculations from the corrected approved version.
5. Identify affected reports/exports where feasible.
6. Publish a correction note where users may have relied on the earlier result.

## 11. Release checklist

- [ ] Source register entry completed and rights reviewed.
- [ ] Stable issuer/security identifiers resolved.
- [ ] Raw artifact retained under an approved retention/access policy.
- [ ] Observation contract populated, including units and period semantics.
- [ ] Extraction and validation versions recorded.
- [ ] Exceptions reviewed; no unresolved critical failures.
- [ ] Approval recorded by an authorised reviewer.
- [ ] Publication permission and attribution confirmed.
- [ ] Freshness and limitations displayed.
- [ ] Downstream calculations reference immutable observation versions.

## 12. Implementation boundary

This document defines the target operating standard. It does not claim source ingestion, licensing, review workflow, or publication controls are already implemented. Approve the database model, permissions, retention, and user roles before production ingestion is enabled.
