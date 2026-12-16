import { expect, test } from "@playwright/test";

const RETURNS_XLSX = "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";

test("financial metrics imports a CSV with numbered preview rows", async ({ page }) => {
  await page.goto("/financial-metrics");
  const inputTable = page.getByLabel("Aligned return input rows");
  await expect(inputTable.getByRole("columnheader", { name: "S/N" })).toBeVisible();
  await expect(inputTable.getByRole("rowheader", { name: "1" })).toBeVisible();
  await inputTable.getByLabel("Asset / portfolio return (%) row 1").fill("2.1");
  await inputTable.getByLabel("Benchmark return (%) row 1").fill("1.5");
  await expect(inputTable.getByRole("rowheader", { name: "2" })).toBeVisible();
  await inputTable.getByLabel("Asset / portfolio return (%) row 2").fill("-1.4");
  await inputTable.getByLabel("Benchmark return (%) row 2").fill("-0.9");
  await inputTable.getByLabel("Asset / portfolio return (%) row 3").fill("3.2");
  await inputTable.getByLabel("Benchmark return (%) row 3").fill("2.1");
  await page.getByRole("button", { name: "Calculate metrics" }).click();
  await expect(page.locator(".fm-summary strong").first()).toHaveText("3");

  await page.locator('input[type="file"]').setInputFiles({
    name: "returns.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "asset_return,benchmark_return\n2.1,1.5\n-1.4,-0.9\n3.2,2.1",
    ),
  });

  const preview = page.locator(".tei-spreadsheet-preview");
  await expect(preview.getByRole("cell", { name: "1", exact: true })).toBeVisible();
  await expect(preview.getByRole("cell", { name: "2", exact: true })).toBeVisible();
  await expect(preview.getByRole("cell", { name: "3", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Use 3 rows" }).click();

  await expect(inputTable.getByRole("columnheader", { name: "S/N" })).toBeVisible();
  await expect(inputTable.getByLabel("Asset / portfolio return (%) row 3")).toHaveValue("3.2");
  await expect(inputTable.getByLabel("Benchmark return (%) row 3")).toHaveValue("2.1");
});

test("financial metrics reads an XLSX workbook in the browser", async ({ page }) => {
  await page.goto("/financial-metrics");
  await page.locator('input[type="file"]').setInputFiles({
    name: "returns.xlsx",
    mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    buffer: Buffer.from(RETURNS_XLSX, "base64"),
  });

  const preview = page.locator(".tei-spreadsheet-preview");
  await expect(preview.getByRole("columnheader", { name: "asset return", exact: true })).toBeVisible();
  await expect(preview.getByRole("cell", { name: "3.2", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Use 3 rows" }).click();
  await expect(page.getByLabel(/Asset \/ portfolio returns/)).toHaveValue("2.1\n-1.4\n3.2");
});

test("company research links to issuer report upload", async ({ page }) => {
  await page.goto("/company-research");
  await expect(page.getByRole("link", { name: "Upload a company report" }))
    .toHaveAttribute("href", "/issuer-reports");
});

test("cost of capital imports named assumptions", async ({ page }) => {
  await page.goto("/cost-of-capital");
  await page.locator('input[type="file"]').setInputFiles({
    name: "assumptions.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("parameter,value\nrisk_free_rate,12\nbeta,1.1"),
  });
  await page.getByRole("button", { name: "Use 2 rows" }).click();
  await expect(page.getByRole("spinbutton", { name: /Risk-free rate/ })).toHaveValue("12");
  await expect(page.getByRole("spinbutton", { name: /Levered equity beta/ })).toHaveValue("1.1");
});

test("equity valuation imports forecast cash flows", async ({ page }) => {
  await page.goto("/equity-valuation");
  const inputTable = page.getByLabel("Forecast cash-flow input rows");
  await expect(inputTable.getByRole("columnheader", { name: "S/N" })).toBeVisible();
  await expect(inputTable.getByRole("rowheader", { name: "1" })).toBeVisible();

  await page.locator('input[type="file"]').setInputFiles({
    name: "forecast.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("fcff\n1200\n1300"),
  });
  await page.getByRole("button", { name: "Use 2 rows" }).click();
  await expect(inputTable.getByLabel("FCFF row 2")).toHaveValue("1300");
  await expect(inputTable.getByRole("rowheader", { name: "2" })).toBeVisible();
});

test("equity liquidity imports exchange observations", async ({ page }) => {
  await page.goto("/equity-liquidity");
  await page.locator('input[type="file"]').setInputFiles({
    name: "sessions.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("date,return,traded_value,volume\n2026-01-02,0.01,1000,25"),
  });
  await page.getByRole("button", { name: "Use 1 rows" }).click();
  await expect(page.getByLabel("Session date row 1")).toHaveValue("2026-01-02");
  await expect(page.getByLabel("Simple return row 1")).toHaveValue("0.01");
});

test("portfolio returns imports dated cash flows", async ({ page }) => {
  await page.goto("/portfolio-returns");
  await page.locator('input[type="file"]').setInputFiles({
    name: "cash-flows.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("date,amount\n2026-01-02,-1000\n2027-01-02,1200"),
  });
  await page.getByRole("button", { name: "Use 2 rows" }).click();
  await expect(page.locator(".returns-flow-row input[type='date']").nth(0))
    .toHaveValue("2026-01-02");
  await expect(page.getByLabel("Amount").nth(1)).toHaveValue("1200");
});

test("fixed income imports explicit dated payments", async ({ page }) => {
  await page.goto("/fixed-income");
  await page.locator('input[type="file"]').setInputFiles({
    name: "payments.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("payment_date,amount\n2027-01-02,100\n2028-01-02,1100"),
  });
  await page.getByRole("button", { name: "Use 2 rows" }).click();
  await expect(page.getByLabel("Payment date").nth(0)).toHaveValue("2027-01-02");
  await expect(page.getByLabel("Amount").nth(1)).toHaveValue("1100");
});

test("portfolio risk imports weights and aligned returns", async ({ page }) => {
  await page.goto("/portfolio-risk");
  await page.locator('input[type="file"]').setInputFiles({
    name: "portfolio.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "asset_id,weight,return_1,return_2,return_3\nCRDB,0.6,0.01,0.02,0.03\nNMB,0.4,-0.01,0.03,0.04",
    ),
  });
  await page.getByRole("button", { name: "Use 2 rows" }).click();
  await expect(page.getByLabel("Portfolio weights")).toHaveValue("0.6, 0.4");
  const returnTable = page.getByLabel("Asset return observations");
  await expect(returnTable.getByLabel("Return 1 row 1")).toHaveValue("0.01");
  await expect(returnTable.getByLabel("Return 3 row 2")).toHaveValue("0.04");
  await expect(page.getByLabel("Portfolio asset input rows").getByRole("rowheader", { name: "2" })).toBeVisible();
  await expect(page.getByLabel("Portfolio asset input rows").getByRole("columnheader", { name: "S/N" })).toBeVisible();
});

test("tabular inputs accept Excel paste and Enter advances cells", async ({ page }) => {
  await page.goto("/portfolio-returns");
  const table = page.getByLabel("Dated investor cash-flow inputs");
  await expect(table.getByRole("columnheader", { name: "S/N" })).toBeVisible();
  const date = table.getByLabel("Date row 1");
  await date.fill("2024-01-02");
  await date.press("Enter");
  await expect(table.getByLabel("Amount row 1")).toBeFocused();

  const clipboard = await page.evaluateHandle(() => {
    const data = new DataTransfer();
    data.setData("text/plain", "2024-01-02\t-1000\n2025-01-02\t1200");
    return data;
  });
  await table.getByLabel("Date row 1").evaluate((input, data) => {
    input.dispatchEvent(new ClipboardEvent("paste", {
      bubbles: true,
      clipboardData: data as DataTransfer,
    }));
  }, clipboard);
  await expect(table.getByLabel("Amount row 1")).toHaveValue("-1000");
  await expect(table.getByLabel("Date row 2")).toHaveValue("2025-01-02");
  await expect(table.getByLabel("Amount row 2")).toHaveValue("1200");
});

test("portfolio risk observations accept pasted variable-width Excel ranges", async ({ page }) => {
  await page.goto("/portfolio-risk");
  const table = page.getByLabel("Asset return observations");
  await expect(table.getByRole("columnheader", { name: "S/N" })).toBeVisible();
  const clipboard = await page.evaluateHandle(() => {
    const data = new DataTransfer();
    data.setData("text/plain", "0.01\t0.02\t0.03\t0.04\t0.05\n-0.01\t0.03\t0.04\t0.01\t0.02");
    return data;
  });
  await table.getByLabel("Return 1 row 1").evaluate((input, data) => {
    input.dispatchEvent(new ClipboardEvent("paste", {
      bubbles: true,
      clipboardData: data as DataTransfer,
    }));
  }, clipboard);
  await expect(table.getByLabel("Return 5 row 1")).toHaveValue("0.05");
  await expect(table.getByLabel("Return 5 row 2")).toHaveValue("0.02");
});

test("multi-row calculators expose sample data for testing", async ({ page }) => {
  await page.goto("/portfolio-returns");
  await page.getByRole("button", { name: "Load sample data" }).click();
  await expect(page.getByLabel("Amount row 2")).toHaveValue("1200000");

  await page.goto("/fixed-income");
  await page.getByRole("button", { name: "Load sample data" }).click();
  await expect(page.getByLabel("Amount row 2")).toHaveValue("1050");

  await page.goto("/equity-valuation");
  await page.getByRole("button", { name: "Load sample data" }).click();
  await expect(page.getByLabel("FCFF row 3")).toHaveValue("15000000000");

  await page.goto("/academic-research");
  await page.getByRole("button", { name: "Load sample observations" }).click();
  await expect(page.getByLabel("Descriptive observation inputs").getByLabel("Dependent variable (Y) row 5"))
    .toHaveValue("0.09");
});
