# Phase 3 — Evidence-to-Observation Workflow Contract

**Status:** Design proposal; not an approved database schema or deployed API.  
**Scope:** First vertical workflow for issuer financial reports.  
**Implementation boundary:** Domain and API contract design only. No Supabase migration, production data, credentials, or frontend changes.  
**Alignment:** Read with [Phase 3 Restatement, Revision and Point-in-Time Alignment](./architecture/phase-3-restatement-point-in-time-alignment-v1.md).

## 1. Purpose

Define how a financial-statement figure moves from an issuer-published document to a reviewed observation that downstream TEI calculations may use.

The system must preserve the distinction between:

1. **Source evidence** — the original document and its retrieval metadata.
2. **Extraction output** — machine- or human-produced candidates with their original labels and locations.
3. **Analyst correction** — an explicitly attributed correction that never overwrites extraction output.
4. **Validation** — deterministic checks with a versioned ruleset.
5. **Independent review** — a maker-checker decision with named actors and timestamps.
6. **Approved observation** — the only state eligible for production research calculations.

A visually complete frontend or successful extraction is not evidence of approval.

## 2. Existing foundation

The Phase 2 domain already provides:

- `EvidenceArtifact`: document metadata, SHA-256, private storage key, source URL and rights status.
- `ExtractionRun`: method, extractor/version, actor, timestamps and outcome.
- `ObservationCandidate`: issuer, concept, period, decimal value, unit, currency, source locator and submitter.
- `ValidationReport`: versioned validation issues.
- `ReviewOutcome` and `ReviewDecision`: separate validation and final-review actors.

These are useful domain primitives. They are not yet a persistence model or a complete workflow API.

### Gaps to close before persistence

- The candidate model currently has one value field. It does not yet represent immutable extracted output and subsequent analyst corrections as separate revisions.
- A source locator is currently free text. It should become a structured locator where possible (page, table, row, column, cell or HTML selector), while retaining a human-readable description.
- The model does not yet capture statement type, accounting basis, consolidation scope, comparative-period status, or restatement linkage.
- Review outcomes are in-memory domain results; durable audit events and transactionally enforced transitions are not implemented.
- Actor identifiers are strings at the domain boundary. Production authorization must derive identity and role from authenticated server-side context, never request-body claims.
- The storage key is metadata only. Private object storage, upload scanning, signed access, retention and deletion policy remain to be designed.
- Rights status defaults to unassessed. Unassessed or restricted material must not be treated as cleared for redistribution.

These gaps must be addressed explicitly rather than hidden behind UI labels.

## 3. Canonical workflow

```text
Document submitted
  -> source metadata and rights assessment
  -> original file stored privately and hashed
  -> extraction run recorded
  -> extracted candidates retained unchanged
  -> analyst correction (optional, versioned)
  -> deterministic validation report
  -> independent validator review
  -> independent final reviewer decision
  -> approved observation version
  -> downstream calculations reference approved observation IDs
```

Every transition is attributable and timestamped. Failed or rejected work remains queryable for audit and must not be silently overwritten.

### State rules

| State | Meaning | Eligible for production calculations? |
|---|---|---:|
| received | Document metadata accepted; processing not complete | No |
| extracted | Candidate output recorded | No |
| corrected | Analyst-created revision exists | No |
| validated | Validation passed required blocking rules and validator recorded | No |
| approved | Independent final reviewer approved the exact candidate revision | Yes |
| rejected | Reviewer rejected with a reason | No |
| superseded | A later approved revision replaces this version for current use | No, historical only |
| failed | Upload, extraction or processing failed | No |

A warning may require acknowledgement or escalation according to a versioned policy. An error blocks approval. An informational issue does not itself block approval. Rules must never silently alter a reported value.

## 4. Immutable value and correction semantics

The data model should distinguish these records:

