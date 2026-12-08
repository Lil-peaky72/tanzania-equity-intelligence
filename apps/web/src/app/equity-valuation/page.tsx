import type { Metadata } from "next";
import { EquityValuationWorkspace } from "@/features/equity-valuation/equity-valuation-workspace";

export const metadata: Metadata = {
  title: "Equity valuation workspace",
  description:
    "Run a reproducible FCFF discounted cash flow valuation with transparent assumptions and provenance.",
};

export default function EquityValuationPage() {
  return <EquityValuationWorkspace />;
}
