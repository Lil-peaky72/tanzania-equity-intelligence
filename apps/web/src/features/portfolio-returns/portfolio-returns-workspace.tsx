"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import {
  Activity,
  ArrowLeft,
  CheckCircle2,
  Plus,
  ShieldCheck,
  Trash2,
  Wallet,
} from "lucide-react";
import { postPortfolioXirr } from "@/lib/calculation-api";
import {
  getSpreadsheetValue,
  type SpreadsheetRecord,
} from "@/components/spreadsheet-import";
import { SpreadsheetImport } from "@/components/spreadsheet-import-component";
import "./portfolio-returns.css";

interface CashFlowInput {
  flow_date: string;
  amount: string;
}

interface XirrResult {
  annualized_xirr: string;
  since_inception_return: string;
  elapsed_days: number;
  cash_flow_count: number;
  day_count_basis: number;
  method_version: string;
}

function percent(value: string): string {
  const number = Number(value);
  return Number.isFinite(number) ? `${(number * 100).toFixed(3)}%` : value;
}

export function PortfolioReturnsWorkspace() {
  const [cashFlows, setCashFlows] = useState<CashFlowInput[]>([
    { flow_date: "", amount: "" },
    { flow_date: "", amount: "" },
  ]);
  const [result, setResult] = useState<XirrResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function updateCashFlow(index: number, field: keyof CashFlowInput, value: string) {
    setCashFlows((current) =>
      current.map((flow, flowIndex) =>
        flowIndex === index ? { ...flow, [field]: value } : flow,
      ),
    );
  }

  function importCashFlows(records: SpreadsheetRecord[]) {
    const imported = records.map((record, index) => {
      const flow_date = getSpreadsheetValue(record, ["flow_date", "date", "cash_flow_date"]);
      const amount = getSpreadsheetValue(record, ["amount", "cash_flow", "net_amount"]);
      if (!flow_date || !amount) {
        throw new Error(`Row ${index + 1} needs flow_date and amount columns.`);
      }
      return { flow_date, amount };
    });
    setCashFlows(imported);
    setResult(null);
    setError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      const response = await postPortfolioXirr({
        cash_flows: cashFlows.map((flow) => ({
          flow_date: flow.flow_date,
          amount: flow.amount,
        })),
      });
      setResult(response.result);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "The return could not be calculated. Check the cash flows and try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="app-shell returns-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="TEI home">
          <div className="brand-mark" aria-hidden="true"><span /><span /><span /></div>
          <span className="brand-copy"><strong>TEI</strong><small>TANZANIA EQUITY INTELLIGENCE</small></span>
        </Link>
        <div className="workspace-switcher">
          <div className="workspace-icon"><Wallet size={17} /></div>
          <div><strong>Portfolio returns</strong><span>Money-weighted analysis</span></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Portfolio navigation">
          <Link className="nav-item" href="/"><ArrowLeft size={17} /><span>Overview</span></Link>
          <Link className="nav-item" href="/portfolio-risk"><ShieldCheck size={17} /><span>Portfolio risk</span></Link>
          <Link className="nav-item active" href="/portfolio-returns"><Activity size={17} /><span>Money-weighted return</span><span className="active-dot" /></Link>
        </nav>
        <div className="sidebar-bottom">
          <div className="integrity-mini"><div className="integrity-icon"><ShieldCheck size={17} /></div><div><strong>Evidence first</strong><span>Investor-perspective cash flows</span></div></div>
          <div className="sidebar-foot"><span>TEI FOUNDATION</span><span>DEVELOPMENT</span></div>
        </div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">Workspace</Link><span className="crumb-separator">/</span><strong>Portfolio returns</strong></div>
          <div className="topbar-actions"><div className="environment-pill"><span /> DEVELOPMENT</div><div className="avatar" aria-label="Guest workspace">G</div></div>
        </header>

        <div className="content returns-content">
          <section className="returns-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> PORTFOLIO PERFORMANCE</div>
              <h1>Money-weighted <em>returns.</em></h1>
              <p>Calculate annualized XIRR from dated investor cash flows, including intermediate contributions and distributions.</p>
            </div>
            <div className="returns-version"><span>METHOD VERSION</span><strong>XIRR · 1.0.0</strong><small>Actual days / 365</small></div>
          </section>

          <section className="returns-integrity">
            <ShieldCheck size={18} />
            <div><strong>Enter cash flows from the investor&apos;s perspective</strong><span>Contributions and purchases are negative. Distributions and final portfolio value are positive. Cash flows on the same date are aggregated before the return is solved.</span></div>
          </section>

          <div className="returns-layout">
            <section className="returns-panel">
              <div className="returns-panel-heading"><div><span className="returns-overline">CASH FLOW INPUTS</span><h2>Dated transactions</h2><p>Enter at least one investment and one terminal proceeds/value flow.</p></div><Activity size={19} /></div>
              <SpreadsheetImport
                title="Import dated investor cash flows"
                instructions="CSV or XLSX columns: flow_date and amount. Contributions are negative; proceeds are positive."
                onImport={importCashFlows}
              />
              <form onSubmit={handleSubmit}>
                <div className="returns-flow-list">
                  {cashFlows.map((flow, index) => (
                    <div className="returns-flow-row" key={index}>
                      <div className="returns-flow-index">S/N {String(index + 1).padStart(2, "0")}</div>
                      <label><span>Date</span><input type="date" value={flow.flow_date} onChange={(event) => updateCashFlow(index, "flow_date", event.target.value)} required /></label>
                      <label><span>Amount</span><input type="number" step="any" value={flow.amount} onChange={(event) => updateCashFlow(index, "amount", event.target.value)} placeholder="-1000000" required /></label>
                      <button className="returns-remove" type="button" aria-label={`Remove cash flow ${index + 1}`} onClick={() => setCashFlows((current) => current.length > 2 ? current.filter((_, flowIndex) => flowIndex !== index) : current)} disabled={cashFlows.length <= 2}><Trash2 size={15} /></button>
                    </div>
                  ))}
                </div>
                <div className="returns-form-actions">
                  <button className="returns-add" type="button" onClick={() => setCashFlows((current) => [...current, { flow_date: "", amount: "" }])}><Plus size={15} /> Add cash flow</button>
                  <button className="returns-submit" type="submit" disabled={loading}>{loading ? "Calculating…" : "Calculate XIRR"}</button>
                </div>
              </form>
              {error ? <div className="returns-error" role="alert">{error}</div> : null}
            </section>

            <aside className="returns-method-panel">
              <div className="returns-panel-heading"><div><span className="returns-overline">CALCULATION RULES</span><h2>Supported cash-flow pattern</h2></div><ShieldCheck size={19} /></div>
              <div className="returns-rule"><strong>1. Initial investment</strong><span>First net dated cash flow must be negative.</span></div>
              <div className="returns-rule"><strong>2. Intermediate flows</strong><span>Additional contributions or distributions are included on their actual dates.</span></div>
              <div className="returns-rule"><strong>3. Terminal value</strong><span>Final net dated cash flow must be positive.</span></div>
              <div className="returns-rule"><strong>4. Root selection</strong><span>Only conventional series with exactly one sign transition are accepted to avoid ambiguous multiple IRR roots.</span></div>
              <div className="returns-limit">The calculator does not connect to bank, broker or custody accounts and does not save transactions.</div>
            </aside>
          </div>

          {result ? (
            <section className="returns-results" aria-live="polite">
              <div className="returns-result-heading"><div><span className="returns-overline">CALCULATION OUTPUT</span><h2>Portfolio return result</h2><p>Method version {result.method_version} · {result.day_count_basis}-day basis</p></div><span className="returns-success"><CheckCircle2 size={14} /> CALCULATED</span></div>
              <div className="returns-result-grid">
                <article className="returns-primary-result"><span>ANNUALIZED MONEY-WEIGHTED RETURN</span><strong>{percent(result.annualized_xirr)}</strong><small>XIRR over {result.elapsed_days} elapsed calendar days</small></article>
                <article><span>SINCE-INCEPTION RETURN</span><strong>{percent(result.since_inception_return)}</strong><small>De-annualized cumulative return</small></article>
                <article><span>ELAPSED TIME</span><strong>{result.elapsed_days.toLocaleString("en-TZ")} days</strong><small>Actual calendar days</small></article>
                <article><span>NET DATED CASH FLOWS</span><strong>{result.cash_flow_count}</strong><small>After same-day aggregation and zero-net removal</small></article>
              </div>
            </section>
          ) : null}
        </div>
      </section>
    </main>
  );
}