- **ExtractionCandidate**: exact extracted text, parsed decimal (if parseable), original reported label, extraction method/version, source artifact, structured locator and confidence metadata (if the extractor supplies it).
- **ObservationRevision**: normalized concept, normalized decimal or explicit missing value, unit, currency, period, statement context, author, timestamp and revision number.
- **CorrectionEvent**: prior revision ID, new revision ID, actor, timestamp, reason and changed fields.
- **ValidationRun**: exact revision ID, ruleset version, run timestamp and immutable issues.
- **ReviewEvent**: exact revision and validation run, actor, role at decision time, action, timestamp and reason.
- **ApprovedObservation**: a reference to the exact approved revision and review event; not a mutable copy of an untraceable number.

Do not use floating-point values for financial amounts. Persist and calculate decimal values with explicit precision and rounding policies. A value of zero is valid. A missing value is represented as null plus a controlled reason; it is never converted to zero.

A correction creates a new revision. It does not edit the original extraction candidate or erase prior revisions.

## 5. Minimum issuer-statement context

Before an observation can be approved, the workflow must be able to identify:

- issuer identifier;
- reporting period start and end;
- period type (annual, interim, quarter or other explicitly supported period);
- statement type (income statement, statement of financial position, cash flow or equity);
- consolidation scope (consolidated or separate);
- accounting basis/framework where reported;
- reported label and normalized concept code;
- exact value, currency, unit and scale;
- source artifact and precise locator;
- whether the value is current-period or comparative;
- whether the report is restated or superseded, where known.

Unknown context must be represented as unknown or unresolved, not guessed.

## 6. Proposed API boundary

