# TEI Database Architecture — Draft Proposal

**Status:** Draft for independent review; not approved for migration  
**Target:** Supabase PostgreSQL 17  
**Scope:** Data foundation and governance, not the full analytical schema

This document is a design proposal. It is deliberately not executable SQL. No tables should be created until the design is reviewed, security policies are tested, and the first migration plan is approved.

## 1. Design objectives

- Preserve source evidence and imported payloads without destructive edits.
- Make every accepted observation traceable to a source, location, extraction event, and reviewer decision.
- Distinguish facts reported by an issuer or market source from analyst assumptions and calculated outputs.
- Support multiple currencies, unit scales, reporting bases, periods, and market conventions.
- Keep domain boundaries understandable without premature microservices or generic polymorphic tables.
- Keep privileged writes server-side and enforce authorisation in PostgreSQL as well as the API.

## 2. Proposed logical domains

| Domain | Principal entities | Responsibility |
|---|---|---|
| Reference | exchanges, issuers, securities, currencies | Stable identifiers and instrument metadata |
| Sources | data_sources, source_documents, import_batches | Evidence origin and ingestion history |
| Raw ingestion | raw_records, extraction_runs | Immutable captured payloads and extraction lineage |
| Company data | reporting_periods, statement_concepts, statement_observations | Reported financial statement facts |
| Market data | trading_sessions, equity_price_observations, index_observations | Dated exchange observations |
| Corporate actions | corporate_actions, dividends | Events affecting securities and shareholder returns |
| Fixed income | bond_terms, bond_cashflows, bond_auction_results, bond_price_observations | Contractual and market bond data |
| Governance | validation_rules, validation_results, review_cases, review_decisions, correction_events | Quality checks and accountable approval |
| Identity | profiles, role_assignments | Application identity and authorisation |
| Audit | audit_events | Append-only record of sensitive actions |
| Research | research_datasets, dataset_memberships, model_runs, model_assumptions | Reproducible user research |

## 3. Core modelling decisions

### 3.1 Use explicit domain tables

Do not place every financial fact in one universal table with polymorphic `entity_type/entity_id` references. Such a design weakens foreign-key integrity and makes domain-specific constraints difficult.

Use separate typed observation tables for financial statements, equity prices, dividends, bond terms, and other distinct concepts. Share provenance and workflow primitives where their semantics are genuinely common.

### 3.2 Preserve three layers

1. **Raw evidence:** source document, raw payload, source location, retrieval time and ingestion metadata. Treat as immutable.
2. **Candidate observations:** normalised values with explicit units, currency, period, source link and validation results. Candidates are not automatically publishable.
3. **Approved facts and analytics:** only approved observations are exposed to approved analytical queries; calculations store method version and references to inputs/assumptions.

An approval event must not rewrite or erase raw evidence. A correction creates a new observation version or a superseding record and retains the prior record.

### 3.3 Provenance should be first-class

Every candidate observation should reference:
- a source document or source record;
- a source locator such as page, table, row, URL fragment, or exchange record identifier;
- an ingestion batch and extraction run where applicable;
- a currency, unit scale and measurement basis where relevant;
- the actor or process that submitted it.

For issuer financials, retain the exact reported label and map it to a controlled statement concept. Do not discard the original label.

### 3.4 Separate reported facts from assumptions and outputs

A reported historical revenue figure, an analyst forecast, and a DCF-derived terminal value are different semantic objects. They should not share an undifferentiated status or data table.

Research assumptions should include owner, model, effective date, rationale, units, and optional source. Calculated outputs should identify calculation version, input snapshot, timestamp, and warnings.

## 4. Initial entity relationship model

The diagram is conceptual and intentionally omits some columns and secondary relationships.

```mermaid
erDiagram
  ISSUER ||--o{ SECURITY : issues
  EXCHANGE ||--o{ SECURITY : lists
  ISSUER ||--o{ REPORTING_PERIOD : reports
  REPORTING_PERIOD ||--o{ STATEMENT_OBSERVATION : contains
  STATEMENT_CONCEPT ||--o{ STATEMENT_OBSERVATION : classifies
  SOURCE_DOCUMENT ||--o{ STATEMENT_OBSERVATION : supports
  DATA_SOURCE ||--o{ SOURCE_DOCUMENT : publishes
  IMPORT_BATCH ||--o{ RAW_RECORD : captures
  SOURCE_DOCUMENT ||--o{ RAW_RECORD : derives_from
  RAW_RECORD ||--o{ EXTRACTION_RUN : processed_by
  STATEMENT_OBSERVATION ||--o{ VALIDATION_RESULT : checked_by
  STATEMENT_OBSERVATION ||--o{ REVIEW_CASE : submitted_for
  REVIEW_CASE ||--o{ REVIEW_DECISION : receives
  SECURITY ||--o{ EQUITY_PRICE_OBSERVATION : has
  TRADING_SESSION ||--o{ EQUITY_PRICE_OBSERVATION : records
  SECURITY ||--o{ CORPORATE_ACTION : affected_by
  SECURITY ||--o| BOND_TERMS : may_have
  BOND_TERMS ||--o{ BOND_AUCTION_RESULT : auctioned_as
  BOND_TERMS ||--o{ BOND_PRICE_OBSERVATION : priced_as
  PROFILE ||--o{ ROLE_ASSIGNMENT : receives
  PROFILE ||--o{ AUDIT_EVENT : performs
```

