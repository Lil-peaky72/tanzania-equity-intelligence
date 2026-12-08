import type { Metadata } from "next";
import { FixedIncomeWorkspace } from "@/features/fixed-income/fixed-income-workspace";

export const metadata: Metadata = {
  title: "Fixed income workspace",
  description:
    "Price explicit bond cash flows, solve yield to maturity, calculate duration and convexity, and analyse credit-spread sensitivity.",
};

export default function FixedIncomePage() {
  return <FixedIncomeWorkspace />;
}
