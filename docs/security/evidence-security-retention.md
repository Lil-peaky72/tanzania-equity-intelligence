# Evidence security, scanning and retention controls

## Private object storage

Evidence is stored only in the configured Supabase Storage bucket. The adapter
rejects public buckets by querying bucket metadata before upload. Object keys
are opaque, never returned to clients, and path traversal is rejected. No
public object URL or signed download URL is exposed by the workflow API.

Required bucket configuration:
- Bucket name: `TEI_EVIDENCE_BUCKET` (default `tei-evidence-private`)
- Supabase bucket `public=false`
- No anonymous object read or write policy
- Only the server-side service identity can write; client access is mediated
  by the application authorization layer.

## Malware scanning

Uploads are disabled unless `TEI_CLAMD_HOST` is configured and a ClamAV
daemon is reachable over a private network. The adapter streams content using
ClamAV's INSTREAM protocol, caps content at the evidence size limit, and
accepts only the explicit `OK` verdict. An infected, unknown, malformed,
unreachable or timed-out scanner result rejects the upload. The scanner
service must be kept patched and signature updates monitored by the operator.

Environment configuration:
- `TEI_CLAMD_HOST`: private DNS name/IP of clamd
- `TEI_CLAMD_PORT`: optional, defaults to 3310
- `TEI_CLAMD_TIMEOUT_SECONDS`: optional, defaults to 15

No credentials or production secrets are introduced by this change. When
scanner configuration is absent, evidence uploads remain disabled.

## Retention

The additive migration creates an approved retention-policy registry, expiry
metadata, legal-hold metadata, and immutable retention decision events.
No default retention period is assumed. Existing and new evidence have no
purge expiry until an authorized policy is approved and explicitly assigned.

The migration does not delete objects and does not install a scheduled purge.
A later purge worker must:
1. select only expired objects with no legal hold;
2. verify the active policy and latest retention decision;
3. re-check the hold and expiry inside a database transaction;
4. delete the private object and verify the storage response;
5. only then record `purged_at` and an immutable audit event;
6. retain metadata, hashes and decision history unless a separate legal
   deletion requirement applies.

A legal hold always blocks purge. Releasing a hold requires a reason and
append-only event. No production migration or storage configuration was
applied by this PR.