The following routes are a design target, not claims that endpoints already exist.

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/v1/issuer-reports` | Create report intake metadata |
| POST | `/api/v1/issuer-reports/{report_id}/evidence` | Register uploaded source evidence |
| POST | `/api/v1/issuer-reports/{report_id}/extractions` | Start/record an extraction run |
| GET | `/api/v1/issuer-reports/{report_id}/candidates` | List extracted candidates and revisions |
| POST | `/api/v1/observations/{candidate_id}/revisions` | Create an analyst correction revision |
| POST | `/api/v1/observation-revisions/{revision_id}/validations` | Run a named validation ruleset |
| POST | `/api/v1/observation-revisions/{revision_id}/validation-review` | Record independent validation |
| POST | `/api/v1/observation-revisions/{revision_id}/decision` | Approve or reject as final reviewer |
| GET | `/api/v1/observations/{observation_id}/lineage` | Return full provenance and review history |

All mutating routes require authenticated identity, server-side authorization, schema validation, audit logging and idempotency protection where retries may duplicate work.

The API must not accept `submitted_by`, `validated_by`, `reviewer_id` or role claims as authoritative client input. Those values come from the authenticated principal and authorization service.

## 7. Authorization and separation of duties

Minimum roles to model (exact role names and grants require a separate security review):

- **Submitter / analyst:** create report intake, inspect extraction, propose revisions.
- **Validator:** validate and record the validation stage; cannot validate own submission.
- **Final reviewer:** approve or reject; cannot be submitter or validator for the same revision.
- **Data administrator:** manage controlled vocabularies and operational exceptions; cannot bypass maker-checker for approval.
- **Reader:** access only data cleared for the reader's scope.

Enforce separation of duties in the domain service and database transaction boundary. Hiding a button in the frontend is not authorization.

## 8. Evidence and source-rights controls

- Keep original source files in private object storage; do not expose raw storage keys.
- Calculate SHA-256 server-side after upload and verify size and media type.
- Store retrieval timestamp, source URL, publication date (if known), source name, title and rights assessment.
- Treat rights as `unassessed` until reviewed. Record who assessed rights, when, the evidence and any restrictions before redistribution or public display.
- Serve documents through short-lived, authorized access URLs after checking user permissions.
- Apply upload limits, MIME/content validation, malware scanning and safe PDF processing.
- Preserve source artifacts when an observation is rejected or superseded, subject to documented retention and legal requirements.

## 9. Validation policy

Validation is deterministic and versioned. Each result is tied to the exact observation revision.

Initial rule families:

1. **Structural:** period ordering, required context, currency/unit compatibility, decimal parseability.
2. **Provenance:** evidence artifact exists, source locator is present, source rights status is visible.
3. **Accounting consistency:** statement-specific subtotals and arithmetic checks where the required inputs exist.
4. **Comparative consistency:** period and comparative-column mapping, duplicate concept/period/scope checks.
5. **Plausibility:** sign, scale and magnitude warnings; never silently clamp or rewrite values.
6. **Restatement:** identify competing versions and require explicit supersession decisions.

A validation report records ruleset identifier/version, execution timestamp, exact revision ID, issue codes, severities and messages. A ruleset upgrade creates a new report; it does not rewrite an old one.

## 10. Audit and concurrency

Every state-changing action should create an append-only audit event containing:

- entity type and ID;
- event type;
- actor ID and effective role;
- server timestamp;
- request/correlation ID;
- prior and resulting state;
- referenced revision, validation and review IDs;
- reason/comment where required.

The final approval operation must execute transactionally: verify current revision, verify validation status, verify the validator/reviewer identities are distinct, verify no blocking errors, append the decision/audit event, and mark that exact revision approved. Use optimistic concurrency (revision/version token) so two reviewers cannot approve conflicting versions.

## 11. Downstream calculation contract

Financial calculations must consume approved observation IDs, not arbitrary frontend values or unreviewed extraction candidates.

Each calculation result should retain:

- formula and model version;
- input observation IDs and exact approved revision IDs;
- units/currency and period alignment;
- assumptions explicitly separated from reported facts;
- calculation timestamp and software version;
- rounding policy.

If an approved observation is later superseded, historical calculations remain reproducible against the prior revision; current calculations may use the replacement according to an explicit refresh policy.

## 12. Acceptance criteria for the first vertical slice

- [ ] An issuer report can be registered with source metadata.
- [ ] The original file is stored privately and its server-calculated hash is recorded.
- [ ] Rights status remains visibly unassessed until reviewed.
- [ ] An extraction run records method, version, actor and outcome.
- [ ] Extracted text/value and source locator remain unchanged after analyst correction.
- [ ] Corrections create a new, attributable revision with a reason.
- [ ] Zero is preserved as zero; missing values require a reason.
- [ ] Validation is deterministic, versioned and tied to a specific revision.
- [ ] A submitter cannot validate their own record.
- [ ] A validator cannot make the final decision.
- [ ] A reviewer cannot approve a revision with blocking errors.
- [ ] Rejection requires a reason.
- [ ] Every transition is auditable and safe under concurrent requests.
- [ ] Only approved revisions are returned by the production-observation query.
- [ ] At least one ratio calculation can be reproduced from approved input IDs and an explicit formula version.

## 13. Explicit non-goals for this design step

- No Supabase schema or migration is approved by this document.
- No production storage bucket, policy, secret or credential is created or changed.
- No public redistribution rights are assumed for issuer, DSE, BoT or other source material.
- No OCR vendor or extraction model is selected.
- No financial values are invented or represented as verified.
- No automatic approval or direct publication from extraction is permitted.

## 14. Decisions required before database implementation

1. Final issuer/security identity model and stable identifiers.
2. Controlled statement concepts and mapping/versioning policy.
3. Reporting-period and restatement semantics.
4. Authentication provider, role model and identity mapping.
5. Supabase RLS strategy and service-role boundary.
6. Private evidence storage, malware scanning, retention and access policy.
7. Audit retention, correction history and concurrency strategy.
8. Source licensing and redistribution rules.

Only after these decisions are reviewed should the design be translated into migrations and persistence adapters.


## 15. Cross-document restatement and point-in-time alignment

The canonical distinction between analyst corrections, issuer-published restatements, current-approved pointers and historical as-of snapshots is defined in [Phase 3 Restatement, Revision and Point-in-Time Alignment](./architecture/phase-3-restatement-point-in-time-alignment-v1.md). That document is authoritative for those terms and query semantics.

In particular:
- an analyst correction creates an immutable `ObservationRevision`;
- an issuer restatement creates a separate source-level version chain and evidence artifact;
- a current-approved pointer is not a historical as-of snapshot;
- publication, retrieval, extraction, revision, validation, approval and calculation timestamps remain distinct;
- calculations and registered predictions pin exact approved revision IDs and method versions.

Do not collapse these records into one mutable observation row or treat a later restatement as an analyst edit.
