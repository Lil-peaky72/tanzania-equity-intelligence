# Automated financial statement extraction

The authenticated issuer-report workspace supports a first deterministic extraction path for structured CSV exports.

## Workflow

1. Register the issuer report and upload the original CSV as evidence.
2. Open **Automated CSV statement extraction** and select the already registered CSV evidence artifact.
3. Select the CSV file to parse and its reporting scale (units, thousands, millions or billions).
4. TEI detects a description/line-item column and an amount/value column, maps recognized labels, records a `csv_import` extraction run and creates unreviewed candidates.
5. Candidates retain the CSV row number as a locator and the existing evidence artifact as source lineage.
6. Analysts validate and independently review candidates through the existing maker-checker workflow.

## Current deterministic concept mappings

Revenue; cost of sales; gross profit; operating profit; finance costs; profit before tax; income tax; net profit; total/current/non-current assets; total/current/non-current liabilities; total equity; cash and cash equivalents; operating/investing/financing cash flows; dividends paid; basic/diluted EPS; dividend per share.

Unknown labels and non-numeric rows are skipped rather than guessed. The import reports the number of skipped rows. Unmatched items can be entered through the existing manual candidate workflow.

## Important limitations

- This is a rule-based CSV importer, not machine learning.
- It does not extract text from PDF files or perform OCR on scanned annual reports.
- CSV header detection expects a distinct line-item/description column and amount/value column.
- The selected reporting scale is applied to every imported row. Confirm it against the source statement.
- The report's reporting currency and period are applied to all rows. Files containing multiple periods or currencies should be separated before import.
- Source values remain unapproved until the existing validation and independent review steps are completed.
- CSV evidence must already be uploaded and registered. Its rights status remains independently assessed.
- The extraction parser runs in the browser. The server stores the run and candidates using the existing authenticated workflow; no new database schema or production credentials are required.

PDF text extraction, table reconstruction, OCR, confidence scoring and server-side parser execution are future stages. Do not represent scanned-document OCR as available.
