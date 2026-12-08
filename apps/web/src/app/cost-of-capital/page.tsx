import type { Metadata } from "next";
import { CostOfCapitalCalculator } from "@/features/cost-of-capital/cost-of-capital-calculator";

export const metadata: Metadata = {
 title: "Cost of capital laboratory",
 description: "Calculate CAPM cost of equity, after-tax debt cost, WACC and levered and unlevered beta.",
};

export default function CostOfCapitalPage() {
 return <CostOfCapitalCalculator />;
}
