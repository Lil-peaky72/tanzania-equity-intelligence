import type { Metadata } from "next";
import { ThesisLedgerWorkspace } from "@/features/thesis-ledger/thesis-ledger-workspace";

export const metadata: Metadata = {
  title: "Investment Thesis & Prediction Ledger",
  description:
    "Auditable investment theses, evidence, predictions and decision history for Tanzanian-listed companies.",
};

export default function ThesisLedgerPage() {
  return <ThesisLedgerWorkspace />;
}
