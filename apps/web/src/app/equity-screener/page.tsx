import type { Metadata } from "next";
import { CompanyResearchWorkspace } from "@/features/company-research/company-research-workspace";

export const metadata: Metadata = {
  title: "Fundamental observation screener",
  description: "Filter approved, source-linked issuer financial observations.",
};

export default function EquityScreenerPage() {
  return <CompanyResearchWorkspace mode="screener" />;
}
