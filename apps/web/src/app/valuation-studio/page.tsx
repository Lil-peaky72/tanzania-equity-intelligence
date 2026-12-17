import { Suspense } from "react";
import { ValuationStudioWorkspace } from "@/features/valuation-studio/valuation-studio-workspace";

export default function ValuationStudioPage() {
  return (
    <Suspense fallback={<main className="valuation-studio"><p>Loading Valuation Studio…</p></main>}>
      <ValuationStudioWorkspace />
    </Suspense>
  );
}
