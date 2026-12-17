import type { Metadata } from "next";
import { redirect } from "next/navigation";

export const metadata: Metadata = {
  title: "Equity valuation workspace",
  description:
    "Run a reproducible FCFF discounted cash flow valuation with transparent assumptions and provenance.",
};

export default function EquityValuationPage() {
  redirect("/valuation-studio?method=dcf");
}
