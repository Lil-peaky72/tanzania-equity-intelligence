import type { Metadata } from "next";
import { FinancialMetricsCalculator } from "@/features/financial-metrics/financial-metrics-calculator";

export const metadata: Metadata = {
  title: "Financial metrics calculator",
  description: "Calculate beta, Jensen's alpha, CAPM, Sharpe, Treynor, Sortino and information ratios from aligned return observations.",
};

export default function FinancialMetricsPage() {
  return <FinancialMetricsCalculator />;
}
