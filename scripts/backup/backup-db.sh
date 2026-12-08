#!/usr/bin/env bash
set -euo pipefail

: "${TEI_DATABASE_URL:?Set TEI_DATABASE_URL to the database being backed up}"
: "${AGE_RECIPIENT:?Set AGE_RECIPIENT to the approved age public recipient}"

command -v pg_dump >/dev/null || { echo "pg_dump is required" >&2; exit 1; }
command -v age >/dev/null || { echo "age is required" >&2; exit 1; }

umask 077
output_dir="${TEI_BACKUP_DIR:-./backups}"
mkdir -p "$output_dir"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
output_file="$output_dir/tei-postgres-$timestamp.dump.age"

# Stream the custom-format dump directly into encryption; never write plaintext.
pg_dump --format=custom --no-owner --no-acl "$TEI_DATABASE_URL" \
  | age --recipient "$AGE_RECIPIENT" --output "$output_file"

sha256sum "$output_file" > "$output_file.sha256"
chmod 600 "$output_file" "$output_file.sha256"
printf 'Encrypted database backup created: %s\n' "$output_file"
printf 'SHA-256 manifest: %s.sha256\n' "$output_file"
