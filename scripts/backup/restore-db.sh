#!/usr/bin/env bash
set -euo pipefail

: "${TEI_RESTORE_DATABASE_URL:?Set TEI_RESTORE_DATABASE_URL to an isolated restore target}"
: "${AGE_IDENTITY_FILE:?Set AGE_IDENTITY_FILE to the authorised decryption identity}"
: "${TEI_RESTORE_CONFIRMATION:?Set TEI_RESTORE_CONFIRMATION=ISOLATED_NON_PRODUCTION}"
if [[ "$TEI_RESTORE_CONFIRMATION" != "ISOLATED_NON_PRODUCTION" ]]; then
  echo "Restore requires explicit isolated non-production confirmation." >&2
  exit 1
fi
backup_file="${1:?Usage: restore-db.sh path/to/backup.dump.age}"

if [[ -n "${TEI_DATABASE_URL:-}" && "$TEI_RESTORE_DATABASE_URL" == "$TEI_DATABASE_URL" ]]; then
  echo "Refusing to restore onto the source database URL." >&2
  exit 1
fi

command -v pg_restore >/dev/null || { echo "pg_restore is required" >&2; exit 1; }
command -v age >/dev/null || { echo "age is required" >&2; exit 1; }
test -r "$backup_file" || { echo "Backup file is not readable" >&2; exit 1; }
test -r "$AGE_IDENTITY_FILE" || { echo "Age identity file is not readable" >&2; exit 1; }

if [[ -f "$backup_file.sha256" ]]; then
  sha256sum --check "$backup_file.sha256"
else
  echo "Missing checksum manifest; refusing restore." >&2
  exit 1
fi

# Explicit isolated restore target; stop on the first SQL/restore error.
age --decrypt --identity "$AGE_IDENTITY_FILE" "$backup_file" \
  | pg_restore --exit-on-error --clean --if-exists --no-owner --no-acl \
      --dbname "$TEI_RESTORE_DATABASE_URL"
echo "Database restore command completed. Run the post-restore verification checklist."
