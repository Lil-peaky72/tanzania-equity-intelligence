# Financial Data Provenance and Quality Policy

**Status:** Baseline policy  
**Applies to:** Market observations, issuer financials, corporate actions, bond terms, macroeconomic series, and derived datasets

## 1. Evidence before publication

Every published financial observation must be traceable to an identifiable source. Record, as applicable:
- source organisation and document/page/table reference
- source URL or stored document identifier
- publication date and retrieval timestamp
- issuer/security and reporting or observation period
- original value, currency, scale/unit, and sign convention
- extraction method and transformation history
- validation status, reviewer, and review timestamp

## 2. Three logical data layers

### Raw evidence
Preserve the original document and captured value. Do not silently edit source evidence.

### Reviewed observations
Normalised values with explicit units, period, source links, validation results, and review state.

### Analytical outputs
Ratios, forecasts, yields, valuation outputs, and statistical results generated from approved observations and explicit model assumptions. Store calculation version and input references where reproducibility requires it.

## 3. Review states

- `pending`: captured but not yet reviewed
- `validated`: automated checks passed; awaiting or eligible for the defined human review
- `approved`: accepted for approved analytical use
- `rejected`: not suitable for use; retain rejection reason and evidence

A status is a workflow state, not a confidence percentage. The exact approval authority and maker-checker rules will be implemented with role-based access controls.

## 4. Automated checks

Checks should include:
- required fields and valid period boundaries
- currency, scale, and unit consistency
- duplicate source observations
- arithmetic relationships where applicable
- balance sheet identity and cash-flow reconciliation where source detail permits
- corporate-action and price-adjustment consistency
- bond cash-flow and date conventions
- outlier flags against historical values and peer context

An anomaly is a review signal, not automatic proof that a source value is wrong.

### Explicit unit interpretation

Issuer fact imports use a closed, explicit unit map. For a dataset whose declared
currency is `C`, the currently supported forms are `C billion`, `C million`,
`C per share`, and `percent`. Currency-bearing units must match the dataset
currency exactly. Unknown, ambiguous, padded, or mismatched unit strings are
rejected; they are never silently assigned a generic `units` scale.

Adding another unit or currency requires an explicit mapping and regression
tests against source-linked examples. Do not infer conversion factors or change
the reported numeric value during import. The captured value and reported unit
remain intact for review.

## 5. Corrections and auditability

Never overwrite an approved observation without retaining its prior state. A correction must record old and new values, reason, actor, timestamp, source evidence, and reviewer/approval where required.

## 6. Missing and conflicting information

- Missing values remain missing; do not silently substitute zero.
- Estimates and assumptions must be labelled separately from reported facts.
- Conflicting sources are retained with provenance and escalated for resolution.
- Rejected or pending values are excluded from approved analytical views.
- Any imputation used for a research method must be explicit, justified, and reproducible.

## 7. Source hierarchy and rights

Prefer primary sources: DSE, BoT, NBS, and issuer-published reports. Secondary sources may be used as corroboration and must be labelled. Verify terms of use, licensing, and redistribution rights before automated collection or public redistribution.

## 8. Human accountability

Automated extraction and validation assist reviewers; they do not certify financial truth. Material financial observations require a documented human review process before publication.
