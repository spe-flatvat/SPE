"""usage: finalize_fin.py <Data> <Results>"""
import sys, pandas as pd, numpy as np
D, O = sys.argv[1:3]
d = pd.read_csv(D + "/FIN_Annual_Inputs.csv").set_index("year"); A = pd.read_csv(O + "/FIN_Credit_Scenarios_Annual.csv"); f1 = A[A.case == "F1_fin_fund_link"].set_index("year")
b = pd.DataFrame(index=range(2027, 2056))
b["entrepreneurial_profit"] = d.FIN_entrepreneurial_profit; b["tax_accrued"] = d.FIN_tax_accrued; b["dividend_declared"] = d.FIN_dividend_declared; b["retention_accrual"] = d.FIN_retention_accrual
b["ledger_accrual_net"] = d.FINL_accrual_net; b["ledger_cash_net"] = d.FINL_cash_net; b["accrual_minus_cash"] = b.ledger_accrual_net - b.ledger_cash_net
b["closure_memo"] = d.FINL_closure_memo_net; b["d_receivable_AR"] = d.FINL_AR.diff(); b["d_payable_AP"] = d.FINL_AP.diff(); b["unexplained"] = b.accrual_minus_cash - b.closure_memo - b.d_receivable_AR - b.d_payable_AP
b["equity_proxy_close"] = f1.equity_close; b["reserves_close"] = f1.reserves_close; b["capital_ratio"] = f1.capital_ratio; b["liquidity_ratio"] = f1.liquidity_ratio
b["cum_ledger_cash_net"] = b.ledger_cash_net.cumsum(); b["cum_retention_accrual"] = b.retention_accrual.cumsum()
b.to_csv(O + "/FIN_Profit_Cash_Bridge.csv", index_label="year")
op = pd.read_csv(O + "/FIN_Opening_Proxies.csv").set_index("item").value
het = pd.read_csv(D + "/BOJ_Heterogeneity_2026Q1.csv")
def H(s, i): return float(het[(het.subsector.str.startswith(s)) & (het["item"].str.startswith(i))].value_trn.iloc[0])
rows = []
def add(n, m, s, note=""): rows.append(dict(ratio=n, model_2026=m, boj_2026Q1=s, note=note))
add("loans / deposits", (d.loans_hh[2026] + d.loans_nfc[2026]) / d.deposits_fin[2026], H("BANK", "C/A") / H("BANK", "A/L"), "model loans = HH+NFC only; BOJ bank loans include all borrowers")
add("securities (bonds) / deposits", d.bonds_fin[2026] / d.deposits_fin[2026], H("BANK", "D/A") / H("BANK", "A/L"), "model bonds are government debt; BOJ bank debt securities 282.5 trn")
add("reserves-type liquid assets / deposits", op["liquidity_ratio_open_reserves_over_deposits"], H("BOJ", "Ab/L") / H("BANK", "A/L"), "equal by construction: model opening reserves are scaled from BOJ (not an independent check)")
add("equity-type liabilities / assets (FIN-wide)", op["equity_proxy_ratio_FIN_equity_liab_over_assets_BOJ"], H("FIN_ALL", "Ea/L") / H("FIN_ALL", "Z/A"), "equal by construction: equity proxy uses the BOJ ratio (market value of equity issued, not regulatory capital)")
add("insurance/pension reserves share of FIN liabilities (model FUND vs BOJ INS_PEN)", d.fund_fin[2026] / (d.deposits_fin[2026] + d.fund_fin[2026]), H("INS_PEN", "Z/A") / (H("BANK", "Z/A") + H("INS_PEN", "Z/A")), "model FUND=579.3 trn equals household insurance/pension claims in BOJ (579.3)")
pd.DataFrame(rows).to_csv(O + "/FIN_Model_vs_BOJ_Ratios.csv", index=False)
print(b.round(2).iloc[[0, 1, 13, 28]].T.to_string()); print(pd.DataFrame(rows).round(3).to_string())
