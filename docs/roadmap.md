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
- [x] Apply the core, issuer-workflow, maker-checker, market-data, retention, and private-bucket migrations to the dedicated TEI Supabase project; verify RLS is enabled on public tables
- [ ] Complete independent security review of roles, policies, retention, and correction/version semantics before governed production use

## Phase 3 — First vertical workflow
- [x] Implement issuer-report domain and application services for report intake, evidence registration, manual extraction runs, and candidate recording
- [x] Add authenticated issuer-scoped HTTP routes and server-derived actor context
- [x] Add durable PostgreSQL workflow adapter with transaction-scoped writes and audit events
- [x] Add private Supabase evidence-storage adapter with SHA-256, private-bucket checks, and malware-scan fail-closed behavior
- [x] Add immutable candidate revisions, revision-bound validation, separate reviewer decisions, and approved-only observation retrieval
- [x] Connect the frontend issuer workspace to the authenticated API
- [x] Add liveness and dependency-readiness endpoints; absent infrastructure fails closed
- [ ] Review and approve issuer/observation schema, role mapping, RLS, audit and retention policy
- [x] Apply issuer-workflow migrations and provision the private evidence bucket in the TEI Supabase project
- [ ] Configure API database/service credentials, Auth users and issuer role grants, and a reachable malware scanner; verify in isolated staging
- [ ] Complete a staging end-to-end test from evidence upload through approval
- [ ] Import one issuer annual report as preserved source evidence and manually extract a scoped set of statement values
- [x] Connect approved observations to FCFF DCF with explicit concept mapping, revision-safe approved-fact selection, and source-hash lineage
- [ ] Connect approved observations to reproducible financial ratios and additional valuation models
- [ ] Implement automated document extraction and extraction-job lifecycle

See the [completion register](status/completion-register.md) for the verified implementation boundary and outstanding release gates.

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
- [x] Academic Research Lab authenticated sign-in and personal saved projects using existing workspace tables and RLS
- [ ] Add authenticated persistence to other financial workspaces where their ownership and data model are defined
- [x] Add independent formula benchmarks for CAPM, WACC, DCF, Gordon/multistage DDM, bond price/YTM, duration/convexity/DV01, portfolio stress, NPV/MIRR/XIRR, covariance/risk attribution, Markowitz global minimum variance and efficient frontier, benchmark beta/alpha, trading multiples, FX, liquidity, financial statements, earnings quality, and academic statistics
- [ ] Complete remaining independent audits for broader portfolio constraints, deeper edge cases, and any calculation family without a standalone reference benchmark

## Phase 6 — Academic research
- [ ] Build a reproducible dataset catalogue with source, rights, period, units, transformations, and version metadata
- [ ] Add reusable data-cleaning and transformation pipelines that preserve raw inputs
- [ ] Add descriptive statistics, regression, hypothesis testing, and diagnostic checks with method/version metadata
- [ ] Persist reproducible run snapshots containing normalized inputs, assumptions, outputs, method versions, and source lineage (schema review required before persistence migration)
- [ ] Add replay/verification of saved runs and clear handling for unavailable historical data or method versions
- [ ] Export research outputs to PDF, Excel, and Word with methodology and provenance appendices
- [ ] Add project search, sorting, comparisons, revision diffs, and collaboration/review workflows
- [ ] Add end-to-end tests for authentication, ownership isolation, save/load, revision history, and reproducibility using isolated test infrastructure

## Phase 7 — Reliability and public release
- Security and access-control testing
- Performance baselines and optimisation
- Backup, recovery, observability, and incident procedures
- Accessibility and usability testing
- Data rights and publication review

## Release gate

No feature is considered complete until it has documented ownership, tested domain logic, input validation, appropriate access control, provenance where data is involved, and observable failure behaviour.
