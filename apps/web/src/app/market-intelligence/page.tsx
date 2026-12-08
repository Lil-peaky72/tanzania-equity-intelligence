import type { Metadata } from "next";
import { MarketIntelligenceWorkspace } from "@/features/market-intelligence/market-intelligence-workspace";

export const metadata: Metadata = {
  title: "Market intelligence",
  description:
    "DSE market-data ingestion, source rights, provenance and validation controls for Tanzanian capital-market research.",
};

export default function MarketIntelligencePage() {
  return <MarketIntelligenceWorkspace />;
}
