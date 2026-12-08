import type { StressScenario } from "./types";

export interface PortfolioHolding {
  id: string;
  name: string;
  symbol: string;
  sector: string;
  assetClass: "equity" | "fixed income" | "cash";
  weight: number;
  marketValueTzs: number;
  riskContributionPercent: number;
}

export const DEMO_PORTFOLIO = {
  name: "Research portfolio · sample",
  currency: "TZS",
  marketValueTzs: 25_400_000,
  investedCapitalTzs: 23_800_000,
  totalReturnPercent: 6.7,
  dailyReturnPercent: 0.26,
  annualisedVolatilityPercent: 18.2,
  maximumDrawdownPercent: -8.6,
  sharpeRatio: 0.79,
  beta: null,
  holdingCount: 6,
  topThreeConcentrationPercent: 59,
  averagePairwiseCorrelation: 0.38,
  drawdownPeak: "Sep 2025",
  drawdownTrough: "Dec 2025",
  recovery: "Not recovered in the sample period",
  sampleNotice:
    "All holdings, prices, return series and risk statistics on this page are fictional interface examples, not DSE observations.",
} as const;

export const HOLDINGS: readonly PortfolioHolding[] = [
  {
    id: "mamba-bank",
    name: "Mamba Bank (DEMO)",
    symbol: "MBK · DEMO",
    sector: "Financials",
    assetClass: "equity",
    weight: 0.24,
    marketValueTzs: 6_096_000,
    riskContributionPercent: 27,
  },
  {
    id: "serengeti-consumer",
    name: "Serengeti Consumer (DEMO)",
    symbol: "SGC · DEMO",
    sector: "Consumer staples",
    assetClass: "equity",
    weight: 0.19,
    marketValueTzs: 4_826_000,
    riskContributionPercent: 23,
  },
  {
    id: "ujamaa-cement",
    name: "Ujamaa Cement (DEMO)",
    symbol: "UJC · DEMO",
    sector: "Materials",
    assetClass: "equity",
    weight: 0.16,
    marketValueTzs: 4_064_000,
    riskContributionPercent: 20,
  },
  {
    id: "kipepeo-telecom",
    name: "Kipepeo Telecom (DEMO)",
    symbol: "KPT · DEMO",
    sector: "Communication",
    assetClass: "equity",
    weight: 0.14,
    marketValueTzs: 3_556_000,
    riskContributionPercent: 16,
  },
  {
    id: "government-bond",
    name: "Government bond (DEMO)",
    symbol: "TZGB · DEMO",
    sector: "Fixed income",
    assetClass: "fixed income",
    weight: 0.17,
    marketValueTzs: 4_318_000,
    riskContributionPercent: 11,
  },
  {
    id: "cash",
    name: "Cash (DEMO)",
    symbol: "TZS · DEMO",
    sector: "Cash",
    assetClass: "cash",
    weight: 0.1,
    marketValueTzs: 2_540_000,
    riskContributionPercent: 3,
  },
];

export const SECTOR_EXPOSURES = [
  { sector: "Financials", weightPercent: 24, color: "#177c71" },
  { sector: "Consumer staples", weightPercent: 19, color: "#42988a" },
  { sector: "Materials", weightPercent: 16, color: "#78b4a5" },
  { sector: "Communication", weightPercent: 14, color: "#b19a6b" },
  { sector: "Fixed income", weightPercent: 17, color: "#7285a1" },
  { sector: "Cash", weightPercent: 10, color: "#b5c2c0" },
] as const;

export const CORRELATION_MATRIX = [
  [1, 0.42, 0.36, 0.29, -0.08, 0.02],
  [0.42, 1, 0.31, 0.26, -0.04, 0.01],
  [0.36, 0.31, 1, 0.33, -0.11, 0.03],
  [0.29, 0.26, 0.33, 1, 0.05, -0.02],
  [-0.08, -0.04, -0.11, 0.05, 1, 0.12],
  [0.02, 0.01, 0.03, -0.02, 0.12, 1],
] as const;

export const PERFORMANCE_SERIES = [
  { date: "2025-02", value: 100, drawdown: 0 },
  { date: "2025-03", value: 102, drawdown: 0 },
  { date: "2025-04", value: 104, drawdown: 0 },
  { date: "2025-05", value: 101, drawdown: -2.88 },
  { date: "2025-06", value: 103, drawdown: -0.96 },
  { date: "2025-07", value: 106, drawdown: 0 },
  { date: "2025-08", value: 108, drawdown: 0 },
  { date: "2025-09", value: 109, drawdown: 0 },
  { date: "2025-10", value: 105, drawdown: -3.67 },
  { date: "2025-11", value: 102, drawdown: -6.42 },
  { date: "2025-12", value: 99.626, drawdown: -8.6 },
  { date: "2026-01", value: 102, drawdown: -6.42 },
  { date: "2026-02", value: 104, drawdown: -4.59 },
  { date: "2026-03", value: 106.7, drawdown: -2.11 },
] as const;

