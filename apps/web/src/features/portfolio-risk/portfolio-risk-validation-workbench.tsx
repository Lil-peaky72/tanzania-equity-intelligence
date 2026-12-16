"use client";

import { useState, type FormEvent } from "react";
import { Activity, Calculator } from "lucide-react";
import { postCalculation } from "@/lib/calculation-api";
import { ModelValidationPanel, type ModelValidationReport } from "@/components/model-validation-panel";
import {
  getSpreadsheetValue,
  type SpreadsheetRecord,
} from "@/components/spreadsheet-import";
import {
  SerialNumberedInputTable,
  SerialNumberedInputPreview,
  SpreadsheetImport,
} from "@/components/spreadsheet-import-component";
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

type EfficientFrontierPoint = {
  asset_ids: string[];
  weights: [string, string][];
  expected_return: string;
  target_return: string | null;
  standard_deviation: string;
};

type EfficientFrontierResult = {
  points: EfficientFrontierPoint[];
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

function formatPercent(value: string | null): string {
  if (value === null) return "—";
  const n = Number(value);
  return Number.isFinite(n) ? `${(n * 100).toLocaleString("en-TZ", { maximumFractionDigits: 4 })}%` : value;
}

export function PortfolioRiskValidationWorkbench() {
  const [returnsText, setReturnsText] = useState("");
  const [weightsText, setWeightsText] = useState("");
  const [assetIdsText, setAssetIdsText] = useState("");
  const [targetReturnsText, setTargetReturnsText] = useState("");
  const [result, setResult] = useState<PortfolioRiskResult | null>(null);
  const [report, setReport] = useState<ModelValidationReport | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [frontier, setFrontier] = useState<EfficientFrontierResult | null>(null);
  const [frontierError, setFrontierError] = useState("");
  const [frontierLoading, setFrontierLoading] = useState(false);
  const inputReturns = returnsText.split(/\n+/).map((line) => line.trim()).filter(Boolean)
    .map((line) => line.split(/[\s,;]+/).filter(Boolean));
  const inputWeights = weightsText.split(/[\s,;]+/).filter(Boolean);
  const inputAssetIds = assetIdsText.split(/[\n,;]+/).map((value) => value.trim()).filter(Boolean);
  const inputObservationCount = inputReturns.reduce(
    (maximum, row) => Math.max(maximum, row.length),
    0,
  );
  const inputPreviewHeaders = [
    "Asset",
    "Weight",
    ...Array.from({ length: inputObservationCount }, (_, index) => `Return ${index + 1}`),
  ];
  const inputPreviewRows = inputReturns.map((row, index) => [
    inputAssetIds[index] ?? `Asset ${index + 1}`,
    inputWeights[index] ?? "",
    ...row,
  ]);

  function importPortfolioReturns(records: SpreadsheetRecord[]) {
    const returnColumns = Object.keys(records[0] ?? {})
      .filter((key) => /^(return|period)_?\d+$/.test(key))
      .sort((left, right) => {
        const leftIndex = Number(left.match(/\d+$/)?.[0] ?? 0);
        const rightIndex = Number(right.match(/\d+$/)?.[0] ?? 0);
        return leftIndex - rightIndex;
      });
    if (returnColumns.length < 2) {
      throw new Error("Include at least two return columns, named return_1, return_2, and so on.");
    }
    const parsed = records.map((record, index) => {
      const assetId = getSpreadsheetValue(record, ["asset_id", "asset", "symbol"]);
      const weight = getSpreadsheetValue(record, ["weight", "portfolio_weight"]);
      const returns = returnColumns.map((column) => record[column] ?? "");
      if (!assetId || !weight || returns.some((value) => !value || !Number.isFinite(Number(value)))) {
        throw new Error(`Row ${index + 1} needs an asset_id, weight, and valid return values.`);
      }
      if (!Number.isFinite(Number(weight))) {
        throw new Error(`Row ${index + 1} has an invalid decimal portfolio weight.`);
      }
      return { assetId, weight, returns };
    });
    if (new Set(parsed.map((row) => row.assetId)).size !== parsed.length) {
      throw new Error("Asset identifiers must be unique.");
    }
    if (new Set(parsed.map((row) => row.returns.length)).size !== 1) {
      throw new Error("Each asset must have the same number of return observations.");
    }
    setAssetIdsText(parsed.map((row) => row.assetId).join("\n"));
    setWeightsText(parsed.map((row) => row.weight).join(", "));
    setReturnsText(parsed.map((row) => row.returns.join(", ")).join("\n"));
    setResult(null);
    setReport(null);
    setError("");
  }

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

  async function calculateFrontier(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFrontierError("");
    setFrontier(null);
    try {
      const assetReturns = parseSeries(returnsText);
      const enteredIds = assetIdsText.split(/[\n,;]+/).map((value) => value.trim()).filter(Boolean);
      const assetIds = enteredIds.length
        ? enteredIds
        : assetReturns.map((_, index) => `asset_${index + 1}`);
      if (assetIds.length !== assetReturns.length || new Set(assetIds).size !== assetIds.length) {
        throw new Error("Enter one unique asset identifier for each return row.");
      }
      const targetReturns = targetReturnsText
        .split(/[\s,;]+/)
        .map((value) => value.trim())
        .filter(Boolean);
      if (targetReturns.length < 2 || targetReturns.some((value) => !Number.isFinite(Number(value)))) {
        throw new Error("Enter at least two valid target returns as decimal fractions.");
      }
      setFrontierLoading(true);
      const response = await postCalculation<
        { asset_ids: string[]; asset_returns: string[][]; target_returns: string[] },
        EfficientFrontierResult
      >("portfolio/efficient-frontier", {
        asset_ids: assetIds,
        asset_returns: assetReturns,
        target_returns: targetReturns,
      });
      setFrontier(response.result);
    } catch (cause) {
      setFrontierError(cause instanceof Error ? cause.message : "Efficient frontier calculation failed.");
    } finally {
      setFrontierLoading(false);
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
      <SpreadsheetImport
        title="Import aligned portfolio return series"
        instructions="CSV or XLSX columns: asset_id, weight, return_1, return_2, and further return_N columns. Returns and weights are decimals."
        onImport={importPortfolioReturns}
      />
      <form className="pvw-form" onSubmit={calculate}>
        <label>
          <span>Asset returns (decimal fractions)</span>
          <SerialNumberedInputTable
            label="Asset return observations"
            headers={Array.from(
              { length: Math.max(4, ...returnsText.split("\n").filter(Boolean).map((line) => line.split(/[,\s;]+/).length)) },
              (_, index) => `Return ${index + 1}`,
            )}
            rows={returnsText.split("\n").filter(Boolean).map((line) => line.split(/[,\s;]+/))}
            allowAdditionalColumns
            onCellChange={(rowIndex, columnIndex, value) => {
              setReturnsText((current) => {
                const rows = current.split("\n").filter(Boolean).map((line) => line.split(/[,\s;]+/));
                while (rows.length <= rowIndex) rows.push([]);
                while (rows[rowIndex].length <= columnIndex) rows[rowIndex].push("");
                rows[rowIndex][columnIndex] = value;
                return rows.map((row) => row.join(", ")).join("\n");
              });
            }}
          />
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
      <SerialNumberedInputPreview
        label="Portfolio asset input rows"
        headers={inputPreviewHeaders}
        rows={inputPreviewRows}
      />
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
      <section className="pvw-frontier" aria-labelledby="pvw-frontier-title">
        <h3 id="pvw-frontier-title">Markowitz efficient frontier</h3>
        <p>Uses arithmetic means and sample covariance from the aligned returns above. Short selling and unrestricted leverage are permitted; no market data is fetched.</p>
        <form className="pvw-frontier-form" onSubmit={calculateFrontier}>
          <label>
            <span>Asset identifiers, in return-row order</span>
            <SerialNumberedInputTable
              label="Portfolio asset identifiers"
              headers={["Asset ID"]}
              columnTypes={["text"]}
              rows={assetIdsText.split("\n").filter(Boolean).map((assetId) => [assetId])}
              onCellChange={(rowIndex, _columnIndex, value) => {
                setAssetIdsText((current) => {
                  const rows = current.split("\n").filter(Boolean);
                  while (rows.length <= rowIndex) rows.push("");
                  rows[rowIndex] = value;
                  return rows.join("\n");
                });
              }}
            />
            <small>Leave blank to use asset_1, asset_2, and so on.</small>
          </label>
          <label>
            <span>Target period returns (decimal fractions)</span>
            <input value={targetReturnsText} onChange={(event) => setTargetReturnsText(event.target.value)} placeholder="0.02, 0.03, 0.04" required />
            <small>Enter at least two distinct feasible targets.</small>
          </label>
          <button type="submit" disabled={frontierLoading}>
            <Activity size={16} /> {frontierLoading ? "Calculating…" : "Calculate efficient frontier"}
          </button>
        </form>
        {frontierError && <p className="pvw-error" role="alert">{frontierError}</p>}
        {frontier && (
          <div className="pvw-frontier-results" aria-live="polite">
            <div className="pvw-table-scroll">
              <table>
                <caption>Minimum-variance portfolios for the supplied target returns</caption>
                <thead>
                  <tr>
                    <th scope="col">S/N</th>
                    <th scope="col">Target return</th>
                    <th scope="col">Achieved return</th>
                    <th scope="col">Period volatility</th>
                    {frontier.points[0]?.asset_ids.map((assetId) => <th scope="col" key={assetId}>{assetId} weight</th>)}
                  </tr>
                </thead>
                <tbody>
                  {frontier.points.map((point, index) => (
                    <tr key={`${point.target_return}-${point.expected_return}`}>
                      <th scope="row">{index + 1}</th>
                      <td>{formatPercent(point.target_return)}</td>
                      <td>{formatPercent(point.expected_return)}</td>
                      <td>{formatPercent(point.standard_deviation)}</td>
                      {point.weights.map(([assetId, weight]) => <td key={assetId}>{formatPercent(weight)}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <small>Methodology version {frontier.method_version}. Weight percentages may be negative or exceed 100% because short selling and leverage are unconstrained.</small>
          </div>
        )}
      </section>
    </section>
  );
}
