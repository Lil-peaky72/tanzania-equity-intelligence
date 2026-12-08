# Issuer restatements and point-in-time observations

## Purpose

TEI must preserve what an issuer originally reported while separately recording
a later issuer-published restatement. An issuer restatement is not the same as
an analyst correction. The former is supported by a new issuer source; the
latter is an analyst-authored revision to an extracted observation.

## Domain contract

- `ObservationCandidate` remains the immutable original submitted observation.
- `ObservationRevision` remains the analyst-correction mechanism.
- `IssuerRestatement` records a new issuer-published value, source reference,
  publication date, independent approval timestamp/actor, reason, sequence,
  and explicit link to the prior restatement.
- A restatement never overwrites the original candidate or an analyst revision.
- Values remain Decimal; null requires an explicit missing reason.

The new model is an in-memory domain contract only. It does not create database
tables, API routes, Supabase migrations, storage objects, or production data.

## Point-in-time selection

`select_observation_as_of` selects the latest restatement for which both the
issuer publication date and independent approval date are no later than the
requested as-of date. Otherwise it returns the original candidate, provided
the original observation was approved by that date.

This protects historical research from look-ahead bias: a valuation dated
before a restatement cannot silently consume the subsequently restated figure.
The returned snapshot includes the selected source reference, publication
date, approval timestamp, version kind and restatement ID.

The caller must supply the original approval timestamp and only restatements
that passed the existing independent review workflow. Persistence and
transactional enforcement remain future work.

## Deliberate limitations

- No automatic statement mapping, OCR, ingestion or DSE data access.
- No analyst correction is treated as an issuer restatement.
- No database schema or API endpoint is introduced.
- Comparative-period reclassification, accounting-policy changes, currency
  restatements and retrospective application may need richer event metadata.
- The selector does not decide whether a source is legally reusable; existing
  source-rights controls remain separate.
