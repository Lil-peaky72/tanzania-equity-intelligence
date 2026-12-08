# PDF financial-statement text extraction

TEI now has a first browser-side PDF extraction path in the authenticated issuer-report workspace.

## Analyst workflow

1. Upload the original annual-report PDF to the report's evidence section.
2. Select that registered PDF evidence artifact in **PDF annual-report text extraction**.
3. Select the same original PDF from the device and choose the reporting scale.
4. The browser computes SHA-256 and refuses to parse a file that does not match the registered evidence hash.
5. PDF.js reads selectable text. Text fragments are grouped by vertical position and ordered by horizontal position to reconstruct statement rows.
6. Recognized financial concepts and numeric amounts are submitted as unreviewed candidates through the existing authenticated extraction-run and candidate APIs. PDF rows with more than one numeric amount after the label are skipped rather than guessing between current-year, comparative-year or note-reference figures.
7. Each candidate includes a PDF page and a short row excerpt as its source locator. Analysts must validate the amount, period, comparative column, currency and scale before independent review.

## Guardrails

- 25 MB PDF file limit for extraction; maximum 300 pages.
- The file must match the already registered evidence artifact's SHA-256.
- Supported concept aliases are shared with the structured CSV importer.
- The parser skips unrecognized labels and rows without numeric amounts.
- It never approves extracted values.
- The existing evidence artifact remains the provenance anchor; no PDF contents are sent to a third-party service.

## Limitations

- This extracts selectable text only. Image-only/scanned PDFs are not OCR'd.
- Table reconstruction is heuristic and may not preserve complex multi-column, rotated or multi-page tables.
- The PDF parser accepts a recognized row only when exactly one numeric amount follows the label. Rows with multiple numeric tokens are skipped for manual entry, reducing the risk of silently selecting a comparative-year or note-reference figure. A single numeric token can still be wrong or belong to a different period; verify against the original page.
- One report period, currency and scale apply to an import. Separate mixed-period or mixed-currency statements before extraction.
- It is an analyst-assisted first pass, not a substitute for human validation.

Robust table geometry, multi-year PDF column selection and server-side extraction remain future stages.
