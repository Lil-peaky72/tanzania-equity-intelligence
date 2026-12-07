# TEI Delivery Roadmap

The roadmap is gated by evidence and review, not by a fixed number of coding phases.

## Phase 1 — Foundation
- [x] Create separate TEI Supabase project
- [x] Create private GitHub repository
- [x] Establish project principles and architecture baseline
- [x] Document data provenance and financial calculation standards
- [x] Review architecture baseline and identify unresolved database decisions
- [x] Add initial web/API application scaffold and CI quality gates
- [ ] Validate local web build, lint, API tests and CI on the feature branch
- [ ] Approve initial database model before migrations

## Phase 2 — Data governance foundation
- Design issuer, security, source, observation, validation, review, and audit entities
- Define roles and maker-checker permissions
- Implement immutable raw capture and versioned approved observations
- Add migration tests and database security review

## Phase 3 — First vertical workflow
- Import one issuer annual report as preserved source evidence
- Extract a small, explicitly scoped set of statement values
- Run deterministic validation checks
- Route uncertain values to human review
- Approve selected values with full provenance
- Calculate a small set of ratios from approved values
- Produce a reproducible output with source references

## Phase 4 — Market intelligence
- Assess DSE data access, frequency, rights, and historical coverage
- Build ingestion adapters and freshness monitoring
- Add prices, volumes, indices, and market summaries

## Phase 5 — Financial laboratories
- Equity valuation
- Fixed-income analytics
- Portfolio and risk analytics
- Financial-accuracy test suites for every calculation family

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
