"use client";

import { useState, type FormEvent } from "react";
import { Activity, Calculator } from "lucide-react";
import { postCalculation } from "@/lib/calculation-api";
import { ModelValidationPanel, type ModelValidationReport } from "@/components/model-validation-panel";
import "./portfolio-risk-validation-workbench.css";
import "./portfolio-risk-validation-workbench.css";

type PortfolioRiskResult = {
  expected_period_return: string;
  portfolio_variance: string;
  portfolio_standard_deviation: string;
  asset_weights: string[];
  asset_expected_returns: string[];
  marginal_risk_contributions: string[];
  component_risk_contributions: string[];
  percentage_risk_contributions: string[];
  covariance_matrix: string[][];
  method_version: string;
};

function parseSeries(raw: string): string[][] {
  return raw.split(/\n+/).map((line) => line.trim()).filter(Boolean).map((line) => {
    const values = line.split(/[\s,;]+/).map((value) => value.trim()).filter(Boolean);
    if (values.length < 2 || values.some((value) => !Number.isFinite(Number(value)))) {
      throw new Error("Each asset needs at least two valid decimal returns. Use one asset per line.");
    }
    return values;
  });
}

function format(value: string): string {
  const n = Number(value);
  return Number.isFinite(n) ? n.toLocaleString("en-TZ", { maximumFractionDigits: 6 }) : value;
}

export function PortfolioRiskValidationWorkbench() {
  const [returnsText, setReturnsText] = useState("");
  const [weightsText, setWeightsText] = useState("");
  const [result, setResult] = useState<PortfolioRiskResult | null>(null);
  const [report, setReport] = useState<ModelValidationReport | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function calculate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setResult(null);
    setReport(null);
    try {
      const assetReturns = parseSeries(returnsText);
      const weights = weightsText.split(/[\s,;]+/).map((value) => value.trim()).filter(Boolean);
      if (weights.length !== assetReturns.length || weights.some((value) => !Number.isFinite(Number(value)))) {
        throw new Error("Enter one decimal weight for each asset, in the same order as the return rows.");
      }
      setLoading(true);
      const response = await postCalculation<
        { asset_returns: string[][]; weights: string[] },
        PortfolioRiskResult
      >("portfolio/risk", { asset_returns: assetReturns, weights });
      setResult(response.result);
      setReport(response.validation_report ?? null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Portfolio risk calculation failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="portfolio-validation-workbench" aria-labelledby="portfolio-validation-title">
      <header className="pvw-heading">
        <div className="pvw-icon"><Activity size={18} /></div>
        <div>
          <span>QUANTITATIVE PORTFOLIO MODEL</span>
          <h2 id="portfolio-validation-title">Portfolio risk validation</h2>
          <p>Enter aligned periodic simple returns, one asset per line, and portfolio weights as decimal fractions.</p>
        </div>
      </header>
      <form className="pvw-form" onSubmit={calculate}>
        <label>
          <span>Asset returns (decimal fractions)</span>
          <textarea value={returnsText} onChange={(event) => setReturnsText(event.target.value)} rows={4} placeholder={"0.02, 0.01, -0.01, 0.03\n0.01, 0.02, 0.00, 0.02"} required />
          <small>Each line is one asset; all lines must have the same number of observations.</small>
        </label>
        <label>
          <span>Portfolio weights</span>
          <input value={weightsText} onChange={(event) => setWeightsText(event.target.value)} placeholder="0.60, 0.40" required />
          <small>Weights must match asset order and total 1.00 unless short selling is enabled by the model.</small>
        </label>
        <button type="submit" disabled={loading}>
          <Calculator size={16} /> {loading ? "Calculating…" : "Calculate and validate"}
        </button>
      </form>
      {error && <p className="pvw-error" role="alert">{error}</p>}
      {result && (
        <div className="pvw-results" aria-live="polite">
          <div className="pvw-metrics">
            <article><span>Expected period return</span><strong>{format(result.expected_period_return)}</strong></article>
            <article><span>Portfolio variance</span><strong>{format(result.portfolio_variance)}</strong></article>
            <article><span>Portfolio volatility</span><strong>{format(result.portfolio_standard_deviation)}</strong></article>
          </div>
          <ModelValidationPanel report={report} />
        </div>
      )}
    </section>
  );
}
