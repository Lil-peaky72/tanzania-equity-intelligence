# Reproducible Academic Research Calculation Runs

The Academic Research Lab stores completed calculation snapshots separately from editable project revisions.

## Snapshot contents

Each immutable run records:
- Owning user and parent research project.
- Calculation identifier, methodology version, and calculation-engine version.
- Normalized input payload and explicit assumptions.
- Result payload and source references.
- Additional sample/provenance metadata.
- SHA-256 fingerprints for the normalized calculation inputs and result.
- Creation timestamp and optional idempotency key.

The SHA-256 input fingerprint is computed from canonical JSON (recursively sorted object keys) containing the calculation key, method version, engine version, inputs, and assumptions. The result fingerprint is computed from canonical JSON of the result payload. These fingerprints detect content changes; they are not digital signatures and do not prove source authenticity.

## Security and retention

- Supabase RLS restricts reads and inserts to the authenticated owner of the parent project.
- The composite foreign key prevents a run from being attached to a project owned by another user.
- Authenticated users receive SELECT and INSERT only; anonymous access is revoked.
- A database trigger rejects UPDATE and DELETE. Corrections are new runs, never edits.
- No service-role key is used by the web API.
- Issuer-governed market data and report workflows remain separate.

## API

- `POST /api/research-calculation-runs` saves a completed run snapshot.
- `GET /api/research-calculation-runs?projectId=<uuid>` lists up to 100 runs for a project.
- Both routes require the existing TEI authenticated session.
- The API validates object shapes, versions, UUIDs, payload size (1 MB), and computes fingerprints server-side.

## Replay limitation

A saved snapshot preserves the method and engine version labels plus the exact inputs and assumptions. Full replay is only possible while the corresponding versioned calculation implementation and source data remain available. This release does not claim to execute historical methods or retrieve external source datasets automatically.
