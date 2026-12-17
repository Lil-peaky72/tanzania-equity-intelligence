"use client";

import { useEffect, useMemo, useState, type FormEvent, type MouseEvent as ReactMouseEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Calculator, History, Scale, ShieldCheck } from "lucide-react";
import { postCalculation, postReproducibleDdm, type CalculationEnvelope, type CalculationPath, type ReproducibleDdmRequest } from "@/lib/calculation-api";
import { EquityValuationWorkspace } from "@/features/equity-valuation/equity-valuation-workspace";
import { ddmRecommendationHandoff, saveRecommendationHandoff, type RecommendationHandoff } from "@/features/recommendations/recommendation-handoff";
import "./valuation-studio.css";

type Method = "overview" | "dcf" | "ddm" | "relative" | "asset-based" | "irr" | "history" | "sensitivity";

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
type ResearchProjectOption = { id: string; title: string };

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

function parseNumericList(value: FormDataEntryValue | null, label: string): string[] {
  const raw = typeof value === "string" ? value.trim() : "";
  if (!raw) return [];
  const values = raw.split(",");
  if (values.some(item => !item.trim() || !Number.isFinite(Number(item.trim())))) {
    throw new Error(`${label} must contain only comma-separated finite numbers.`);
  }
  return values.map(item => item.trim());
}

function sourceReferencesFrom(data: FormData): string[] {
  return String(data.get("sources") ?? "")
    .split(/\n|,/)
    .map(value => value.trim())
    .filter(Boolean);
}

function recordFromCalculation<TInput extends object>(
  envelope: { calculated_at?: string; methodology_version: string; result: unknown },
  calculationKey: string,
  input: TInput,
  assumptions: Record<string, unknown>,
  sourceReferences: string[],
  metadata: Record<string, unknown>,
): LastRecord {
  if (!envelope.calculated_at || !Number.isFinite(Date.parse(envelope.calculated_at))) {
    throw new Error("The calculation response did not include a valid calculation timestamp.");
  }
  const result = Array.isArray(envelope.result)
    ? { scenarios: envelope.result }
    : isRecord(envelope.result)
      ? envelope.result
      : null;
  if (!result) {
    throw new Error("The calculation response did not include a structured result.");
  }
  if (!isRecord(input)) {
    throw new Error("The valuation inputs must be a structured object.");
  }
  return {
    calculationKey,
    methodVersion: envelope.methodology_version,
    engineVersion: "tei-valuation-studio",
    input,
    assumptions,
    result,
    sourceReferences,
    metadata: { ...metadata, calculated_at: envelope.calculated_at },
  };
}

