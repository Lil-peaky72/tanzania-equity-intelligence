# TEI Governance and Data-Foundation Decision Register

**Status:** Open proposal; no production decisions are approved by this document.  
**Applies to:** Issuer-report workflow, evidence ingestion, market-data ingestion, persistence, identity, and publication.  
**Companion design:** [Database schema design proposal](schema-design-proposal.md).

This register converts unresolved architecture questions into decisions that can be reviewed and signed off. Recommendations are defaults for discussion, not authorisation to deploy. A decision becomes **Approved** only after the named accountable owner records an explicit approval and the supporting evidence is linked.

## Decision protocol

- Keep raw evidence immutable; corrections and restatements create new, linked versions.
- Unknown rights, scope, units, or reporting basis remain unknown; never infer permission or silently coerce data.
- Derive actor identity and permissions from trusted server-side authentication, not request payloads.
- Enforce authorisation in both application services and PostgreSQL RLS/constraints.
- No production migration, hosted Supabase change, storage-bucket change, secret rotation, or deployment is authorised by this register.
- Record the decision, approver, date, evidence, and any conditions before changing a status from **Open**.

## Open decisions

| ID | Decision required | Recommended default for review | Evidence / tests required before approval | Status |
|---|---|---|---|---|
| D-01 | Shared submission parent vs domain-specific review workflow | Use a shared, strongly typed submission parent only if every child has a real FK and clear lifecycle; otherwise retain typed review tables. Do not use unconstrained polymorphic IDs. | ERD with FK paths; maker-checker transition matrix; query and migration complexity comparison. | Open |
| D-02 | Observation corrections and issuer restatements | Keep analyst correction revisions distinct from issuer-published restatements. New versions supersede, never overwrite, prior observations. | Examples covering original, comparative, restated and corrected values; as-of selection tests; audit lineage. | Open |
| D-03 | Issuer statement concept taxonomy | Start with a versioned, explicit taxonomy and preserve each issuer's reported label alongside the mapped concept. Unmapped concepts remain pending, not guessed. | Crosswalk for the pilot issuers; sign/unit conventions; ambiguous-label review cases; taxonomy change policy. | Open |
| D-04 | Currency, scale and unit conventions | Store currency, scale, unit and measurement basis explicitly on each observation; prohibit implicit conversion or scale inference. | Tests for TZS thousands/millions, shares, percentages, per-share values, negative values and zero/missing distinction. | Open |
| D-05 | Identity and role scopes | Map Supabase Auth identities to application profiles; define scoped roles (global, issuer, dataset, project) and derive actor context server-side. Role names in the in-memory prototype are provisional. | Approved role matrix; separation-of-duties cases; authenticated-actor threat model; contributor/reviewer/admin/anonymous RLS tests. | Open |
| D-06 | Maker-checker enforcement | Submitters cannot approve their own material. Enforce the rule in service logic and database policy/functions, with an immutable decision record. | Positive and negative transition tests, concurrent approval tests, direct database/RLS tests. | Open |
| D-07 | Evidence storage, scanning and retention | Use a private bucket and opaque object keys; scan uploads before extraction; define region, retention, backup and deletion rules before production use. | Data classification; region and vendor review; malware scanning proof; signed-access policy; retention/legal review; restore test. | Open |
| D-08 | Source rights and redistribution | Default every source to **unassessed**. Record assessor, timestamp, terms/basis, permitted purpose, and redistribution status separately. Do not publish or ingest restricted data until rights are cleared. | Source-by-source rights register; terms snapshots/URLs; internal-use vs redistribution determination; counsel/owner sign-off where needed. | Open |
| D-09 | Market-data acquisition | Prefer official DSE/BoT/NBS or issuer channels, but do not scrape, store, redistribute, or publish until access method, licence, frequency and permitted use are documented. | Written access/rights evidence; field coverage; history depth; update frequency; correction policy; total cost. | Open |
| D-10 | Audit immutability and retention | Append-only audit events with actor, action, target, timestamp, correlation ID and before/after references; restrict update/delete to controlled retention operations. | Threat model; retention schedule; tamper-resistance controls; RLS/privilege tests; incident and export procedure. | Open |
| D-11 | Idempotency and concurrent writes | Require idempotency keys for externally retried write commands and optimistic concurrency/version checks for mutable workflow transitions. | Duplicate-request and race-condition tests; uniqueness constraints; retry semantics; conflict response contract. | Open |
| D-12 | Approved-data publication boundary | Keep research captures, candidates, and approved observations in separate states. Public/academic exports must select approved facts only and carry provenance and rights metadata. | End-to-end negative tests proving unreviewed data cannot reach published outputs; export access policy; publication checklist. | Open |

## Implementation gates

| Gate | Required decisions | Exit evidence | Not authorised by this gate |
|---|---|---|---|
| G-1: domain contract | D-01 to D-04, D-12 | Reviewed ERD and domain mapping; pilot report with source locators; deterministic validation and lineage tests. | Database migration or publication. |
| G-2: identity and governance | D-05, D-06, D-10 | Approved role matrix; authenticated actor dependency; maker-checker and RLS tests against distinct identities. | Production access changes. |
| G-3: ingestion and storage | D-07 to D-09, D-11 | Rights-cleared source register; private storage/scanning design; idempotency and retention tests. | Production ingestion or redistribution. |
| G-4: persistence approval | All relevant decisions | Signed ERD, migration plan, rollback plan, security review, backup/restore evidence, CI migration tests. | Applying migrations until separate explicit approval. |

## Decision record template

For each decision, append a dated entry containing:

- **Decision ID and outcome:**
- **Approver and accountable owner:**
- **Date and scope:**
- **Options considered and rationale:**
- **Evidence reviewed:**
- **Conditions, exceptions and review date:**
- **Related code, tests, migration or policy references:**

Until an entry is recorded, the status remains **Open**.