import { describe, expect, it } from "vitest";

import { calculateAssetWeights, normalizeSavedPortfolio } from "./portfolio-studio-model";

function transaction(assetId: string) {
  return {
    id: assetId,
    portfolio: "Main portfolio",
    date: "2026-01-01",
    kind: "BUY",
    assetId,
    quantity: 1,
    price: 2500,
    fees: 0,
    note: "",
  };
}

describe("normalizeSavedPortfolio", () => {
  it("migrates saved instrument symbols to asset IDs", () => {
    const { assetId, ...legacyTransaction } = transaction("TBL");
    const saved = normalizeSavedPortfolio({
      transactions: [{ ...legacyTransaction, symbol: assetId }],
      prices: [{ portfolio: "Main portfolio", symbol: "TBL", price: 2500, asOf: "2026-01-01" }],
    });

    expect(saved?.transactions[0]).toMatchObject({ assetId: "TBL" });
    expect(saved?.transactions[0]).not.toHaveProperty("symbol");
    expect(saved?.prices[0]).toMatchObject({ assetId: "TBL" });
    expect(saved?.prices[0]).not.toHaveProperty("symbol");
  });

  it("keeps multiple asset IDs in the same portfolio", () => {
    const saved = normalizeSavedPortfolio({
      transactions: [transaction("TBL"), transaction("CRDB")],
      prices: [],
    });

    expect(saved?.transactions.map((transaction) => transaction.assetId)).toEqual(["TBL", "CRDB"]);
  });
});

describe("calculateAssetWeights", () => {
  it("calculates each asset's share of the fully valued portfolio", () => {
    const result = calculateAssetWeights([{ assetId: "TBL", marketValue: 750 }, { assetId: "CRDB", marketValue: 250 }]);

    expect(result.totalMarketValue).toBe(1000);
    expect(result.holdings.map((holding) => holding.weightPercent)).toEqual([75, 25]);
  });

  it("does not report misleading weights while any holding is unvalued", () => {
    const result = calculateAssetWeights([{ marketValue: 750 }, { marketValue: null }]);

    expect(result.totalMarketValue).toBeNull();
    expect(result.holdings.map((holding) => holding.weightPercent)).toEqual([null, null]);
  });
});