const noShock = Object.fromEntries(HOLDINGS.map((holding) => [holding.id, "0"]));

export const SCENARIO_PRESETS: readonly StressScenario[] = [
  {
    id: "broad-equity-selloff",
    name: "Broad equity sell-off",
    kind: "market_decline",
    assumption:
      "Hypothetical broad risk-off move. Direct asset shocks below are illustrative inputs, not a reconstruction of a historical crisis.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "-20",
      "serengeti-consumer": "-20",
      "ujamaa-cement": "-20",
      "kipepeo-telecom": "-20",
      "government-bond": "-3",
    },
  },
  {
    id: "rates-higher",
    name: "Interest rates rise",
    kind: "rates_up",
    assumption:
      "Illustrative parallel yield increase of 200 basis points. Enter security-level price impacts; no duration or rate sensitivity is inferred.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "-3",
      "serengeti-consumer": "-2",
      "ujamaa-cement": "-4",
      "kipepeo-telecom": "-3",
      "government-bond": "-8",
    },
  },
  {
    id: "rates-lower",
    name: "Interest rates fall",
    kind: "rates_down",
    assumption:
      "Illustrative parallel yield decrease of 150 basis points. Enter security-level price impacts; no duration or rate sensitivity is inferred.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "3",
      "serengeti-consumer": "2",
      "ujamaa-cement": "3",
      "kipepeo-telecom": "2",
      "government-bond": "6",
    },
  },
  {
    id: "inflation-shock",
    name: "Inflation shock",
    kind: "inflation",
    assumption:
      "Hypothetical inflation surprise of 3 percentage points. Impacts shown are editable assumptions, not estimated sensitivities.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "-5",
      "serengeti-consumer": "-9",
      "ujamaa-cement": "-6",
      "kipepeo-telecom": "-3",
      "government-bond": "-4",
    },
  },
  {
    id: "currency-depreciation",
    name: "TZS depreciation",
    kind: "currency",
    assumption:
      "Hypothetical 15% TZS depreciation. No foreign-currency revenues, liabilities or translation exposures are assumed.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "-4",
      "serengeti-consumer": "-7",
      "ujamaa-cement": "-10",
      "kipepeo-telecom": "-5",
      "government-bond": "-2",
    },
  },
  {
    id: "materials-sector-shock",
    name: "Materials sector shock",
    kind: "sector",
    assumption:
      "Hypothetical 25% price decline for the materials holding. This is a direct scenario input, not a sector beta estimate.",
    assetShockPercent: {
      ...noShock,
      "ujamaa-cement": "-25",
    },
  },
  {
    id: "single-name-shock",
    name: "Single-instrument shock",
    kind: "instrument",
    assumption:
      "Hypothetical 35% decline in one instrument. Change the selected holding's direct return shock below.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "-35",
    },
  },
  {
    id: "combined-shock",
    name: "Combined downside",
    kind: "combined",
    assumption:
      "Combined hypothetical equity, rate and currency pressures. Each holding impact is entered directly and applied once.",
    assetShockPercent: {
      ...noShock,
      "mamba-bank": "-22",
      "serengeti-consumer": "-25",
      "ujamaa-cement": "-30",
      "kipepeo-telecom": "-20",
      "government-bond": "-10",
    },
  },
];

export const DEMO_STRESS_RESULT = {
  scenarioId: "broad-equity-selloff",
  initialValueTzs: 25_400_000,
  stressedValueTzs: 21_562_060,
  absoluteChangeTzs: -3_837_940,
  impactPercent: -15.11,
  assetContributions: [
    { assetId: "mamba-bank", estimatedImpactTzs: -1_219_200 },
    { assetId: "serengeti-consumer", estimatedImpactTzs: -965_200 },
    { assetId: "ujamaa-cement", estimatedImpactTzs: -812_800 },
    { assetId: "kipepeo-telecom", estimatedImpactTzs: -711_200 },
    { assetId: "government-bond", estimatedImpactTzs: -129_540 },
    { assetId: "cash", estimatedImpactTzs: 0 },
  ],
  methodVersion: "illustrative sample",
  source: "demo",
} as const;