## 5. Table-level proposal

The following are logical columns, not final SQL types. Exact enum strategy, precision, deletion rules, and naming conventions remain subject to review.

### Reference data

**issuers**
- `id` UUID primary key
- `legal_name`, `display_name`, `country_code`
- `registration_identifier` nullable and access-controlled if sensitive
- `created_at`, `updated_at`
- Unique constraints on stable external identifiers where verified.

**exchanges**
- `id`, `code`, `name`, `country_code`, `timezone`
- Unique `code`.

**securities**
- `id`, `issuer_id`, `exchange_id`, `symbol`, `isin` nullable
- `security_type`, `currency_code`, `listing_date`, `delisting_date`
- Do not assume a ticker is globally unique; scope uniqueness to exchange and effective listing identity.

**currencies**
- ISO currency code, display name, minor-unit metadata where applicable.
- Currency reference data should not imply that every market observation is denominated in the issuer's home currency.

### Sources and ingestion

**data_sources**
- `id`, `name`, `source_type`, `publisher`, `base_url`
- `terms_url`, `licence_status`, `redistribution_allowed`, `reviewed_at`
- Rights status must be explicit; unknown rights are not permission.

**source_documents**
- `id`, `data_source_id`, `document_type`, `title`, `published_at`
- `retrieved_at`, `storage_object_key`, `content_hash`, `mime_type`
- `issuer_id` nullable, `security_id` nullable, `document_metadata` JSONB
- Unique content hash within an appropriate source scope to detect duplicate files.

**import_batches**
- `id`, `data_source_id`, `started_at`, `completed_at`, `status`
- `initiated_by`, `adapter_name`, `adapter_version`, `summary`.

**raw_records**
- `id`, `import_batch_id`, `source_document_id` nullable
- `external_record_key`, `raw_payload` JSONB or immutable object reference
- `captured_at`, `payload_hash`, `source_locator`
- Unique idempotency key scoped to source/batch semantics.

**extraction_runs**
- `id`, `raw_record_id`, `extractor_name`, `extractor_version`
- `started_at`, `completed_at`, `status`, `output_payload`, `warnings`.

### Company financial statements

**reporting_periods**
- `id`, `issuer_id`, `period_start`, `period_end`
- `period_type` (annual, half-year, quarter, other)
- `reporting_basis` (consolidated, separate, other)
- `fiscal_year_label`, `published_at`, `created_at`
- Check `period_start <= period_end`; prevent duplicate issuer/period/basis combinations while allowing restatements to be modelled explicitly.

**statement_concepts**
- `id`, `statement_type`, `concept_code`, `canonical_label`
- `normal_balance`, `default_unit_type`, `description`
- Unique concept code within its taxonomy/version.

**statement_observations**
- `id`, `reporting_period_id`, `statement_concept_id`
- `reported_label`, `reported_value` NUMERIC, `currency_code`
- `unit_scale`, `measurement_basis`, `source_document_id`
- `source_locator`, `raw_record_id`, `supersedes_observation_id` nullable
- `submitted_by`, `submitted_at`
- Store sign conventions and scale explicitly. Do not encode unknown values as zero. Restatements must remain distinguishable from original published figures.

### Market data and corporate actions

**trading_sessions**
- `id`, `exchange_id`, `session_date`, `session_status`
- Unique `exchange_id + session_date`.

**equity_price_observations**
- `id`, `security_id`, `trading_session_id`, `price_type`
- `open_price`, `high_price`, `low_price`, `close_price`, `volume`, `turnover`
- `currency_code`, `source_document_id`, `source_locator`
- Preserve raw/unadjusted observations. Adjusted prices should be derived or separately versioned with a documented corporate-action methodology.

**corporate_actions**
- `id`, `security_id`, `action_type`, `announcement_date`
- `ex_date`, `record_date`, `payment_date`, `ratio_numerator`, `ratio_denominator`
- `cash_amount`, `currency_code`, `source_document_id`, `status`.

### Fixed income

**bond_terms**
- `id`, `security_id`, `issue_date`, `maturity_date`
- `face_value`, `currency_code`, `coupon_rate`, `coupon_frequency`
- `day_count_convention`, `business_day_convention`, `calendar_code`
- `settlement_convention`, `source_document_id`.
- Terms must be explicit per instrument; do not hard-code one universal 360/365 basis.

