# Connecting the TEI web workspace to the calculation API

The portfolio-risk web workspace calls a same-origin Next.js route at
`/api/portfolio-risk/stress`. That route forwards the request to the stateless
FastAPI calculation service at `/api/v1/calculations/portfolio/stress`.

## Web deployment configuration

Set the server-side environment variable `TEI_API_BASE_URL` on the web
deployment to the origin of the FastAPI service, for example:

```text
TEI_API_BASE_URL=https://api.example.org
```

Do not add a trailing route path; the proxy appends the versioned endpoint.
This variable is server-side and must not use the `NEXT_PUBLIC_` prefix.

## Backend deployment requirements

Deploy the API from `apps/api` with the documented FastAPI startup command.
Before exposing the service publicly, put it behind a production gateway that
provides TLS, authentication/authorization appropriate to the deployment,
rate limiting, request-size limits and monitoring. The current calculation
routes are stateless and do not persist inputs or results.

## Data and demonstration limitations

The portfolio workspace currently uses a clearly labelled synthetic sample
portfolio. Its calculated stress result is real arithmetic applied to those
sample inputs, not observed holdings or DSE market history. The thesis ledger
workspace is also a browser-local demo using synthetic records. It is not a
multi-user persisted research ledger and must not be presented as one until
identity, authorization, evidence storage, audit transactions and persistence
are implemented and reviewed.

No market-data feed, Supabase schema, production secret or source-rights
configuration is changed by this integration.


## Calculation endpoint coverage

The versioned API now exposes the additional quantitative/research domains listed in the [Calculation API v1 Endpoint Catalogue](./calculation-api-v1-endpoint-catalog.md). The catalogue is the frontend integration reference for route names, input conventions, precision, limitations and features that are not yet server-backed.

A successful calculation response does not imply that its inputs or result have been saved. User-specific saved projects, identity, authorization, evidence storage and audit persistence remain separate application capabilities.


## Service credential

The web deployment must also set the server-side `TEI_API_SHARED_SECRET` to the same independently generated value configured on the FastAPI service. The existing portfolio proxy forwards it as `X-TEI-API-Key`. If either side is not configured, live calculation requests fail closed; no fallback demo result is returned by the proxy.

See [calculation API service authentication](../security/calculation-api-service-authentication.md). Do not use a `NEXT_PUBLIC_*` variable or expose the secret to browser code. This is not a replacement for per-user authentication or authorization.
