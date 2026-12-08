import type { Metadata } from "next";
import { CompanyResearchWorkspace } from "@/features/company-research/company-research-workspace";
import "@/features/company-research/company-research.css";

export const metadata: Metadata = {
  title: "Fundamental equity screener",
  description: "Screen Tanzanian issuers using approved, source-linked financial observations.",
};

export default function EquityScreenerPage() {
  return <CompanyResearchWorkspace mode="screener" />;
}
