"use client";

import Link from "next/link";
import { useState, type FormEvent, type MouseEvent as ReactMouseEvent } from "react";
import {
  ArrowLeft,
  ArrowUpRight,
  BarChart3,
  CheckCircle2,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { postEquityLiquidity, type EquityLiquidityResult } from "@/lib/calculation-api";
import {
  getSpreadsheetValue,
  type SpreadsheetRecord,
} from "@/components/spreadsheet-import";
import { SpreadsheetImport } from "@/components/spreadsheet-import-component";
import {
  liquidityRecommendationHandoff,
  saveRecommendationHandoff,
} from "@/features/recommendations/recommendation-handoff";
import "./equity-liquidity.css";

interface ObservationInput {
  session_date: string;
  simple_return: string;
  traded_value: string;
  traded_volume: string;
}

function formatMoney(value: string | null, currency = "TZS"): string {
  if (value === null) return "Unavailable";
  const amount = Number(value);
  return Number.isFinite(amount)
    ? `${currency} ${new Intl.NumberFormat("en-TZ", { maximumFractionDigits: 2 }).format(amount)}`
    : value;
}

function formatPercent(value: string | null): string {
  if (value === null) return "Not supplied";
  const amount = Number(value);
  return Number.isFinite(amount) ? `${(amount * 100).toFixed(3)}%` : value;
}

export function EquityLiquidityWorkspace() {
  const [observations, setObservations] = useState<ObservationInput[]>([
    { session_date: "", simple_return: "", traded_value: "", traded_volume: "" },
  ]);
  const [sharesOutstanding, setSharesOutstanding] = useState("");
  const [result, setResult] = useState<EquityLiquidityResult | null>(null);
  const [calculatedAt, setCalculatedAt] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function updateObservation(index: number, field: keyof ObservationInput, value: string) {
    setObservations((current) =>
      current.map((item, itemIndex) =>
        itemIndex === index ? { ...item, [field]: value } : item,
      ),
    );
  }

  function importObservations(records: SpreadsheetRecord[]) {
    const imported = records.map((record, index) => {
      const session_date = getSpreadsheetValue(record, ["session_date", "date", "trade_date"]);
      const simple_return = getSpreadsheetValue(record, ["simple_return", "return", "daily_return"]);
      const traded_value = getSpreadsheetValue(record, ["traded_value", "turnover", "value"]);
      const traded_volume = getSpreadsheetValue(record, ["traded_volume", "volume"]);
      if (!session_date || !simple_return || !traded_value || !traded_volume) {
        throw new Error(
          `Row ${index + 1} needs session_date, simple_return, traded_value and traded_volume.`,
        );
      }
      return { session_date, simple_return, traded_value, traded_volume };
    });
    setObservations(imported);
    setResult(null);
    setError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      const input = {
        observations: observations.map((item) => ({
          session_date: item.session_date,
          simple_return: item.simple_return,
          traded_value: item.traded_value,
          traded_volume: item.traded_volume,
        })),
        ...(sharesOutstanding.trim()
          ? { shares_outstanding: sharesOutstanding.trim() }
          : {}),
      };
      const response = await postEquityLiquidity(input);
      setResult(response.result);
      setCalculatedAt(new Date().toISOString());
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Liquidity diagnostics could not be calculated. Check the observations and try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  const recommendationHref = result
    ? liquidityRecommendationHandoff(result, observations, calculatedAt)
    : null;

  function handoffToRecommendation(event: ReactMouseEvent<HTMLAnchorElement>) {
    if (!recommendationHref) return;
    try {
      saveRecommendationHandoff(recommendationHref);
    } catch {
      event.preventDefault();
      setError("Could not pass the liquidity output to this browser session. Check browser storage permissions and try again.");
    }
  }

  return (
    <main className="app-shell liquidity-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="TEI home">
          <div className="brand-mark" aria-hidden="true"><span /><span /><span /></div>
          <span className="brand-copy"><strong>TEI</strong><small>TANZANIA EQUITY INTELLIGENCE</small></span>
        </Link>
        <div className="workspace-switcher">
          <div className="workspace-icon"><BarChart3 size={17} /></div>
          <div><strong>Equity liquidity</strong><span>Observed-session diagnostics</span></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Equity research navigation">
          <Link className="nav-item" href="/"><ArrowLeft size={17} /><span>Overview</span></Link>
          <Link className="nav-item" href="/equity-valuation"><BarChart3 size={17} /><span>Equity valuation</span></Link>
          <Link className="nav-item active" href="/equity-liquidity"><ShieldCheck size={17} /><span>Liquidity diagnostics</span><span className="active-dot" /></Link>
        </nav>
        <div className="sidebar-bottom">
          <div className="integrity-mini"><div className="integrity-icon"><ShieldCheck size={17} /></div><div><strong>Evidence first</strong><span>Observed data only</span></div></div>
          <div className="sidebar-foot"><span>TEI FOUNDATION</span><span>DEVELOPMENT</span></div>
        </div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">Workspace</Link><span className="crumb-separator">/</span><strong>Equity liquidity</strong></div>
          <div className="topbar-actions"><div className="environment-pill"><span /> DEVELOPMENT</div><div className="avatar" aria-label="Guest workspace">G</div></div>
        </header>

        <div className="content liquidity-content">
          <section className="liquidity-heading">
            <div><div className="eyebrow"><span className="eyebrow-line" /> MARKET MICROSTRUCTURE</div><h1>Equity liquidity <em>diagnostics.</em></h1><p>Measure observed-session traded value, zero-trading frequency, Amihud illiquidity and average daily turnover.</p></div>
            <div className="liquidity-version"><span>METHOD VERSION</span><strong>LIQUIDITY · 1.0.0</strong><small>Observed inputs only</small></div>
          </section>

          <section className="liquidity-integrity">
            <ShieldCheck size={18} />
            <div><strong>No market data is fetched or inferred</strong><span>Enter observations from an approved source. Include every intended exchange session in chronological order, including explicit zero-trading sessions. A missing session is not a zero-trading day.</span></div>
          </section>

          <div className="liquidity-layout">
            <section className="liquidity-panel">
              <div className="liquidity-panel-heading"><div><span className="liquidity-overline">OBSERVATION INPUTS</span><h2>Exchange-session observations</h2><p>Use one currency, share unit and observation frequency throughout.</p></div><BarChart3 size={19} /></div>
              <SpreadsheetImport
                title="Import exchange-session observations"
                instructions="CSV or XLSX columns: session_date, simple_return, traded_value, traded_volume."
                onImport={importObservations}
              />
              <form onSubmit={handleSubmit}>
                <div className="liquidity-observation-list">
                  {observations.map((item, index) => (
                    <div className="liquidity-observation" key={index}>
                      <div className="liquidity-observation-top"><strong>S/N {String(index + 1).padStart(2, "0")} · Session</strong><button type="button" onClick={() => setObservations((current) => current.length > 1 ? current.filter((_, itemIndex) => itemIndex !== index) : current)} disabled={observations.length <= 1} aria-label={`Remove session ${index + 1}`}><Trash2 size={14} /></button></div>
                      <label><span>Session date</span><input type="date" value={item.session_date} onChange={(event) => updateObservation(index, "session_date", event.target.value)} required /></label>
                      <div className="liquidity-observation-grid">
                        <label><span>Simple return</span><input type="number" step="any" min="-1" value={item.simple_return} onChange={(event) => updateObservation(index, "simple_return", event.target.value)} placeholder="0.025" required /><small>Decimal fraction, e.g. 0.025 = 2.5%</small></label>
                        <label><span>Traded value (TZS)</span><input type="number" step="any" min="0" value={item.traded_value} onChange={(event) => updateObservation(index, "traded_value", event.target.value)} placeholder="2500000" required /></label>
                        <label><span>Traded volume (shares)</span><input type="number" step="any" min="0" value={item.traded_volume} onChange={(event) => updateObservation(index, "traded_volume", event.target.value)} placeholder="1500" required /></label>
                      </div>
                      <small className="liquidity-zero-note">For a zero-trading session, both traded value and volume must be 0.</small>
                    </div>
                  ))}
                </div>

                <label className="liquidity-shares-field"><span>Shares outstanding (optional)</span><input type="number" step="any" min="0" value={sharesOutstanding} onChange={(event) => setSharesOutstanding(event.target.value)} placeholder="Enter shares to calculate turnover" /><small>Must be on the same share basis as traded volume. Leave blank to omit turnover.</small></label>

                <div className="liquidity-form-actions">
                  <button className="liquidity-add" type="button" onClick={() => setObservations((current) => [...current, { session_date: "", simple_return: "", traded_value: "", traded_volume: "" }])}><Plus size={15} /> Add session</button>
                  <button className="liquidity-submit" type="submit" disabled={loading}>{loading ? "Calculating…" : "Calculate diagnostics"}</button>
                </div>
              </form>
              {error ? <div className="liquidity-error" role="alert">{error}</div> : null}
            </section>

            <aside className="liquidity-method-panel">
              <div className="liquidity-panel-heading"><div><span className="liquidity-overline">MEASUREMENT NOTES</span><h2>What is measured?</h2></div><ShieldCheck size={19} /></div>
              <div className="liquidity-rule"><strong>Amihud illiquidity</strong><span>Mean of absolute daily return divided by traded value in TZS millions, calculated on trading sessions only.</span></div>
              <div className="liquidity-rule"><strong>Zero-trading ratio</strong><span>Zero-value sessions divided by all supplied sessions, including explicit zero-trading observations.</span></div>
              <div className="liquidity-rule"><strong>Average daily turnover</strong><span>Mean daily traded volume divided by shares outstanding, including zero-volume sessions.</span></div>
              <div className="liquidity-limit">The module does not infer bid–ask spreads, market depth, free float, missing sessions or days-to-liquidate.</div>
            </aside>
          </div>

          {result ? (
            <section className="liquidity-results" aria-live="polite">
              <div className="liquidity-result-heading"><div><span className="liquidity-overline">CALCULATION OUTPUT</span><h2>Observed liquidity profile</h2><p>Method version {result.method_version} · {result.observation_count} supplied sessions</p></div><span className="liquidity-success"><CheckCircle2 size={14} /> CALCULATED</span></div>
              <div className="liquidity-result-grid">
                <article className="liquidity-primary-result"><span>ZERO-TRADING SESSION RATIO</span><strong>{formatPercent(result.zero_trading_day_ratio)}</strong><small>{result.zero_trading_day_count} zero-trading sessions out of {result.observation_count}</small></article>
                <article><span>AMIHUD ILLIQUIDITY / TZS MILLION</span><strong>{result.average_amihud_illiquidity_per_tzs_million === null ? "Unavailable" : Number(result.average_amihud_illiquidity_per_tzs_million).toPrecision(6)}</strong><small>Mean absolute return per TZS million traded</small></article>
                <article><span>AVERAGE DAILY TURNOVER</span><strong>{formatPercent(result.average_daily_turnover)}</strong><small>Requires shares outstanding</small></article>
                <article><span>TRADING DAYS</span><strong>{result.trading_day_count}</strong><small>Sessions with positive traded value</small></article>
                <article><span>TOTAL TRADED VALUE</span><strong>{formatMoney(result.total_traded_value)}</strong><small>Across all supplied sessions</small></article>
                <article><span>MEDIAN VALUE ON TRADING DAYS</span><strong>{formatMoney(result.median_traded_value_on_trading_days)}</strong><small>Zero-trading days excluded</small></article>
              </div>
              {recommendationHref ? (
                <div className="liquidity-recommendation-handoff">
                  <div><strong>Use this calculation in a recommendation</strong><span>Pass the measured liquidity metrics and session-date range. Select an authorized issuer report in the Recommendation Center.</span></div>
                  <Link href="/recommendations" onClick={handoffToRecommendation}>
                    Continue to recommendations <ArrowUpRight size={14} />
                  </Link>
                </div>
              ) : null}
            </section>
          ) : null}
        </div>
      </section>
    </main>
  );
}
