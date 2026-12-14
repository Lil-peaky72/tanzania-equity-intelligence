#!/usr/bin/env python3
"""Validate existing issuer research-capture JSON files for an isolated staging import.

This script is deliberately non-publishing: it creates pending candidates in
memory only and never changes approval, reviewer, or publication state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPOSITORY_ROOT / "apps" / "api"
sys.path.insert(0, str(API_ROOT))

from app.domains.governance.issuer_dataset_import import (  # noqa: E402
    IssuerDatasetImportError,
    import_issuer_financial_dataset,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default=str(REPOSITORY_ROOT / "data" / "reference"),
        help="Directory containing research-capture JSON files.",
    )
    parser.add_argument(
        "--output",
        help="Optional JSON summary output path.",
    )
    args = parser.parse_args()

    input_dir = Path(args.input)
    submitted_at = datetime.now(timezone.utc)
    retrieved_at = submitted_at
    summary = {
        "classification": "research_capture_not_approved_for_publication",
        "import_mode": "staging_validation_only",
        "approved_rows": 0,
        "accepted_files": 0,
        "rejected_files": 0,
        "accepted_candidates": 0,
        "quarantined_rows": 0,
        "duplicate_rows": 0,
        "conflicting_rows": 0,
        "files": [],
        "conflicts": [],
    }
    seen: dict[tuple[str, str, str], str] = {}

    files = sorted(input_dir.glob("*.json"))
    if not files:
        raise SystemExit(f"No JSON files found under {input_dir}")

    for path in files:
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        entry = {
            "path": str(path.relative_to(REPOSITORY_ROOT)),
            "sha256": digest,
            "status": "accepted",
            "candidate_count": 0,
            "error": None,
        }
        try:
            payload = json.loads(content)
            candidates = import_issuer_financial_dataset(
                payload,
                submitted_by="staging-import-validator",
                submitted_at=submitted_at,
                retrieved_at=retrieved_at,
            )
            entry["candidate_count"] = len(candidates)
            summary["accepted_candidates"] += len(candidates)

            for candidate in candidates:
                key = (
                    candidate.issuer_code,
                    candidate.period_end.isoformat(),
                    candidate.concept_code,
                )
                prior = seen.get(key)
                if prior is not None:
                    conflict = {
                        "key": [key[0], key[1], key[2]],
                        "first_file": prior,
                        "duplicate_file": entry["path"],
                    }
                    summary["conflicts"].append(conflict)
                    summary["conflicting_rows"] += 1
                else:
                    seen[key] = entry["path"]
        except (IssuerDatasetImportError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            entry["status"] = "rejected"
            entry["error"] = str(exc)
            summary["rejected_files"] += 1
            summary["quarantined_rows"] += entry["candidate_count"]
        else:
            summary["accepted_files"] += 1
        summary["files"].append(entry)

    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["rejected_files"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
