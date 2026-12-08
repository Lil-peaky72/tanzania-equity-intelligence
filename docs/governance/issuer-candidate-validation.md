# Issuer candidate validation

The issuer-report application now has a deterministic structural validation
function for an individual observation candidate. It produces an immutable
`ValidationReport` with a versioned ruleset and timestamp; it does not mutate
the candidate, approve it, publish it, or write it into an approved dataset.

## Current rules

- Issuer code must match the registered report.
- Candidate period must not end after the report period. Earlier comparative
  periods remain valid.
- A supplied candidate currency must match the report reporting currency.
- Issuer-report candidates must carry a registered evidence-artifact ID and
  source-document SHA-256 digest.
- A candidate cannot be validated at a timestamp earlier than its submission.
- A missing numeric value is a warning, not an error, when its reason is
  recorded on the candidate.
- A second candidate for the same issuer, concept and period is an error that
  must be resolved before human review.

A zero numeric value is preserved and is not treated as missing.

## Deliberate limits

This ruleset checks structural consistency and provenance only. It does not
infer accounting meaning, restate comparative periods, convert currencies or
scales, assess source rights, or decide whether a reported amount is correct.
Those decisions require concept-specific methodology and evidence review.

A report with no errors is **not approved**. Human validation, independent
review, maker-checker enforcement, correction/revision history, approved-data
lineage and approved-only selection remain separate workflow steps. The
current in-memory workflow remains non-production until durable persistence,
authenticated HTTP integration, storage security and RLS are approved.
