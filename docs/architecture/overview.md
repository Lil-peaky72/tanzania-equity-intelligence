# TEI System Architecture

**Status:** Proposed baseline, subject to review  
**Decision style:** Modular monolith with explicit domain boundaries

## 1. System context

TEI serves students, lecturers, and researchers studying Tanzanian capital markets. The platform combines sourced market and issuer information with deterministic financial analytics and academic research tools.

## 2. Logical components

| Component | Responsibility | Must not own |
|---|---|---|
| Web application | Presentation, navigation, user interaction | Financial formulas or privileged database access |
| API application | Authentication-aware application services, validation, orchestration | UI rendering |
| Market data | Exchange observations, trading sessions, indices | Issuer statement interpretation |
| Company intelligence | Issuers, securities, statements, ratios, peer analysis | Raw source-document mutation |
| Equity valuation | DCF, DDM, CAPM, WACC, multiples, scenarios | Fetching arbitrary unverified figures |
| Fixed income | Bond cash flows, pricing, yield, duration, convexity, DV01 | Equity valuation assumptions |
| Portfolio and risk | Returns, covariance, beta, risk statistics | Silent price adjustments |
| Academic research | Dataset preparation, descriptive statistics, regression, tests | Changing approved source observations |
| Data governance | Provenance, validation, review, correction history | Financial model presentation |

## 3. Deployment topology

- Web: Next.js application deployed independently on Vercel.
- API: FastAPI application deployed as a separate service.
- Persistence: dedicated Supabase PostgreSQL project for TEI.
- Source documents: storage design to be reviewed before enabling uploads.
- CI: GitHub Actions for formatting, static checks, unit tests, and migration validation.

The frontend communicates with the API through versioned contracts. Database access is centralised in server-side repositories/services. The browser must never receive a database service-role secret.

## 4. Dependency rules

1. UI components depend on application-facing contracts, not domain internals.
2. Domain modules do not import React, Next.js, FastAPI, or Supabase SDKs.
3. Financial calculations are pure functions wherever practical.
4. Data access is behind repositories or explicit adapters.
5. Cross-module calls use documented interfaces and typed inputs/outputs.
6. Shared packages contain stable contracts and utilities, not unrelated business logic.
7. External data providers are adapters; provider-specific formats do not leak into domain models.

## 5. Data lifecycle

`Source → Raw capture → Normalisation → Automated validation → Human review → Approved observation → Analytics`

Raw records and source documents are immutable evidence. A correction creates a new version or correction event; it does not erase the original. Rejected and pending records must not enter approved analytical datasets.

## 6. Reliability and performance

Performance targets will be baselined with representative data before being treated as commitments. Track:
- Core Web Vitals for key user journeys
- API p50/p95 latency by endpoint
- Database query latency and query plans
- Calculation runtime for representative valuation and risk workloads
- Error rate, availability, and ingestion freshness

Do not claim superiority over another platform until equivalent, reproducible tests have been performed.

## 7. Security boundaries

- Validate all external inputs at API boundaries.
- Apply least privilege to database roles and service credentials.
- Keep secrets in deployment secret stores.
- Enforce authorisation server-side; hiding UI controls is not access control.
- Record material administrative and data-review actions.
- Define retention and access controls before collecting personal or uploaded research data.

## 8. Architecture evolution

Start with one deployable API and clearly separated modules. Extract services only when measured scaling, security, deployment, or team-ownership needs justify the operational complexity.
