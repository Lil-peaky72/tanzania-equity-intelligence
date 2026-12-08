# Phase 3 — Restatement, Revision and Point-in-Time Alignment

**Status:** Architecture clarification for review; not a database schema or migration authorization.  
**Applies to:** issuer-report evidence, observation approval, restatements and downstream research calculations.  
**Related design:** `phase-3-evidence-workflow-contract.md`, `phase-3-persistence-api-plan.md`, the issuer-restatement/point-in-time domain, and the research-quality/prediction-scoring methodology.

## 1. Purpose

The evidence-to-observation workflow must preserve three different kinds of change:

1. **Extraction:** what a parser or analyst initially read from a source artifact.
2. **Analyst correction:** a new normalized interpretation of the same reported information.
3. **Issuer restatement:** a later issuer publication that changes or republishes previously reported information.

These are not interchangeable. In particular, an issuer restatement must never be represented as an analyst correction, and an analyst correction must never overwrite the original extraction.

This document resolves the workflow terminology and sequencing only. It does not approve persistence tables, RLS policies, storage buckets, migrations, or production ingestion.

## 2. Canonical records and ownership

| Record/concept | What it represents | Mutability rule |
|---|---|---|
| Evidence artifact | Exact source document/file and retrieval metadata | Immutable bytes; a new file/version creates a new artifact |
| Extraction run | A particular extraction attempt and tool/version | Append-only |
| Extraction candidate | Original extracted text/value and source locator | Immutable |
| Observation identity | Stable issuer/concept/period/scope identity | Stable identity; not a mutable value |
| Observation revision | Analyst-normalized value and context for one observation identity | Immutable; correction creates a new revision |
| Correction event | Why a revision differs from its predecessor | Append-only |
| Issuer restatement | Issuer-published replacement/correction of an earlier reported item or report | Separate version chain; never an analyst edit |
| Validation run | Result of a named ruleset against one exact revision | Immutable and revision-specific |
| Review decision | Independent approval/rejection of one exact revision and validation result | Append-only |
| As-of snapshot | What was knowable/approved at a specified historical cutoff | Immutable snapshot or reproducible snapshot reference |
| Calculation run | Formula/model version and exact input revision references | Immutable result lineage |

The current approved observation pointer is a convenience for present-day reads. It is not a substitute for a historical as-of snapshot.

## 3. Separate analyst correction from issuer restatement

### Analyst correction

An analyst correction is an interpretation or data-entry correction to the extraction/normalization process. It must retain:

- the original extraction candidate and evidence artifact;
- the prior observation revision;
- the new revision and changed fields;
- actor, server timestamp and reason;
- validation and review results for the new revision.

The original revision remains available. A correction does not imply that the issuer changed its published report.

### Issuer restatement

An issuer restatement is a source-level event. It must retain:

- the newly published source artifact and its hash/version where retention is permitted;
- issuer, publication timestamp/date (or explicitly unknown), retrieval timestamp and source locator;
- the earlier report/period/item it relates to, where established;
- the issuer's stated reason or description, without analyst invention;
- the new extracted candidate and resulting observation revision;
- an explicit relationship to the prior issuer-reported version;
- independent validation and approval of the new observation revision.

A restatement does not erase the original report or the value previously approved from it. A later report may revise a prior fiscal period, but the historical value remains part of the information set available before that restatement was published.

## 4. Point-in-time selection

A point-in-time query must define its cutoff and selection semantics. It must not simply read the latest current-approved value.

At minimum, distinguish these timestamps:

- **Reporting period end:** the period the figure describes.
- **Source publication time:** when the issuer/source made the information publicly available; preserve unknown when not evidenced.
- **Retrieval time:** when TEI obtained the artifact or data.
- **Extraction time:** when a candidate was produced.
- **Revision time:** when an analyst correction/revision was recorded.
- **Validation time:** when the exact revision was checked.
- **Approval time:** when the exact revision was approved for analytical use.
- **Calculation time:** when a calculation was produced.

For an as-of cutoff, select only evidence and approved revisions whose required availability/approval conditions were satisfied by that cutoff. If source publication or historical availability cannot be established, mark the record as not point-in-time verified; do not infer a timestamp from the fiscal period end or retrieval time.

The selector must return enough metadata to explain why a revision was selected and why competing or later revisions were excluded.

## 5. Calculation lineage and restatement behavior

Every persisted research calculation should pin:

- calculation ID and creation timestamp;
- formula/model identifier and version;
- exact observation identity and revision IDs used;
- source artifact and evidence references;
- currency, unit, reporting period and consolidation/accounting basis;
- assumptions separated from reported facts;
- rounding and display policy;
- applicable as-of cutoff or explicit exploratory/current-data mode.

When a later issuer restatement is approved:

1. Keep the earlier calculation reproducible against its original revision IDs.
2. Make the newer approved revision available for current calculations.
3. Do not silently rewrite historical calculation outputs.
4. Offer a clearly labeled recalculation or restatement-impact comparison.
5. Record whether a historical research conclusion used the original or restated information set.

A calculation created with today's latest approved values must not be labeled point-in-time historical merely because its input reports refer to an old fiscal year.

## 6. Relationship to research claims and predictions

Research claims should reference their evidence artifact, source locator and applicable observation revision where numerical. Preserve publication time, retrieval time, approval time, rights status, verification state and any translation basis.

A registered prediction must freeze the information set available at registration, including the exact approved observation revisions and method versions used. A later restatement may be shown as a separate subsequent outcome/source update, but it must not leak backward into the original forecast information set.

A thesis or prediction may be updated only through a new version or linked record with an attributable reason. Do not retrospectively rewrite the original forecast.

## 7. Required state and query rules

- Only independently approved observation revisions are eligible for production research calculations.
- A current-approved pointer may move to a newly approved revision, but prior revisions remain queryable.
- An issuer restatement is a new source event and new evidence chain, not an in-place edit.
- An analyst correction is a new observation revision, not a new issuer publication.
- Validation and approval attach to an exact revision; changing the revision invalidates prior approval for the changed value.
- Rejected, superseded, unresolved and unscorable states remain visible with reasons.
- Source rights are checked separately for ingestion, retention, display, export and commercial use.
- Unknown timestamps, source relationships or accounting context remain unknown; they are never guessed.

## 8. Acceptance checks before persistence design is approved

1. Correcting an extracted value preserves the original candidate and creates a new analyst revision.
2. Receiving an issuer restatement preserves the original report and creates a distinct issuer-restatement link.
3. A restatement cannot be submitted through the analyst-correction pathway.
4. A correction cannot be represented as an issuer restatement without source evidence.
5. Approval is tied to the exact revision and validation run.
6. A current-approved pointer change does not alter a previously generated as-of snapshot.
7. An as-of query excludes information not available/approved by its cutoff and explains exclusions.
8. A later restatement does not alter the frozen inputs of a previously registered prediction or calculation.
9. A calculation can be reconstructed from exact input revision IDs and method version.
10. Missing publication timestamps or unresolved restatement relationships are surfaced as limitations, not silently inferred.

## 9. Explicit non-goals

This clarification does not select an OCR provider, define a final issuer/concept taxonomy, approve a PostgreSQL/Supabase schema, create RLS policies, authorize production storage or ingestion, or grant rights to redistribute issuer/DSE/BoT source material. Those decisions remain separate gates.

The implementation should remain a modular monolith with domain rules separated from HTTP, persistence and storage adapters. Do not introduce microservices or a message broker for this first vertical slice.