export function ValuationStudioWorkspace() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const requestedMethod = searchParams.get("method");
  const method: Method = requestedMethod && ["dcf", "ddm", "relative", "asset-based", "irr", "history", "sensitivity"].includes(requestedMethod)
    ? requestedMethod as Method
    : "overview";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<unknown>(null);
  const [lastRecord, setLastRecord] = useState<LastRecord | null>(null);
  const [projectId, setProjectId] = useState("");
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [projects, setProjects] = useState<ResearchProjectOption[]>([]);
  const [historyIssuer, setHistoryIssuer] = useState("");
  const [pendingHandoff, setPendingHandoff] = useState<RecommendationHandoff | null>(null);

  useEffect(() => {
    if (method !== "history") return;
    let active = true;
    fetch("/api/research-projects", { cache: "no-store" })
      .then(async response => {
        const payload = await response.json() as { projects?: Array<{ id: string; title: string }>; detail?: string };
        if (!response.ok) throw new Error(payload.detail || "Could not load research projects.");
        return payload.projects ?? [];
      })
      .then(available => {
        if (!active) return;
        setProjects(available);
        setProjectId(current => current || available[0]?.id || "");
      })
      .catch(cause => {
        if (active) setError(cause instanceof Error ? cause.message : "Could not load research projects.");
      });
    return () => { active = false; };
  }, [method]);

  function remember(record: LastRecord) {
    setLastRecord(record);
  }

  function selectMethod(next: Method) {
    router.replace(next === "overview" ? "/valuation-studio" : `/valuation-studio?method=${next}`, { scroll: false });
    if (next !== "ddm") setPendingHandoff(null);
  }

  async function run<TRequest extends object, TResult>(
    path: CalculationPath,
    input: TRequest,
  ) {
    setBusy(true);
    setError("");
    setResult(null);
    setPendingHandoff(null);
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
      setError("Select a research project to load valuation history.");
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
      setError("Select a research project before saving.");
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
    const issuerCode = String(data.get("issuer_code") || "").trim().toUpperCase();
    const securityCode = String(data.get("security_code") || "").trim().toUpperCase();
    const currencyCode = String(data.get("currency") || "");
    const valuationDate = String(data.get("valuation_date") || "");
    const sourceReferences = sourceReferencesFrom(data);
    if (!/^[A-Z0-9._-]{1,32}$/.test(issuerCode)) {
      setError("Enter a valid issuer code before calculating this valuation.");
      return;
    }
    if (securityCode && !/^[A-Z0-9._-]{1,32}$/.test(securityCode)) {
      setError("Security code must contain only letters, numbers, dots, underscores or hyphens.");
      return;
    }
    if (!sourceReferences.length) {
      setError("Add at least one source reference for the dividend and assumption inputs.");
      return;
    }

    try {
      setBusy(true);
      setError("");
      setResult(null);
      setPendingHandoff(null);
      let valuationInput: ReproducibleDdmRequest;
      if (model === "gordon") {
        const dividend = String(data.get("dividend") || "").trim();
        if (!dividend) throw new Error("Enter the next dividend per share.");
        valuationInput = {
          model: "gordon_growth",
          next_dividend_per_share: dividend,
          cost_of_equity: String(data.get("ke")),
          perpetual_growth_rate: String(data.get("growth")),
          valuation_date: valuationDate,
          currency_code: currencyCode,
          source_references: sourceReferences,
          issuer_code: issuerCode,
          ...(securityCode ? { security_code: securityCode } : {}),
        };
      } else {
        const dividends = parseNumericList(data.get("dividends"), "Forecast dividends");
        if (!dividends.length) throw new Error("Enter at least one explicit forecast dividend.");
        valuationInput = {
          model: "multistage",
          forecast_dividends_per_share: dividends,
          cost_of_equity: String(data.get("ke")),
          terminal_growth_rate: String(data.get("growth")),
          valuation_date: valuationDate,
          currency_code: currencyCode,
          source_references: sourceReferences,
          issuer_code: issuerCode,
          ...(securityCode ? { security_code: securityCode } : {}),
        };
      }
      const envelope = await postReproducibleDdm<{ value_per_share: string }>(valuationInput);
      setResult(envelope.result);
      setPendingHandoff(ddmRecommendationHandoff(envelope, issuerCode, securityCode || undefined));
      remember(recordFromCalculation(
        envelope,
        model === "gordon" ? "ddm-gordon-growth" : "ddm-multistage",
        valuationInput,
        { valuation_model: model, valuation_date: valuationDate },
        sourceReferences,
        {
          issuer_code: issuerCode,
          security_code: securityCode || null,
          currency_code: currencyCode,
          valuation_date: valuationDate,
          provenance: envelope.provenance,
        },
      ));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The DDM valuation could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRelative(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const issuerCode = String(data.get("issuer_code") || "").trim().toUpperCase();
    const securityCode = String(data.get("security_code") || "").trim().toUpperCase();
    const currencyCode = String(data.get("currency") || "");
    const valuationDate = String(data.get("valuation_date") || "");
    const sourceReferences = sourceReferencesFrom(data);
    const input = {
      share_price: String(data.get("share_price")),
      diluted_shares: String(data.get("shares")),
      net_debt: String(data.get("net_debt")),
      revenue: String(data.get("revenue")),
      ebitda: String(data.get("ebitda")),
      net_income: String(data.get("net_income")),
      book_equity: String(data.get("book_equity")),
    };
    if (!/^[A-Z0-9._-]{1,32}$/.test(issuerCode) || !valuationDate || !sourceReferences.length) {
      setError("Enter an issuer code, valuation date and source references before calculating.");
      return;
    }
    try {
      setBusy(true);
      setError("");
      setResult(null);
      const multiples = await postCalculation("equity/trading-multiples", input);
      const results: Record<string, unknown> = { trading_multiples: multiples.result };
      let completedAt = multiples.calculated_at;
      const peerMultiples = parseNumericList(data.get("peer_multiples"), "Peer multiples");
      if (peerMultiples.length) {
        const peers = await postCalculation("equity/peer-multiple", {
          peer_multiples: peerMultiples,
        });
        results.peer_multiple_summary = peers.result;
        const multipleType = String(data.get("multiple_type"));
        const metricByMultiple: Record<string, string> = {
          price_earnings: input.net_income,
          price_book: input.book_equity,
          price_sales: input.revenue,
        };
        const metric = metricByMultiple[multipleType];
        if (!metric) throw new Error("Choose P/E, P/B or P/S before calculating implied share value.");
        const implied = await postCalculation("equity/implied-share-price", {
          selected_multiple: (peers.result as { median: string }).median,
          target_financial_metric: metric,
          diluted_shares: input.diluted_shares,
        });
        results.implied_share_price = implied.result;
        completedAt = implied.calculated_at ?? peers.calculated_at ?? completedAt;
      }
      setResult(results);
      const savedInput = {
        ...input,
        issuer_code: issuerCode,
        security_code: securityCode || null,
        valuation_date: valuationDate,
        currency_code: currencyCode,
        source_references: sourceReferences,
        peer_multiples: peerMultiples,
        multiple_type: String(data.get("multiple_type")),
      };
      remember(recordFromCalculation(
        { methodology_version: multiples.methodology_version, calculated_at: completedAt, result: results },
        "relative-trading-multiples",
        savedInput,
        { valuation_model: "trading_multiples" },
        sourceReferences,
        {
          issuer_code: issuerCode,
          security_code: securityCode || null,
          currency_code: currencyCode,
          valuation_date: valuationDate,
        },
      ));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The relative valuation could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleAsset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const issuerCode = String(data.get("issuer_code") || "").trim().toUpperCase();
    const securityCode = String(data.get("security_code") || "").trim().toUpperCase();
    const currencyCode = String(data.get("currency") || "");
    const valuationDate = String(data.get("valuation_date") || "");
    const sourceReferences = sourceReferencesFrom(data);
    const input = {
      total_assets: String(data.get("assets")),
      total_liabilities: String(data.get("liabilities")),
      preferred_claims: String(data.get("preferred")),
      non_controlling_interest: String(data.get("nci")),
      diluted_shares: String(data.get("shares")),
    };
    if (!/^[A-Z0-9._-]{1,32}$/.test(issuerCode) || !valuationDate || !sourceReferences.length) {
      setError("Enter an issuer code, valuation date and source references before calculating.");
      return;
    }
    const savedInput = {
      ...input,
      issuer_code: issuerCode,
      security_code: securityCode || null,
      valuation_date: valuationDate,
      currency_code: currencyCode,
      source_references: sourceReferences,
    };
    const envelope = await run("equity/asset-based", input);
    if (envelope) remember(recordFromCalculation(
      envelope,
      "asset-based-net-asset-value",
      savedInput,
      { valuation_model: "asset_based", methodology: "total assets less liabilities, preferred claims and non-controlling interest" },
      sourceReferences,
      {
        issuer_code: issuerCode,
        security_code: securityCode || null,
        currency_code: currencyCode,
        valuation_date: valuationDate,
      },
    ));
  }

  async function handleIRR(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const issuerCode = String(data.get("issuer_code") || "").trim().toUpperCase();
    const securityCode = String(data.get("security_code") || "").trim().toUpperCase();
    const currencyCode = String(data.get("currency") || "");
    const initial = Number(data.get("initial"));
    let future: string[];
    let dividends: string[];
    try {
      future = parseNumericList(data.get("flows"), "Future cash flows");
      dividends = parseNumericList(data.get("dividends"), "Dividend payments");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Cash flows must be valid finite amounts.");
      return;
    }
    const proceeds = Number(data.get("proceeds"));
    const years = Number(data.get("years"));
    const valuationDate = String(data.get("valuation_date"));
    const sourceReferences = sourceReferencesFrom(data);
    if (!/^[A-Z0-9._-]{1,32}$/.test(issuerCode) ||
      !Number.isFinite(initial) || initial <= 0 ||
      !Number.isFinite(proceeds) || proceeds < 0 ||
      !Number.isInteger(years) || years < 1 ||
      !sourceReferences.length) {
      setError("Enter a positive initial investment and holding period, and non-negative selling proceeds.");
      return;
    }
    if (future.length > years || dividends.length > years) {
      setError("Enter no more than one cash flow and dividend amount per holding year.");
      return;
    }
    if ([...future, ...dividends, String(proceeds)].some(value => Number(value) < 0)) {
      setError("Future cash flows, dividends and selling proceeds must be non-negative investor receipts.");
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
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const envelope = await postCalculation("portfolio/xirr", { cash_flows: cashFlows });
      const periodicCashFlows = [-initial, ...cashFlows.slice(1).map(item => Number(item.amount))];
      const npv = await postCalculation("capital-budgeting/npv", {
        cash_flows: periodicCashFlows.map(String),
        discount_rate: String(data.get("discount")),
      });
      const combinedResult = {
        annualized_xirr: (envelope.result as { annualized_xirr: string }).annualized_xirr,
        since_inception_return: (envelope.result as { since_inception_return: string }).since_inception_return,
        elapsed_days: (envelope.result as { elapsed_days: number }).elapsed_days,
        npv: npv.result,
        cash_flow_timeline: cashFlows,
        interpretation: "Investment return; not intrinsic value.",
      };
      setResult(combinedResult);
      remember(recordFromCalculation(
        {
          methodology_version: envelope.methodology_version,
          calculated_at: npv.calculated_at ?? envelope.calculated_at,
          result: combinedResult,
        },
        "valuation-irr-xirr",
        {
          issuer_code: issuerCode,
          security_code: securityCode || null,
          currency_code: currencyCode,
          initial_investment: String(initial),
          future_cash_flows: future,
          dividend_payments: dividends,
          expected_selling_proceeds: String(proceeds),
          holding_period_years: years,
          valuation_date: valuationDate,
          discount_rate: String(data.get("discount")),
          source_references: sourceReferences,
        },
        { model: "xirr", irr_kind: "not_intrinsic_value" },
        sourceReferences,
        {
          issuer_code: issuerCode,
          security_code: securityCode || null,
          currency_code: currencyCode,
          valuation_date: valuationDate,
          calculation_timestamps: {
            xirr: envelope.calculated_at,
            npv: npv.calculated_at,
          },
        },
      ));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "IRR and NPV could not be calculated.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSensitivity(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const model = String(data.get("model"));
    const analysis = String(data.get("analysis"));
    const issuerCode = String(data.get("issuer_code") || "").trim().toUpperCase();
    const securityCode = String(data.get("security_code") || "").trim().toUpperCase();
    const currencyCode = String(data.get("currency") || "");
    const valuationDate = String(data.get("valuation_date") || "");
    const sourceReferences = sourceReferencesFrom(data);
    if (!["ddm", "multistage-ddm", "dcf"].includes(model) || !["sensitivity", "scenarios"].includes(analysis)) {
      setError("Choose a supported valuation model and analysis type.");
      return;
    }
    let costValues: string[];
    let growthValues: string[];
    try {
      costValues = parseNumericList(data.get("cost_values"), "Cost/rate values");
      growthValues = parseNumericList(data.get("growth_values"), "Growth values");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Enter valid analysis axes.");
      return;
    }
    if (costValues.length < 2 || growthValues.length < 2) {
      setError("Enter at least two values on each sensitivity axis.");
      return;
    }
    if (!/^[A-Z0-9._-]{1,32}$/.test(issuerCode) || !valuationDate || !sourceReferences.length) {
      setError("Enter an issuer code, valuation date and source references before running the analysis.");
      return;
    }
    const metadata = {
      issuer_code: issuerCode,
      security_code: securityCode || null,
      currency_code: currencyCode,
      valuation_date: valuationDate,
      analysis_type: analysis,
    };
    if (model === "ddm" || model === "multistage-ddm") {
      const multistage = model === "multistage-ddm";
      let dividendForecast: string[] = [];
      const dividend = String(data.get("dividend") || "").trim();
      try {
        if (multistage) {
          dividendForecast = parseNumericList(data.get("dividend_forecast"), "Explicit forecast dividends");
        }
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : "Enter valid forecast dividends.");
        return;
      }
      if (multistage ? !dividendForecast.length : !dividend) {
        setError(multistage ? "Enter explicit forecast dividends for multi-stage DDM analysis." : "Enter the next dividend per share for DDM analysis.");
        return;
      }
      if (analysis === "scenarios") {
        if (costValues.length !== growthValues.length) {
          setError("Scenario cost-of-equity and growth values must have the same number of entries.");
          return;
        }
        const scenarios = costValues.map((cost, index) => ({
            name: `Scenario ${index + 1}`,
            ...(multistage
              ? { forecast_dividends_per_share: dividendForecast }
              : { next_dividend_per_share: dividend }),
            cost_of_equity: cost,
            ...(multistage
              ? { terminal_growth_rate: growthValues[index] }
              : { perpetual_growth_rate: growthValues[index] }),
          }));
        const path = multistage ? "ddm/multistage/scenarios" : "ddm/gordon-growth/scenarios";
        const envelope = await run(path, { scenarios });
        if (envelope) remember(recordFromCalculation(
          envelope,
          multistage ? "ddm-multistage-scenarios" : "ddm-gordon-growth-scenarios",
          {
            ...metadata,
            ...(multistage
              ? { forecast_dividends_per_share: dividendForecast }
              : { next_dividend_per_share: dividend }),
            scenarios,
            source_references: sourceReferences,
          },
          { analysis_type: "scenarios", model: multistage ? "multistage" : "gordon_growth" },
          sourceReferences,
          metadata,
        ));
      } else {
        const input = {
          ...(multistage
            ? { forecast_dividends_per_share: dividendForecast }
            : { next_dividend_per_share: dividend }),
          cost_of_equity_values: costValues,
          growth_rates: growthValues,
        };
        const path = multistage ? "ddm/multistage/sensitivity" : "ddm/gordon-growth/sensitivity";
        const envelope = await run(path, input);
        if (envelope) remember(recordFromCalculation(
          envelope,
          multistage ? "ddm-multistage-sensitivity" : "ddm-gordon-growth-sensitivity",
          { ...metadata, ...input, source_references: sourceReferences },
          { analysis_type: "sensitivity", model: multistage ? "multistage" : "gordon_growth" },
          sourceReferences,
          metadata,
        ));
      }
    } else {
      let forecast: string[];
      try {
        forecast = parseNumericList(data.get("fcf"), "Forecast free cash flows");
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : "Enter valid DCF cash flows.");
        return;
      }
      if (!forecast.length) {
        setError("Enter explicit forecast free cash flows.");
        return;
      }
      const dcfInputs = {
        net_debt: String(data.get("net_debt") ?? "").trim(),
        diluted_shares: String(data.get("shares") ?? "").trim(),
        other_claims: String(data.get("other_claims") ?? "").trim(),
        non_operating_assets: String(data.get("non_operating_assets") ?? "").trim(),
      };
      if (Object.values(dcfInputs).some(value => !value || !Number.isFinite(Number(value)))) {
        setError("Enter net debt, diluted shares, other claims and non-operating assets for DCF analysis. Use 0 only when verified or explicitly assumed.");
        return;
      }
      if (analysis === "scenarios") {
        if (costValues.length !== growthValues.length) {
          setError("Scenario WACC and growth values must have the same number of entries.");
          return;
        }
        const scenarios = costValues.map((wacc, index) => ({
            name: `Scenario ${index + 1}`,
            forecast_free_cash_flows: forecast,
            wacc,
            terminal_growth_rate: growthValues[index],
            ...dcfInputs,
          }));
        const envelope = await run("dcf/scenarios", {
          scenarios,
        });
        if (envelope) remember(recordFromCalculation(
          envelope,
          "dcf-scenarios",
          { ...metadata, scenarios, source_references: sourceReferences },
          { analysis_type: "scenarios", model: "fcff_dcf" },
          sourceReferences,
          metadata,
        ));
      } else {
        const input = {
          forecast_free_cash_flows: forecast,
          wacc_values: costValues,
          terminal_growth_rates: growthValues,
          ...dcfInputs,
        };
        const envelope = await run("dcf/sensitivity", input);
        if (envelope) remember(recordFromCalculation(
          envelope,
          "dcf-sensitivity",
          { ...metadata, ...input, source_references: sourceReferences },
          { analysis_type: "sensitivity", model: "fcff_dcf" },
          sourceReferences,
          metadata,
        ));
      }
    }
  }

  function handoffToRecommendation(event: ReactMouseEvent<HTMLAnchorElement>) {
    if (!pendingHandoff) {
      event.preventDefault();
      setError("Calculate a DDM valuation before opening the recommendation handoff.");
      return;
    }
    try {
      saveRecommendationHandoff(pendingHandoff);
    } catch {
      event.preventDefault();
      setError("Could not pass the DDM output to this browser session. Check browser storage permissions and try again.");
    }
  }

  const methods = useMemo(() => [
    ["overview", "Studio"],
    ["dcf", "DCF"],
    ["ddm", "DDM"],
    ["relative", "Relative"],
    ["asset-based", "Asset-Based"],
    ["irr", "IRR"],
    ["sensitivity", "Sensitivity"],
    ["history", "History"],
  ] as const, []);
  const historyIssuers = useMemo(() => [...new Set(history.flatMap(run => {
    const metadata = run.metadata;
    return isRecord(metadata) && typeof metadata.issuer_code === "string"
      ? [metadata.issuer_code]
      : [];
  }))].sort(), [history]);
  const visibleHistory = history.filter(run => {
    const metadata = run.metadata;
    return !historyIssuer || (isRecord(metadata) && metadata.issuer_code === historyIssuer);
  });

  return (
    <main className="valuation-studio">
      <header className="valuation-studio-heading">
        <div><div className="valuation-studio-eyebrow"><ShieldCheck size={14} /> INTEGRATED VALUATION LABORATORY</div><h1>Valuation <em>Studio.</em></h1><p>Use TEI calculation engines with transparent assumptions and evidence.</p></div>
      </header>
      <nav className="valuation-studio-tabs" aria-label="Valuation methods">
        {methods.map(([key, label]) => <button key={key} type="button" className={method === key ? "active" : ""} onClick={() => selectMethod(key)}>{label}</button>)}
      </nav>
      {error ? <div className="valuation-studio-error" role="alert">{error}</div> : null}

      {method === "overview" ? (
        <section className="valuation-method-grid">
          <button type="button" onClick={() => selectMethod("dcf")}><Calculator size={22} /><strong>DCF Valuation</strong><span>Open the existing reproducible FCFF DCF workspace</span></button>
          <button type="button" onClick={() => selectMethod("ddm")}><Calculator size={22} /><strong>Dividend Discount Model</strong><span>Gordon growth and explicit dividend schedules</span></button>
          <button type="button" onClick={() => selectMethod("relative")}><Scale size={22} /><strong>Relative Valuation</strong><span>P/E, P/B, P/S and comparable multiples</span></button>
          <button type="button" onClick={() => selectMethod("asset-based")}><ShieldCheck size={22} /><strong>Asset-Based Valuation</strong><span>Transparent NAV-style equity value</span></button>
          <button type="button" onClick={() => selectMethod("irr")}><Calculator size={22} /><strong>IRR &amp; NPV</strong><span>Investment cash-flow timeline and XIRR</span></button>
          <button type="button" onClick={() => selectMethod("history")}><History size={22} /><strong>Valuation History</strong><span>Immutable, owner-scoped research snapshots</span></button>
        </section>
      ) : null}

      {method === "dcf" ? <EquityValuationWorkspace embedded onCalculation={(envelope, input) => {
        setPendingHandoff(null);
        remember(recordFromCalculation(
          envelope,
          "dcf-fcff",
          input,
          { valuation_model: "fcff_dcf" },
          input.source_references ?? [],
          {
            issuer_code: input.issuer_code ?? null,
            security_code: input.security_code ?? null,
            currency_code: input.currency_code,
            valuation_date: input.valuation_date,
            provenance: envelope.provenance,
          },
        ));
      }} /> : null}

      {method === "ddm" ? <form className="valuation-studio-form" onSubmit={handleDDM}>
        <h2>Dividend Discount Model</h2>
        <label>Issuer code<input name="issuer_code" placeholder="e.g. TBL" pattern="[A-Z0-9._-]{1,32}" required /></label>
        <label>Security code (optional)<input name="security_code" placeholder="Security identifier" pattern="[A-Z0-9._-]{1,32}" /></label>
        <label>Currency<input name="currency" pattern="[A-Z]{3}" required /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        <label>Model<select name="model"><option value="gordon">Gordon growth</option><option value="multistage">Explicit / multistage</option></select></label>
        <label>Next dividend per share<input name="dividend" inputMode="decimal" /></label>
        <label>Explicit dividends, comma-separated<input name="dividends" inputMode="decimal" placeholder="Enter D1,D2,... for multistage" /></label>
        <label>Cost of equity (Ke)<input name="ke" inputMode="decimal" required /></label>
        <label>Growth rate<input name="growth" inputMode="decimal" required /></label>
        <label className="valuation-studio-wide">Input source references<textarea name="sources" placeholder="Approved observation IDs or source document/page references, one per line" required /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate DDM"}</button>
      </form> : null}

      {method === "relative" ? <form className="valuation-studio-form" onSubmit={handleRelative}>
        <h2>Relative Valuation</h2>
        <label>Issuer code<input name="issuer_code" placeholder="e.g. TBL" pattern="[A-Z0-9._-]{1,32}" required /></label>
        <label>Security code (optional)<input name="security_code" placeholder="Security identifier" pattern="[A-Z0-9._-]{1,32}" /></label>
        <label>Currency<input name="currency" pattern="[A-Z]{3}" required /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        {["share_price","shares","net_debt","revenue","ebitda","net_income","book_equity"].map(name => <label key={name}>{name.replaceAll("_"," ").replace(/^\w/, char => char.toUpperCase())}<input name={name} inputMode="decimal" required /></label>)}
        <label>Peer multiples (optional)<input name="peer_multiples" inputMode="decimal" placeholder="Comparable P/E, P/B, or P/S values" /></label>
        <label>Peer multiple basis<select name="multiple_type"><option value="price_earnings">P/E</option><option value="price_book">P/B</option><option value="price_sales">P/S</option></select></label>
        <label className="valuation-studio-wide">Input source references<textarea name="sources" placeholder="Price and financial statement source references, one per line" required /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate multiples"}</button>
      </form> : null}

      {method === "asset-based" ? <form className="valuation-studio-form" onSubmit={handleAsset}>
        <h2>Asset-Based Valuation</h2>
        <label>Issuer code<input name="issuer_code" placeholder="e.g. TBL" pattern="[A-Z0-9._-]{1,32}" required /></label>
        <label>Security code (optional)<input name="security_code" placeholder="Security identifier" pattern="[A-Z0-9._-]{1,32}" /></label>
        <label>Currency<input name="currency" pattern="[A-Z]{3}" required /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        {["assets","liabilities","preferred","nci","shares"].map(name => <label key={name}>{name === "nci" ? "Non-controlling interest (enter 0 if none)" : name === "preferred" ? "Preferred claims (enter 0 if none)" : name.replace(/^\w/, char => char.toUpperCase())}<input name={name} inputMode="decimal" required /></label>)}
        <label className="valuation-studio-wide">Input source references<textarea name="sources" placeholder="Statement source, reporting period and page/record references" required /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate NAV"}</button>
      </form> : null}

      {method === "irr" ? <form className="valuation-studio-form" onSubmit={handleIRR}>
        <h2>Internal Rate of Return</h2>
        <label>Issuer code<input name="issuer_code" placeholder="e.g. TBL" pattern="[A-Z0-9._-]{1,32}" required /></label>
        <label>Security code (optional)<input name="security_code" placeholder="Security identifier" pattern="[A-Z0-9._-]{1,32}" /></label>
        <label>Currency<input name="currency" pattern="[A-Z]{3}" required /></label>
        <label>Initial investment<input name="initial" inputMode="decimal" required /></label>
        <label>Future cash flows, comma-separated<input name="flows" inputMode="decimal" placeholder="100,110,120" /></label>
        <label>Dividend payments, comma-separated<input name="dividends" inputMode="decimal" placeholder="5,5,5" /></label>
        <label>Expected selling proceeds<input name="proceeds" inputMode="decimal" required /></label>
        <label>Holding period (years)<input name="years" type="number" min="1" max="100" required /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        <label>NPV discount rate<input name="discount" inputMode="decimal" required /></label>
        <label className="valuation-studio-wide">Cash-flow and assumption source references<textarea name="sources" placeholder="Source references or analyst-supplied scenario assumptions" required /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Calculate IRR & NPV"}</button>
      </form> : null}

      {method === "sensitivity" ? <form className="valuation-studio-form" onSubmit={handleSensitivity}>
        <h2>Sensitivity &amp; Scenario Analysis</h2>
        <label>Issuer code<input name="issuer_code" placeholder="e.g. TBL" pattern="[A-Z0-9._-]{1,32}" required /></label>
        <label>Security code (optional)<input name="security_code" placeholder="Security identifier" pattern="[A-Z0-9._-]{1,32}" /></label>
        <label>Currency<input name="currency" pattern="[A-Z]{3}" required /></label>
        <label>Valuation date<input name="valuation_date" type="date" required /></label>
        <label>Analysis<select name="analysis"><option value="sensitivity">Sensitivity grid</option><option value="scenarios">Named scenarios</option></select></label>
        <label>Model<select name="model"><option value="ddm">Gordon DDM</option><option value="multistage-ddm">Multi-stage DDM</option><option value="dcf">DCF</option></select></label>
        <label>Next dividend per share (Gordon DDM)<input name="dividend" inputMode="decimal" /></label>
        <label>Explicit forecast dividends (multi-stage), comma-separated<input name="dividend_forecast" inputMode="decimal" placeholder="D1,D2,... terminal year dividends" /></label>
        <label>Forecast free cash flows, comma-separated<input name="fcf" inputMode="decimal" placeholder="Explicit end-year FCFF values" /></label>
        <label>Cost/rate values, comma-separated<input name="cost_values" inputMode="decimal" placeholder="e.g. 0.10,0.12,0.14" required /></label>
        <label>Growth values, comma-separated<input name="growth_values" inputMode="decimal" placeholder="e.g. 0.02,0.03,0.04" required /></label>
        <label>Net debt (DCF only)<input name="net_debt" inputMode="decimal" /></label>
        <label>Diluted shares (DCF only)<input name="shares" inputMode="decimal" /></label>
        <label>Other claims (DCF only)<input name="other_claims" inputMode="decimal" /></label>
        <label>Non-operating assets (DCF only)<input name="non_operating_assets" inputMode="decimal" /></label>
        <label className="valuation-studio-wide">Input source references<textarea name="sources" placeholder="Approved observation IDs or source document/page references, one per line" required /></label>
        <button type="submit" disabled={busy}>{busy ? "Calculating…" : "Run analysis"}</button>
      </form> : null}

      {method === "history" ? <section className="valuation-history">
        <h2>Valuation History</h2>
        <form onSubmit={loadHistory}>
          <label>Research project
          <select value={projectId} onChange={event => {
            setProjectId(event.target.value);
            setHistory([]);
            setHistoryIssuer("");
          }} required>
              <option value="">Select a research project</option>
              {projects.map(project => <option key={project.id} value={project.id}>{project.title}</option>)}
            </select>
          </label>
          <button type="submit" disabled={busy || !projectId}>Load history</button>
          <button type="button" onClick={saveRecord} disabled={busy || !lastRecord || !projectId}>Save last valuation</button>
        </form>
        {!projects.length ? <p>No saved research projects are available. <Link href="/academic-research">Create or open a research project</Link> to store history.</p> : null}
        {history.length ? <>
          <label className="valuation-history-filter">Compare methods for issuer
            <select value={historyIssuer} onChange={event => setHistoryIssuer(event.target.value)}>
              <option value="">All issuers</option>
              {historyIssuers.map(issuer => <option key={issuer} value={issuer}>{issuer}</option>)}
            </select>
          </label>
          <div className="valuation-history-list">{visibleHistory.map(run => {
            const key = String(run.calculation_key ?? "valuation");
            const metadata = isRecord(run.metadata) ? run.metadata : {};
            const payload = isRecord(run.result_payload) ? run.result_payload : {};
            const nestedImplied = isRecord(payload.implied_share_price) ? payload.implied_share_price : {};
            const multiples = isRecord(payload.trading_multiples) ? payload.trading_multiples : {};
            const valuePerShare = payload.value_per_share ?? payload.net_asset_value_per_share ?? nestedImplied.implied_share_price;
            const irr = payload.annualized_xirr;
            const valueLabel = valuePerShare !== undefined
              ? `Per-share output: ${formatResult(valuePerShare)} ${String(metadata.currency_code ?? "")}`
              : irr !== undefined
                ? `Annualized XIRR: ${formatResult(irr)} · not intrinsic value`
                : Object.keys(multiples).length
                  ? `P/E ${formatResult(multiples.price_earnings)} · P/B ${formatResult(multiples.price_book)} · P/S ${formatResult(multiples.price_sales)}`
                  : "No single per-share output";
            return <article key={String(run.id)}>
              <header><strong>{key}</strong><span>{String(metadata.issuer_code ?? "Issuer not captured")} · {String(metadata.security_code ?? "Security not specified")}</span></header>
              <p>{valueLabel}</p>
              <small>Method {String(run.method_version ?? "")} · calculated {String(metadata.calculated_at ?? run.created_at ?? "")} · saved {String(run.created_at ?? "")}</small>
              <details><summary>Inputs and evidence</summary><pre>{JSON.stringify({ input: run.input_payload, sources: run.source_references, metadata }, null, 2)}</pre></details>
              <code>Input fingerprint {String(run.input_sha256 ?? "").slice(0, 16)} · result {String(run.result_sha256 ?? "").slice(0, 16)}</code>
            </article>;
          })}</div>
        </> : <p>No valuation snapshots loaded.</p>}
      </section> : null}

      {result !== null ? <section className="valuation-studio-result" aria-live="polite">
        <h2>Calculated result</h2>
        {method === "ddm" && pendingHandoff ? <p className="valuation-studio-handoff">
          DDM is intrinsic-value evidence, not an investment recommendation. <Link href="/recommendations" onClick={handoffToRecommendation}>Continue to Recommendations</Link>
        </p> : null}
        {isRecord(result) ? <dl>{Object.entries(result).map(([key, value]) => !Array.isArray(value) && !isRecord(value) ? <div key={key}><dt>{key.replaceAll("_"," ")}</dt><dd>{formatResult(value)}</dd></div> : null)}</dl> : <pre>{JSON.stringify(result, null, 2)}</pre>}
      </section> : null}
    </main>
  );
}
