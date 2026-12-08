"use client";

import Link from "next/link";
import {
  Activity,
  ArrowLeft,
  ArrowUpRight,
  BarChart3,
  CheckCircle2,
  CircleAlert,
  Database,
  FileUp,
  Info,
  LockKeyhole,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import { useMemo, useState, type FormEvent } from "react";

type SeriesType =
  | "equity_daily_bar"
  | "index_daily_level"
  | "equity_market_cap"
  | "market_daily_summary";

type ImportResult = Record<string, unknown>;

const SERIES: Array<{ value: SeriesType; label: string; description: string; headers: string }> = [
  {
    value: "equity_daily_bar",
    label: "Daily equity bars",
    description: "OHLC prices, traded volume, turnover and deal count",
    headers: "instrument_code, trade_date, open_price, high_price, low_price, close_price, volume, turnover, deal_count, currency_code, source_record_reference",
  },
  {
    value: "index_daily_level",
    label: "Daily index levels",
    description: "Source-reported closing index levels",
    headers: "index_code, trade_date, close_level, currency_code, source_record_reference",
  },
  {
    value: "equity_market_cap",
    label: "Security market capitalisation",
    description: "Per-security market capitalisation snapshots",
    headers: "instrument_code, trade_date, market_cap, currency_code, source_record_reference",
  },
  {
    value: "market_daily_summary",
    label: "Market-wide daily summary",
    description: "Aggregate market capitalisation, turnover, volume and deals",
    headers: "trade_date, total_market_cap, domestic_market_cap, equity_turnover, equity_volume, equity_deal_count, currency_code, source_record_reference",
  },
];

function readError(payload: unknown, fallback: string): string {
  if (typeof payload === "object" && payload !== null && "detail" in payload) {
    const detail = (payload as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}

function displayResultValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return JSON.stringify(value, null, 2);
}

export function MarketIntelligenceWorkspace() {
  const [seriesType, setSeriesType] = useState<SeriesType>("equity_daily_bar");
  const [file, setFile] = useState<File | null>(null);
  const [accessToken, setAccessToken] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const selectedSeries = useMemo(
    () => SERIES.find((series) => series.value === seriesType) ?? SERIES[0],
    [seriesType],
  );

  function chooseFile(nextFile: File | null) {
    setFileError(null);
    setResult(null);
    setError(null);
    if (!nextFile) {
      setFile(null);
      return;
    }
    if (!nextFile.name.toLowerCase().endsWith(".csv")) {
      setFile(null);
      setFileError("Choose a .csv file. Other formats are not accepted.");
      return;
    }
    if (nextFile.size === 0) {
      setFile(null);
      setFileError("The selected CSV is empty.");
      return;
    }
    if (nextFile.size > 25 * 1024 * 1024) {
      setFile(null);
      setFileError("The CSV exceeds the 25 MiB server import limit.");
      return;
    }
    setFile(nextFile);
  }

  async function submitImport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || !accessToken.trim()) {
      setError("Select a CSV file and provide a current Supabase access token for a data-admin account.");
      return;
    }

    setIsUploading(true);
    setError(null);
    setResult(null);
    try {
      const query = new URLSearchParams({
        source_code: "DSE_OFFICIAL",
        series_type: seriesType,
        filename: file.name,
      });
      const response = await fetch(`/api/market-data/imports/csv?${query.toString()}`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken.trim()}`,
          "Content-Type": "text/csv",
        },
        body: file,
        cache: "no-store",
      });
      const responseText = await response.text();
      let payload: unknown;
      try {
        payload = responseText ? JSON.parse(responseText) : {};
      } catch {
        throw new Error("The import service returned an invalid response.");
      }
      if (!response.ok) {
        throw new Error(readError(payload, `CSV import failed (${response.status}).`));
      }
      if (typeof payload !== "object" || payload === null || Array.isArray(payload)) {
        throw new Error("The import service returned an unexpected result.");
      }
      setResult(payload as ImportResult);
      setFile(null);
      const input = document.getElementById("market-csv-file") as HTMLInputElement | null;
      if (input) input.value = "";
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "The CSV import could not be completed.");
    } finally {
      setAccessToken("");
      setIsUploading(false);
    }
  }

  return (
    <main className="app-shell market-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="TEI home">
          <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
          <span className="brand-copy"><strong>TEI</strong><small>TANZANIA EQUITY INTELLIGENCE</small></span>
        </Link>
        <div className="workspace-switcher">
          <div className="workspace-icon"><BarChart3 size={17} /></div>
          <div><strong>Market workspace</strong><span>DSE data governance</span></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Market workspace navigation">
          <Link className="nav-item" href="/"><Activity size={17} /><span>Overview</span></Link>
          <Link className="nav-item active" href="/market-intelligence"><BarChart3 size={17} /><span>Market intelligence</span><span className="active-dot" /></Link>
          <Link className="nav-item" href="/issuer-reports"><Database size={17} /><span>Company intelligence</span></Link>
        </nav>
        <div className="sidebar-bottom">
          <div className="integrity-mini">
            <div className="integrity-icon"><ShieldCheck size={17} /></div>
            <div><strong>Rights-first data</strong><span>Provenance before analytics</span></div>
          </div>
          <div className="sidebar-foot"><span>TEI FOUNDATION</span><span>DEVELOPMENT</span></div>
        </div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">Workspace</Link><span className="crumb-separator">/</span><strong>Market intelligence</strong></div>
          <div className="topbar-actions"><div className="environment-pill"><span /> DEVELOPMENT</div><div className="avatar" aria-label="Guest workspace">G</div></div>
        </header>

        <div className="content market-content">
          <div className="market-back"><Link href="/"><ArrowLeft size={14} /> Back to overview</Link></div>
          <section className="market-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> DAR ES SALAAM STOCK EXCHANGE</div>
              <h1>Market <em>intelligence.</em></h1>
              <p>Market-data intake, source rights, quality controls and verified coverage — without presenting unlicensed observations as market facts.</p>
            </div>
            <div className="market-status-card">
              <span>PRIMARY SOURCE</span><strong>DSE_OFFICIAL</strong>
              <small><CircleAlert size={12} /> Rights status: unassessed</small>
            </div>
          </section>

          <section className="market-rights-banner" aria-label="Market data rights restriction">
            <div className="market-rights-icon"><LockKeyhole size={18} /></div>
            <div>
              <strong>Market analytics are locked pending written source approval</strong>
              <p>DSE market-data rights remain unassessed. Imports are retained for controlled review only; the ingestion pipeline excludes this source from analytics until permitted uses are explicitly approved.</p>
            </div>
            <span className="market-rights-tag"><ShieldCheck size={14} /> RIGHTS GATE ACTIVE</span>
          </section>

          <section className="market-stat-grid" aria-label="Market data availability">
            <article className="market-stat-card"><span>VERIFIED SECURITIES</span><strong>—</strong><small>Reference master not populated</small></article>
            <article className="market-stat-card"><span>MARKET OBSERVATIONS</span><strong>—</strong><small>No analytics-eligible observations</small></article>
            <article className="market-stat-card"><span>INDEX HISTORY</span><strong>—</strong><small>No licensed series available</small></article>
            <article className="market-stat-card"><span>LAST VERIFIED SESSION</span><strong>—</strong><small>No approved market session</small></article>
          </section>

          <section className="market-section">
            <div className="market-section-heading">
              <div><div className="eyebrow">SOURCE GOVERNANCE</div><h2>Source and dataset register</h2><p>Coverage figures remain blank until a permitted source and verified observations exist.</p></div>
              <span className="market-source-chip">1 registered source · 4 series contracts</span>
            </div>
            <div className="market-panel market-source-panel">
              <div className="market-source-header"><div className="market-source-symbol">DSE</div><div className="market-source-copy"><strong>Dar es Salaam Stock Exchange</strong><span>Official market-data provider · source code DSE_OFFICIAL</span></div><span className="market-unassessed">UNASSESSED</span></div>
              <div className="market-source-grid">
                <div><span>Permitted uses</span><strong>Not approved</strong></div>
                <div><span>Analytics eligibility</span><strong>No</strong></div>
                <div><span>Redistribution</span><strong>Not approved</strong></div>
                <div><span>Historical data imported</span><strong>None in this release</strong></div>
              </div>
              <p className="market-source-note"><Info size={13} /> A CSV import does not grant a licence or change the source-rights status. Approval requires a separate documented governance decision.</p>
            </div>

            <div className="market-dataset-grid">
              {SERIES.map((series) => (
                <article className="market-dataset-card" key={series.value}>
                  <div className="market-dataset-top"><Database size={16} /><span>DATA CONTRACT</span></div>
                  <h3>{series.label}</h3>
                  <p>{series.description}</p>
                  <div className="market-dataset-bottom"><span>Coverage</span><strong>Not populated</strong></div>
                </article>
              ))}
            </div>
          </section>

          <section className="market-section">
            <div className="market-section-heading">
              <div><div className="eyebrow">CONTROLLED DATA INTAKE</div><h2>Import a source CSV</h2><p>For authorised data administrators only. The API validates the registered source, file hash, row keys and data fields.</p></div>
              <span className="market-source-chip"><UploadCloud size={13} /> 25 MiB maximum</span>
            </div>
            <div className="market-import-grid">
              <form className="market-panel market-import-form" onSubmit={submitImport}>
                <div className="market-panel-heading"><div><FileUp size={17} /><strong>New market-data import</strong></div><span>POST · CSV</span></div>
                <label className="market-field">
                  <span>Registered source</span>
                  <input value="DSE_OFFICIAL" readOnly aria-readonly="true" />
                </label>
                <label className="market-field">
                  <span>Dataset type</span>
                  <select value={seriesType} onChange={(event) => setSeriesType(event.target.value as SeriesType)}>
                    {SERIES.map((series) => <option key={series.value} value={series.value}>{series.label}</option>)}
                  </select>
                </label>
                <label className="market-field">
                  <span>CSV file</span>
                  <input id="market-csv-file" type="file" accept=".csv,text/csv" onChange={(event) => chooseFile(event.target.files?.[0] ?? null)} />
                </label>
                {file ? <p className="market-file-selected"><CheckCircle2 size={14} /> {file.name} · {(file.size / 1024).toFixed(1)} KiB</p> : <p className="market-field-hint">UTF-8 CSV · exact headers required · original file bytes are not retained by the current adapter</p>}
                {fileError ? <p className="market-error" role="alert">{fileError}</p> : null}
                <label className="market-field">
                  <span>Supabase access token <small>data_admin account</small></span>
                  <input type="password" autoComplete="off" value={accessToken} onChange={(event) => setAccessToken(event.target.value)} placeholder="Paste a current access token" />
                </label>
                <p className="market-token-note"><LockKeyhole size={12} /> Used for this request only. Never saved in browser storage and cleared after submission.</p>
                {error ? <p className="market-error" role="alert">{error}</p> : null}
                <button className="market-submit" type="submit" disabled={isUploading || !file || !accessToken.trim()}>
                  {isUploading ? <><Activity size={15} className="market-spinner" /> Importing and validating…</> : <><UploadCloud size={15} /> Submit controlled import</>}
                </button>
              </form>

              <aside className="market-panel market-import-guide">
                <div className="market-panel-heading"><div><Info size={17} /><strong>Required CSV structure</strong></div><span>SCHEMA GUIDE</span></div>
                <h3>{selectedSeries.label}</h3>
                <p>{selectedSeries.description}</p>
                <pre>{selectedSeries.headers}</pre>
                <div className="market-guide-rule"><ShieldCheck size={15} /><span>Rows are validated by the ingestion engine. Invalid rows are quarantined; duplicates are not overwritten.</span></div>
                <div className="market-guide-rule"><LockKeyhole size={15} /><span>Successful capture does not make data eligible for analytics while source rights remain unassessed.</span></div>
                <Link href="https://www.dse.co.tz/en/market-data-services/market-data/overview" target="_blank" rel="noreferrer">DSE market-data services <ArrowUpRight size={12} /></Link>
              </aside>
            </div>
            {result ? (
              <section className="market-panel market-result-panel" aria-live="polite">
                <div className="market-panel-heading"><div><CheckCircle2 size={17} /><strong>Import response received</strong></div><span>SERVER RESULT</span></div>
                <div className="market-result-grid">
                  {Object.entries(result).map(([key, value]) => (
                    <div key={key}><span>{key.replaceAll("_", " ")}</span><strong>{displayResultValue(value)}</strong></div>
                  ))}
                </div>
                <p className="market-result-warning">Review the server response and quarantine findings. This result does not approve source rights or enable public analytics.</p>
              </section>
            ) : null}
          </section>

          <section className="market-method-note">
            <div><ShieldCheck size={17} /></div>
            <div><strong>Data integrity rules</strong><p>Never infer prices, volumes, index values, market capitalisation, instrument terms or corporate-action adjustments. Every observation must carry its source record reference, capture context and permitted-use status before it can enter an analytics view.</p></div>
          </section>

          <footer className="page-footer"><span>© 2026 Tanzania Equity Intelligence</span><span><ShieldCheck size={13} /> Source rights · Provenance · Reproducible analytics</span><Link href="/">Overview <ArrowUpRight size={13} /></Link></footer>
        </div>
      </section>
    </main>
  );
}
