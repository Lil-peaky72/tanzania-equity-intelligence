# ADR-0002: Preserve Evidence and Separate Data States

- **Status:** Accepted as the initial data-governance decision
- **Date:** 2026-12-07
- **Decision owners:** TEI project maintainers

## Context

Financial analysis is only as reliable as its inputs. Imported reports may contain extraction errors, inconsistent units, conflicting disclosures, or revised figures. Silent corrections make academic results difficult to reproduce.

## Decision

Separate raw source evidence, reviewed observations, and analytical outputs. Preserve original source records. Require provenance and explicit review state for observations. Record corrections as auditable events or new versions rather than destructive updates.

## Consequences

- Approved analytical datasets can exclude pending and rejected observations.
- Every published value can be traced to its source and transformation history.
- Data review becomes an explicit workflow, not an informal manual edit.
- Storage and schema design must support versioning and audit history.
