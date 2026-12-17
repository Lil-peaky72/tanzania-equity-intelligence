"use client";

import { useMemo, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { Calculator, History, Scale, ShieldCheck } from "lucide-react";
import { postCalculation, type CalculationEnvelope, type CalculationPath } from "@/lib/calculation-api";
import { ddmRecommendationHandoff, saveRecommendationHandoff } from "@/features/recommendations/recommendation-handoff";
import "./valuation-studio.css";

type Method = "overview" | "ddm" | "relative" | "asset-based" | "irr" | "history" | "sensitivity";

type LastRecord = {
  calculationKey: string;
  methodVersion: string;
  engineVersion: string;
  input: Record<string, unknown>;
  assumptions: Record<string, unknown>;
  result: Record<string, unknown>;
  sourceReferences: unknown[];
  metadata: Record<string, unknown>;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function formatResult(value: unknown): string {
  if (typeof value === "string") {
    const numeric = Number(value);
    return Number.isFinite(numeric) ? new Intl.NumberFormat("en-TZ", { maximumFractionDigits: 6 }).format(numeric) : value;
  }
  if (typeof value === "number") return new Intl.NumberFormat("en-TZ", { maximumFractionDigits: 6 }).format(value);
  if (value === null) return "Undefined";
  return JSON.stringify(value);
}

export function ValuationStudioWorkspace() {
  const searchParams = useSearchParams();
  const requested = searchParams.get("method") as Method | null;
  const [method, setMethod] = useState<Method>(requested && ["ddm", "relative", "asset-based", "irr", "history", "sensitivity"].includes(requested) ? requested : "overview");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<unknown>(null);
  const [lastRecord, setLastRecord] = useState<LastRecord | null>(null);
  const [projectId, setProjectId] = useState("");
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);

  function remember(record: LastRecord) {
    setLastRecord(record);
  }

  async function run<TRequest extends object, TResult>(
    path: CalculationPath,
    input: TRequest,
  ) {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const envelope: CalculationEnvelope<TResult> = await postCalculation(path, input);
      setResult(envelope.result);
      return envelope;
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The valuation could not be completed.");
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function loadHistory(event?: FormEvent) {
    event?.preventDefault();
    if (!projectId.trim()) {
      setError("Enter a research project ID to load valuation history.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`/api/research-calculation-runs?projectId=${encodeURIComponent(projectId.trim())}`, { cache: "no-store" });
      const payload = await response.json() as { runs?: Array<Record<string, unknown>>; detail?: string };
      if (!response.ok) throw new Error(payload.detail || "Could not load valuation history.");
      setHistory(payload.runs ?? []);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load valuation history.");
    } finally {
      setBusy(false);
    }
  }

  async function saveRecord() {
    if (!lastRecord) {
      setError("Calculate a valuation before saving it.");
      return;
    }
    if (!projectId.trim()) {
      setError("Enter a research project ID before saving.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/research-calculation-runs", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ projectId: projectId.trim(), ...lastRecord }),
      });
      const payload = await response.json() as { detail?: string };
      if (!response.ok) throw new Error(payload.detail || "Could not save the valuation.");
      await loadHistory();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save the valuation.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDDM(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const model = String(data.get("model"));
    if (model === "gordon") {
      const envelope = await run("ddm/gordon-growth", {
        next_dividend_per_share: String(data.get("dividend")),
        cost_of_equity: String(data.get("ke")),
        perpetual_growth_rate: String(data.get("growth")),
      });
      if (envelope) remember({
        calculationKey: "ddm-gordon-growth",
        methodVersion: envelope.methodology_version,
        engineVersion: "tei-valuation-studio",
        input: { next_dividend_per_share: String(data.get("dividend")), cost_of_equity: String(data.get("ke")), perpetual_growth_rate: String(data.get("growth")) },
        assumptions: { valuation_model: "gordon_growth" },
        result: envelope.result as Record<string, unknown>,
        sourceReferences: [],
        metadata: { currency_code: String(data.get("currency") || "TZS"), issuer: String(data.get("issuer") || "") },
      });
      if (envelope) saveRecommendationHandoff(ddmRecommendationHandoff(
        envelope as CalculationEnvelope<{ value_per_share: string }>,
        {
          currencyCode: String(data.get("currency") || "TZS"),
          valuationDate: String(data.get("valuation_date") || new Date().toISOString().slice(0, 10)),
          sourceReference: `caller-supplied DDM assumptions; issuer ${String(data.get("issuer") || "not specified")}`,
        },
      ));
    } else {
      const dividends = String(data.get("dividends")).split(",").map(value => value.trim()).filter(Boolean);
      const envelope = await run("ddm/multistage", {
        forecast_dividends_per_share: dividends,
        cost_of_equity: String(data.get("ke")),
        terminal_growth_rate: String(data.get("growth")),
      });
      if (envelope) remember({
        calculationKey: "ddm-multistage",
        methodVersion: envelope.methodology_version,
        engineVersion: "tei-valuation-studio",
        input: { forecast_dividends_per_share: dividends, cost_of_equity: String(data.get("ke")), terminal_growth_rate: String(data.get("growth")) },
        assumptions: { valuation_model: "multistage" },
        result: envelope.result as Record<string, unknown>,
        sourceReferences: [],
        metadata: { currency_code: String(data.get("currency") || "TZS"), issuer: String(data.get("issuer") || "") },
      });
      if (envelope) saveRecommendationHandoff(ddmRecommendationHandoff(
        envelope as CalculationEnvelope<{ value_per_share: string }>,
        {
          currencyCode: String(data.get("currency") || "TZS"),
          valuationDate: String(data.get("valuation_date") || new Date().toISOString().slice(0, 10)),
          sourceReference: `caller-supplied multistage DDM assumptions; issuer ${String(data.get("issuer") || "not specified")}`,
        },
      ));
    }
  }

  async function handleRelative(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const input = {
      share_price: String(data.get("share_price")),
      diluted_shares: String(data.get("shares")),
      net_debt: String(data.get("net_debt")),
      revenue: String(data.get("revenue")),
      ebitda: String(data.get("ebitda")),
      net_income: String(data.get("net_income")),
      book_equity: String(data.get("book_equity")),
    };
    const envelope = await run("equity/trading-multiples", input);
    if (envelope) remember({
      calculationKey: "relative-trading-multiples",
      methodVersion: envelope.methodology_version,
      engineVersion: "tei-valuation-studio",
      input,
      assumptions: { valuation_model: "trading_multiples" },
      result: envelope.result as Record<string, unknown>,
      sourceReferences: [],
      metadata: { currency_code: String(data.get("currency") || "TZS"), issuer: String(data.get("issuer") || "") },
    });
  }

  async function handleAsset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const input = {
      total_assets: String(data.get("assets")),
      total_liabilities: String(data.get("liabilities")),
      preferred_claims: String(data.get("preferred") || "0"),
      non_controlling_interest: String(data.get("nci") || "0"),
      diluted_shares: String(data.get("shares")),
    };
    const envelope = await run("equity/asset-based", input);
    if (envelope) remember({
      calculationKey: "asset-based-net-asset-value",
      methodVersion: envelope.methodology_version,
      engineVersion: "tei-valuation-studio",
      input,
      assumptions: { valuation_model: "asset_based" },
      result: envelope.result as Record<string, unknown>,
      sourceReferences: [],
      metadata: { currency_code: String(data.get("currency") || "TZS"), issuer: String(data.get("issuer") || "") },
    });
  }

  async function handleIRR(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const initial = Number(data.get("initial"));
    const future = String(data.get("flows")).split(",").map(value => Number(value.trim())).filter(Number.isFinite);
    const dividends = String(data.get("dividends")).split(",").map(value => Number(value.trim())).filter(Number.isFinite);
    const proceeds = Number(data.get("proceeds"));
    const years = Number(data.get("years"));
    const valuationDate = String(data.get("valuation_date"));
    if (!Number.isFinite(initial) || initial <= 0 || !Number.isFinite(proceeds) || proceeds < 0 || !Number.isFinite(years) || years < 1) {
      setError("Enter a positive initial investment and holding period, and non-negative selling proceeds.");
      return;
    }
    const base = new Date(`${valuationDate}T00:00:00Z`);
    if (!Number.isFinite(base.getTime())) {
      setError("Enter a valid valuation date.");
      return;
    }
    const cashFlows: Array<{ flow_date: string; amount: string }> = [{ flow_date: valuationDate, amount: String(-initial) }];
    for (let period = 1; period <= years; period += 1) {
      const date = new Date(base);
      date.setUTCFullYear(date.getUTCFullYear() + period);
      const operatingFlow = future[period - 1] ?? 0;
      const dividend = dividends[period - 1] ?? 0;
      let amount = operatingFlow + dividend;
      if (period === years) amount += proceeds;
      cashFlows.push({ flow_date: date.toISOString().slice(0, 10), amount: String(amount) });
    }
    const envelope = await run("portfolio/xirr", { cash_flows: cashFlows });
    if (envelope) {
      const periodicCashFlows = [-initial, ...cashFlows.slice(1).map(item => Number(item.amount))];
      const npv = await run("capital-budgeting/npv", {
        cash_flows: periodicCashFlows.map(String),
        discount_rate: String(data.get("discount")),
      });
      remember({
        calculationKey: "valuation-irr-xirr",
        methodVersion: envelope.methodology_version,
        engineVersion: "tei-valuation-studio",
        input: { initial_investment: String(initial), future_cash_flows: future.map(String), dividend_payments: dividends.map(String), expected_selling_proceeds: String(proceeds), holding_period_years: String(years), valuation_date: valuationDate, discount_rate: String(data.get("discount")) },
        assumptions: { cash_flow_timeline: cashFlows, model: "xirr", irr_kind: "not_intrinsic_value" },
        result: { ...envelope.result as Record<string, unknown>, npv: npv?.result ?? null },
        sourceReferences: [],
        metadata: { currency_code: String(data.get("currency") || "TZS"), issuer: String(data.get("issuer") || "") },
      });
    }
  }

  async function handleSensitivity(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const model = String(data.get("model"));
    if (model === "ddm") {
      await run("ddm/gordon-growth/sensitivity", {
        next_dividend_per_share: String(data.get("dividend")),
        cost_of_equity_values: String(data.get("cost_values")).split(",").map(value => value.trim()).filter(Boolean),
        growth_rates: String(data.get("growth_values")).split(",").map(value => value.trim()).filter(Boolean),
      });
    } else {
      await run("dcf/sensitivity", {
        forecast_free_cash_flows: String(data.get("fcf")).split(",").map(value => value.trim()).filter(Boolean),
        wacc_values: String(data.get("cost_values")).split(",").map(value => value.trim()).filter(Boolean),
        terminal_growth_rates: String(data.get("growth_values")).split(",").map(value => value.trim()).filter(Boolean),
        net_debt: String(data.get("net_debt") || "0"),
        diluted_shares: String(data.get("shares") || "1"),
        other_claims: "0",
        non_operating_assets: "0",
      });
    }
  }

  const methods = useMemo(() => [
    ["overview", "Studio"],
    ["ddm", "DDM"],
    ["relative", "Relative"],
    ["asset-based", "Asset-Based"],
    ["irr", "IRR"],
    ["sensitivity", "Sensitivity"],
    ["history", "History"],
  ] as const, []);

  return (
    <main className="valuation-studio">
      <header className="valuation-studio-heading">
        <div><div className="valuation-studio-eyebrow"><ShieldCheck size={14} /> INTEGRATED VALUATION LABORATORY</div><h1>Valuation <em>Studio.</em></h1><p>Use TEI calculation engines with transparent assumptions and evidence.</p></div>
      </header>
      <nav className="valuation-studio-tabs" aria-label="Valuation methods">
        {methods.map(([key, label]) => <button key={key} type="button" className={method === key ? "active" : ""} onClick={() => setMethod(key)}>{label}</button>)}
      </nav>
      {error ? <div className="valuation-studio-error" role="alert">{error}</div> : null}

      {method === "overview" ? (
        <section className="valuation-method-grid">
          <button type="button" onClick={() => setMethod("ddm")}><Calculator size={22} /><strong>Dividend Discount Model</strong><span>Gordon growth and explicit dividend schedules</span></button>
          <button type="button" onClick={() => setMethod("relative")}><Scale size={22} /><strong>Relative Valuation</strong><span>P/E, P/B, P/S and comparable multiples</span></button>
          <button type="button" onClick={() => setMethod("asset-based")}><ShieldCheck size={22} /><strong>Asset-Based Valuation</strong><span>Transparent NAV-style equity value</span></button>
          <button type="button" onClick={() => setMethod("irr")}><Calculator size={22} /><strong>IRR &amp; NPV</strong><span>Investment cash-flow timeline and XIRR</span></button>
          <button type="button" onClick={() => setMethod("history")}><History size={22} /><strong>Valuation History</strong><span>Immutable, owner-scoped research snapshots</span></button>
        </section>
      ) : null}

      {method === "ddm" ? <form className="valuation-studio-form" onSubmit={handleDDM}>
        <h2>Dividend Discount Model</h2>
        <label>Issuer / security<input name="issuer" placeholder="Issuer or security" /></label>
        <label>Currency<input name="currency" defaultValue="TZS" pattern="[A-Z]{3}" /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        <label>Model<select name="model"><option value="gordon">Gordon growth</option><option value="multistage">Explicit / multistage</option></select></label>
        <label>Next dividend per share<input name="dividend" inputMode="decimal" defaultValue="100" /></label>
        <label>Explicit dividends, comma-separated<input name="dividends" inputMode="decimal" placeholder="100,110,121" /></label>
        <label>Cost of equity (Ke)<input name="ke" inputMode="decimal" defaultValue="0.12" /></label>
        <label>Growth rate<input name="growth" inputMode="decimal" defaultValue="0.04" /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate DDM"}</button>
      </form> : null}

      {method === "relative" ? <form className="valuation-studio-form" onSubmit={handleRelative}>
        <h2>Relative Valuation</h2>
        <label>Issuer / security<input name="issuer" placeholder="Issuer or security" /></label>
        <label>Currency<input name="currency" defaultValue="TZS" pattern="[A-Z]{3}" /></label>
        {["share_price","shares","net_debt","revenue","ebitda","net_income","book_equity"].map(name => <label key={name}>{name.replaceAll("_"," ").replace(/^\w/, char => char.toUpperCase())}<input name={name} inputMode="decimal" defaultValue={name === "net_debt" ? "0" : ""} required /></label>)}
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate multiples"}</button>
      </form> : null}

      {method === "asset-based" ? <form className="valuation-studio-form" onSubmit={handleAsset}>
        <h2>Asset-Based Valuation</h2>
        <label>Issuer / security<input name="issuer" placeholder="Issuer or security" /></label>
        <label>Currency<input name="currency" defaultValue="TZS" pattern="[A-Z]{3}" /></label>
        {["assets","liabilities","preferred","nci","shares"].map(name => <label key={name}>{name === "nci" ? "Non-controlling interest" : name.replace(/^\w/, char => char.toUpperCase())}<input name={name} inputMode="decimal" defaultValue={name === "assets" || name === "liabilities" || name === "shares" ? "" : "0"} required /></label>)}
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate NAV"}</button>
      </form> : null}

      {method === "irr" ? <form className="valuation-studio-form" onSubmit={handleIRR}>
        <h2>Internal Rate of Return</h2>
        <label>Issuer / security<input name="issuer" placeholder="Issuer or security" /></label>
        <label>Currency<input name="currency" defaultValue="TZS" pattern="[A-Z]{3}" /></label>
        <label>Initial investment<input name="initial" inputMode="decimal" required /></label>
        <label>Future cash flows, comma-separated<input name="flows" inputMode="decimal" placeholder="100,110,120" /></label>
        <label>Dividend payments, comma-separated<input name="dividends" inputMode="decimal" placeholder="5,5,5" /></label>
        <label>Expected selling proceeds<input name="proceeds" inputMode="decimal" required /></label>
        <label>Holding period (years)<input name="years" type="number" min="1" max="100" defaultValue="5" required /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        <label>NPV discount rate<input name="discount" inputMode="decimal" defaultValue="0.12" /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate IRR & NPV"}</button>
      </form> : null}

      {method === "sensitivity" ? <form className="valuation-studio-form" onSubmit={handleSensitivity}>
        <h2>Sensitivity &amp; Scenario Analysis</h2>
        <label>Model<select name="model"><option value="ddm">Gordon DDM</option><option value="dcf">DCF</option></select></label>
        <label>Dividend or terminal FCF, comma-separated<input name="dividend" inputMode="decimal" placeholder="DDM: 100" /><input name="fcf" inputMode="decimal" placeholder="DCF: 1200,1350,1500" /></label>
        <label>Cost/rate values, comma-separated<input name="cost_values" inputMode="decimal" defaultValue="0.10,0.12,0.14" /></label>
        <label>Growth values, comma-separated<input name="growth_values" inputMode="decimal" defaultValue="0.02,0.03,0.04" /></label>
        <label>Net debt<input name="net_debt" inputMode="decimal" defaultValue="0" /></label>
        <label>Diluted shares<input name="shares" inputMode="decimal" defaultValue="100" /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate sensitivity"}</button>
      </form> : null}

      {method === "history" ? <section className="valuation-history">
        <h2>Valuation History</h2>
        <form onSubmit={loadHistory}>
          <label>Research project ID<input value={projectId} onChange={event => setProjectId(event.target.value)} placeholder="UUID" /></label>
          <button type="submit" disabled={busy}>Load history</button>
          <button type="button" onClick={saveRecord} disabled={busy || !lastRecord}>Save last valuation</button>
        </form>
        {history.length ? <div className="valuation-history-list">{history.map(run => {
          const key = String(run.calculation_key ?? "valuation");
          return <article key={String(run.id)}><strong>{key}</strong><span>{String(run.created_at ?? "")}</span><code>{String(run.input_sha256 ?? "").slice(0, 16)}</code></article>;
        })}</div> : <p>No valuation snapshots loaded.</p>}
      </section> : null}

      {result !== null ? <section className="valuation-studio-result" aria-live="polite">
        <h2>Calculated result</h2>
        {isRecord(result) ? <dl>{Object.entries(result).map(([key, value]) => !Array.isArray(value) && !isRecord(value) ? <div key={key}><dt>{key.replaceAll("_"," ")}</dt><dd>{formatResult(value)}</dd></div> : null)}</dl> : <pre>{JSON.stringify(result, null, 2)}</pre>}
      </section> : null}
    </main>
  );
}
