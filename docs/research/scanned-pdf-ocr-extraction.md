# Scanned annual-report PDF OCR

TEI's issuer-report workspace supports opt-in OCR for scanned pages using the open-source Tesseract.js engine in the analyst's browser.

## Workflow

1. Upload the original annual-report PDF as private report evidence.
2. Select that registered evidence artifact and the exact same local PDF file.
3. The browser verifies the selected file against the evidence SHA-256.
4. Enable **Run OCR on pages without extractable text**.
5. PDF.js renders pages with no recognized financial-statement rows; Tesseract.js performs English OCR locally in the browser.
6. Recognized labels and numeric values become unreviewed issuer-report candidates through the existing authenticated API. OCR candidates include the PDF page and recognized text excerpt.
7. The candidate records the OCR engine’s page-level confidence when Tesseract provides it; the review screen labels this as a page-level signal, not a row-level probability.
8. Use **View source page** to open the exact locally selected PDF at the cited page. The preview is temporary browser object-URL data and is not uploaded again. Verify the line item, comparative column, sign, currency and scale before validation or independent approval.

## Resource and privacy characteristics

- Uses open-source browser packages; no paid OCR API or additional service credentials.
- PDF parsing and OCR are performed on the user's device; document page images are not submitted to a third-party OCR endpoint.
- English language model and browser worker assets may need to be downloaded the first time; internet access is required for those assets unless the browser has cached them.
- OCR can be CPU- and memory-intensive. The existing 25 MB and 300-page limits apply.
- OCR is opt-in. Native selectable-text extraction remains the default.

## Current limitations

- OCR is applied only to pages where selectable text extraction did not already identify a recognized financial-statement row.
- English language only; multilingual reports and specialized financial notation may be misread.
- Table geometry and column alignment are not reconstructed reliably. Multi-year comparative columns may be confused, and the parser currently takes the last numeric amount following a recognized label.
- Tesseract page-level confidence is displayed as a quality signal, not as a probability that an individual extracted amount is correct. Native selectable-text extraction is deliberately labelled as unscored. No candidate is automatically rejected based on OCR confidence.
- The latest selected PDF is previewed locally at a candidate’s cited page. This preview is temporary and browser-session-only; it is not a permanent annotation or server-side page snapshot.
- Page-level OCR confidence cannot detect wrong-column selection, digit substitution, sign errors or incorrect financial concept mapping. Every value requires human source verification.
- OCR never approves observations; the existing validation and maker-checker workflow remains mandatory.

Future work: multi-column numeric alignment, multi-language support, progress reporting/cancellation and server-side OCR for institutional batch processing.
