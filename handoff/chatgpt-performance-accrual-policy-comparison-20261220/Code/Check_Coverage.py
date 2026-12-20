"""Measure rollout coverage using the committed native tables."""
import sys
from pathlib import Path

import pandas as pd


run, output = map(Path,sys.argv[1:])
ledger = pd.read_csv(run/"ledger.csv").query("year > 2026")
invoices = pd.read_csv(run/"Trade_Invoices.csv")
raw = pd.read_csv(run/"Transactions.csv").query("year > 2026")
tax = pd.read_csv(run/"Tax_Sources.csv")
cb = pd.read_csv(run/"BOJ_Annual.csv")
views = []
for source, basis in {
    "consumption_tax": "HH market consumption at fixed point",
    "corporate_tax": "NFC+FIN entrepreneurial profit with 2026 effective rate",
    "income_tax": "Household resource fixed point",
    "other_production_tax": "Fixed SQ other-tax total indexed to prices",
    "household_contribution": "Existing wage-bill and sector splits",
    "employer_contribution": "Existing wage-bill and sector splits",
    "imputed_contribution_unclassified_payer": "Existing imputed noncash source",
    "production_subsidies": "Existing nominal GDP modeled ratio",
}.items():
    flows=tax.loc[tax.source.eq(source)]
    views.append(dict(source=source,basis=basis,year_count=flows.year.nunique(),
                      accrued=flows.accrued.sum(),cash=flows.cash.sum(),noncash=flows.noncash.sum(),
                      unpaid=flows.unpaid.sum(),old_cash=flows.old_cash.sum()))
views.append(dict(source="BOJ separate statutory account",basis="Existing J2 pretax income and loss carry",
                  year_count=cb.year.nunique(),accrued=cb.tax_accrued.sum(),cash=cb.tax_paid.sum(),
                  unpaid=cb.tax_unpaid_close.iloc[-1]))
pd.DataFrame(views).to_csv(output/"Tax_Source_Coverage.csv",index=False)
gaps = []
for name, frame, item in (
    ("ROW export production in residual envelope",ledger,"exports"),
    ("Export input imports in residual envelope",ledger,"import_content_of_exports"),
    ("Own-account NFC capital in residual envelope",
     raw[raw.payer.eq("NFC")&raw.payee.eq("NFC")],"capex_purchase"),
):
    rows=frame.loc[frame.item.eq(item)]
    money=rows.accrued if "accrued" in rows else rows.amount_nominal_trn
    covered=invoices[invoices.item.eq(item)]
    if name.startswith("Own-account"):
        covered=covered[covered.payer.eq("NFC")&covered.payee.eq("NFC")]
    gaps.append(dict(item=name,annual_years=rows.year.nunique(),source_rows=len(rows),
                     source_size=money.sum(),allocated_invoice_rows=len(covered)))
pd.DataFrame(gaps).to_csv(output/"Supply_Coverage.csv",index=False)