**bond_auction_results**
- `id`, `bond_terms_id`, `auction_date`, `settlement_date`
- `amount_offered`, `amount_tendered`, `amount_accepted`
- `weighted_average_yield`, `cutoff_yield`, `source_document_id`.

**bond_price_observations**
- `id`, `bond_terms_id`, `observation_date`, `price_type`
- `clean_price`, `accrued_interest`, `dirty_price`, `yield_to_maturity`
- `source_document_id`, `source_locator`, `yield_convention`.
- Auction yields and secondary-market yields must remain distinct.

### Validation, review and audit

**validation_rules**
- `id`, `rule_code`, `domain`, `version`, `description`, `severity`, `is_active`.

**validation_results**
- `id`, `observation_type`, `observation_id`, `validation_rule_id`
- `result`, `message`, `details` JSONB, `evaluated_at`, `rule_version`.
- The polymorphic observation pointer is a potential referential-integrity weakness. Prefer typed result tables or a common observation-submission parent if strict foreign keys are required.

**review_cases**
- `id`, `subject_type`, `subject_id`, `submitted_by`, `assigned_to`
- `state`, `priority`, `created_at`, `closed_at`.
- Evaluate a common submission parent to avoid polymorphic foreign keys.

**review_decisions**
- `id`, `review_case_id`, `reviewer_id`, `decision`
- `reason`, `decided_at`, `evidence` JSONB.
- Append decisions; do not update a previous decision to rewrite history.
- Enforce maker-checker rules server-side and in database policy/functions.

**correction_events**
- `id`, `observation_type`, `observation_id`, `prior_version_id`
- `replacement_version_id`, `reason`, `created_by`, `created_at`, `approved_by`.
- A typed correction model or shared versioned-submission parent should be selected before implementation.

**profiles / role_assignments**
- Map authenticated Supabase identities to application profiles and scoped roles.
- Do not store passwords or duplicate Supabase Auth credentials.
- Define role scope (global, issuer, dataset, or project) explicitly.

**audit_events**
- `id`, `actor_id`, `action`, `resource_type`, `resource_id`
- `occurred_at`, `request_id`, `before_snapshot`, `after_snapshot`, `metadata` JSONB.
- Append-only for application roles; restrict update/delete privileges.

## 6. Important unresolved modelling decision

A central choice remains: should all reviewable records be represented by a shared `observation_submissions` parent table, with typed child tables for statement, market, corporate-action and bond values? This improves referential integrity and generic review workflow, but adds joins and lifecycle complexity. Alternatively, use domain-specific review tables and duplicate a small amount of workflow structure.

This decision should be resolved before migrations. Avoid a generic `entity_type/entity_id` design without real foreign keys.

## 7. Security baseline

- Enable RLS on all user-facing tables.
- Deny anonymous writes by default.
- Keep raw ingestion, approval, correction, and audit operations behind server-side services or narrowly scoped database functions.
- Do not trust client-provided actor IDs; derive identity from authenticated server/database context.
- Use explicit role checks and prevent a submitter from approving their own material submission.
- Protect audit history from normal application update/delete operations.
- Store source documents in private storage buckets with metadata rows and scoped access policies.
- Test RLS using distinct contributor, reviewer, approver, research-user, and unauthenticated identities.
- Review whether public academic datasets require a separate publication layer rather than broad access to internal source tables.

## 8. Indexing and scale

Start with B-tree indexes aligned to actual query patterns:
- security + trading session/date for price history;
- issuer + period end for statements;
- source document and raw record foreign keys;
- workflow state + assignment + creation time for review queues;
- unique source/external-key combinations for ingestion idempotency.

Do not partition on day one. Measure row growth and query plans first. If market observations become large enough, evaluate time-based partitioning with retention, uniqueness, and foreign-key implications documented. JSONB should hold source-specific raw payloads, not replace typed columns used for filtering, joins, and calculations.

## 9. Migration order proposal

1. Reference codes: currencies, exchanges, issuers, securities.
2. Source registry, source documents, import batches, raw records.
3. Reporting periods, statement concepts, candidate statement observations.
4. Validation rules and validation results.
5. Review cases, append-only decisions, correction/version history.
6. Market sessions and equity observations.
7. Corporate actions and dividends.
8. Bond terms, auction results and bond market observations.
9. Profiles, role assignments and audit events, with RLS and permission tests.
10. Research datasets and calculation-run provenance.

The order may change after the shared submission/workflow decision and Supabase Auth/RLS design are resolved.

## 10. Approval gate

Before writing migrations, the team must approve:
- Common submission parent versus typed review workflows.
- Restatement and observation-version semantics.
- Exact source-document storage and licensing controls.
- Role scopes and maker-checker enforcement.
- Currency/unit conventions and statement concept taxonomy.
- Deletion/retention rules and audit immutability.
- RLS policy test matrix.

No production schema changes are authorised by this draft.
