# ADR-0001: Use a Modular Monolith

- **Status:** Accepted as the initial architecture
- **Date:** 2026-12-07
- **Decision owners:** TEI project maintainers

## Context

TEI spans market data, issuer research, financial calculations, data governance, and academic analysis. These domains need clear boundaries, but the initial project is being developed by a small team and must remain affordable and easy to operate.

## Decision

Start with a modular monolith: one web application, one API application, and a single dedicated PostgreSQL project, with explicit internal domain boundaries and versioned interfaces.

## Consequences

**Benefits**
- Lower deployment and operational complexity
- Easier local reasoning and end-to-end testing
- Clear domain ownership without premature distributed systems
- Ability to extract a module later when measured needs justify it

**Trade-offs**
- Requires discipline to prevent cross-module coupling
- Independent scaling of domains is limited initially
- A shared API deployment means releases are coordinated

## Revisit when

A domain has independently measured scaling, availability, security, deployment, or ownership requirements that cannot be handled adequately within the modular monolith.
