# Investment Thesis and Prediction Ledger

## Purpose

The ledger provides an evidence-first workflow for investment research on
DSE-listed companies. It separates thesis judgment, evidence, predictions,
outcomes and process quality while preserving append-only audit history.

## Domain boundaries

- `apps/api/app/domains/governance/thesis.py` contains typed, immutable thesis,
  evidence, prediction, revision and decision models.
- `apps/api/app/domains/governance/thesis_ledger.py` contains authorisation,
  revision, evaluation and accountability rules.
- `apps/web/src/features/thesis-ledger` contains presentation-facing types,
  demo records, validation and dashboard calculations.
- React components do not contain domain permission or metric logic.

## Audit model

Thesis and evidence records are immutable domain models. Thesis revisions
store a timestamped snapshot and change summary. Prediction revisions store
the original registration and a replacement snapshot rather than silently
changing the target. Outcomes are evaluated into a new immutable copy and
cannot overwrite an existing outcome.

## Process and outcome

Process quality is recorded as an independent concept. Prediction hit rate is
reported only for evaluated predictions and includes sample size. A partially
confirmed prediction contributes to the outcome count separately from process
quality. Lucky or correct outcomes are not presented as evidence of sound
analysis.

## Data and persistence

The browser demonstration uses explicitly synthetic records and local storage.
It does not claim real market prices, issuer facts or filing data. No database
or Supabase migration is introduced; the repository does not yet have a
production persistence adapter for this domain.

## Tanzania and source conventions

Currency is explicit and must use an ISO three-letter code. Source publication
dates, retrieval timestamps and observation dates are separate fields. Evidence
requires an HTTP(S) URL or a document/reference locator. Source rights are never
assumed.

## Open-source references

The implementation was informed by the published source structure and licenses
of:

- `byteseek/Mira`: research routing, evidence posture and thesis-update discipline.
- `youngseongshin/thesis-investment-os`: process/result separation and
  prediction accountability.
- `darsimbam/portfolio-radar`: company monitoring and evidence/history workflows.
- `Hitheshkaranth/OpenTerminalUI`: research dossier and frozen-data disclosure
  concepts.

Repository licences were inspected before implementation. This implementation
does not copy source code or proprietary assets.
