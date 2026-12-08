# TEI Delivery Roadmap

The roadmap is gated by evidence and review, not by a fixed number of coding phases.

## Phase 1 — Foundation
- [x] Create separate TEI Supabase project
- [x] Create private GitHub repository
- [x] Establish project principles and architecture baseline
- [x] Document data provenance and financial calculation standards
- [x] Review architecture baseline and identify unresolved database decisions
- [x] Add initial web/API application scaffold and CI quality gates
- [x] Validate web lint, typecheck, production build and API tests in GitHub Actions
- [ ] Complete local laptop smoke test
- [ ] Approve initial database model before migrations

## Phase 2 — Data governance foundation
- [x] Implement immutable source-artifact metadata and extraction lineage
- [x] Implement immutable evidence and observation-candidate domain models
- [x] Require explicit missing-value reasons and preserve reported zero values
- [x] Add deterministic, versioned validation reports
- [x] Add domain-level human review and independent maker-checker transition rules
- [ ] Finalise issuer, security, source, observation, validation, review, and audit schema
- [ ] Approve roles, identity mapping, RLS, audit retention, and correction/version semantics
- [ ] Implement persistence, migrations, migration tests, and database security review

## Phase 3 — First vertical workflow
- [x] Implement an isolated frontend demonstration workspace for issuer report intake, extraction review, provenance, and validation (no API or persistence)
- [x] Add immutable, versioned correction revisions and revision-bound validation/review to the in-memory governance domain (no API or persistence)
- [x] Add in-memory application layer for report intake, evidence registration, extraction runs and candidate recording (no API, durable persistence or object storage); see [completion register](status/completion-register.md)
- Import one issuer annual report as preserved source evidence
- Extract a small, explicitly scoped set of statement values
- Run deterministic validation checks
- Route uncertain values to human review
- Approve selected values with full provenance
- Calculate a small set of ratios from approved values
- Produce a reproducible output with source references

## Phase 4 — Market intelligence
- [x] Assess DSE official data products and document acquisition / licensing gates
- [x] Build provenance-preserving CSV ingestion for OHLCV, volume, turnover and deals
- [x] Add index-level, per-security market-cap and market-wide summary ingestion
- [x] Add quarantine, duplicate detection, import hashes and transactional persistence
- [x] Gate analytics views on explicit source rights and permitted-use scope
- [ ] Obtain DSE historical-data access and written academic / display / redistribution permissions
- [ ] Populate historical DSE prices, volumes, turnover, indices and market capitalisation
- [ ] Add security master, corporate-action history and adjustment lineage
- [ ] Add freshness monitoring, reconciliation and scheduled ingestion

## Phase 5 — Financial laboratories
- [x] Equity valuation workspace connected to reproducible DCF API
- [x] Fixed-income workspace connected to bond price, YTM, duration/convexity/DV01 and credit-spread APIs
- [x] Portfolio risk and money-weighted return workspaces connected to calculation APIs
- [ ] Add authenticated persistence and saved workspaces where explicitly approved
- [ ] Complete independent calculation-engine verification across all modules

## Phase 6 — Academic research
- Reproducible datasets and transformations
- Descriptive statistics, regression, and hypothesis testing
- Exportable research outputs and methodology notes

## Phase 7 — Reliability and public release
- Security and access-control testing
- Performance baselines and optimisation
- Backup, recovery, observability, and incident procedures
- Accessibility and usability testing
- Data rights and publication review

## Release gate

No feature is considered complete until it has documented ownership, tested domain logic, input validation, appropriate access control, provenance where data is involved, and observable failure behaviour.
