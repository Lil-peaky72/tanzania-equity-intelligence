import type { Metadata } from "next";
import { EquityLiquidityWorkspace } from "@/features/equity-liquidity/equity-liquidity-workspace";

export const metadata: Metadata = {
  title: "Equity liquidity diagnostics",
  description:
    "Measure observed-session equity liquidity using Amihud illiquidity, zero-trading frequency and average turnover.",
};

export default function EquityLiquidityPage() {
  return <EquityLiquidityWorkspace />;
}
