"""usage: build_fin_inputs.py <prior_ON_results(79bda945)> <native_results(95002c9a)> <profit_results(881cee67)> <sna_dir> <out_Data>"""
import sys, pandas as pd, numpy as np
P, N, F, S, O = sys.argv[1:6]
bs = pd.read_csv(P + "/Balance_Sheets.csv"); k = pd.read_csv(P + "/Kernel_ON_Annual.csv").set_index("year")
tr = pd.read_csv(F + "/Latest_JOINT_Transactions.csv"); cs = pd.read_csv(F + "/Corporate_Sectors.csv"); sl = pd.read_csv(N + "/Sector_Ledger.csv")
def stk(sec, ins, col): return bs[(bs.sector == sec) & (bs.instrument == ins)].set_index("year")[col]
Y = list(range(2026, 2056))
d = pd.DataFrame(index=Y)
d["loans_fin_asset"] = stk("FIN", "LOAN", "close_asset"); d["loans_hh"] = stk("HH", "LOAN", "close_liability"); d["loans_nfc"] = stk("NFC", "LOAN", "close_liability")
d["loans_other_borrowers"] = d.loans_fin_asset - d.loans_hh - d.loans_nfc
d["bonds_fin"] = stk("FIN", "BOND", "close_asset"); d["deposits_fin"] = stk("FIN", "DEP", "close_liability"); d["fund_fin"] = stk("FIN", "FUND", "close_liability"); d["other_fin_asset"] = stk("FIN", "OTHER", "close_asset")
d["loans_fin_open"] = stk("FIN", "LOAN", "open_asset"); d["deposits_fin_open"] = stk("FIN", "DEP", "open_liability"); d["bonds_fin_open"] = stk("FIN", "BOND", "open_asset")
d["bonds_gov_liab"] = stk("GOV", "BOND", "close_liability")
dep_cp = bs[(bs.instrument == "DEP") & (bs.sector != "FIN")].groupby("year").close_asset.sum(); d["deposits_counterparty_sum"] = dep_cp
for c in ("F_unfunded", "F_exp_wanted", "HH_repay", "HH_disposable", "HH_cash_resource", "HH_borrow_plan", "F_borrow_plan", "real_gdp", "gdp_nominal"): d[c] = k[c]
j = cs[(cs.case == "JOINT")]
for sec in ("FIN", "NFC"):
    x = j[j.sector == sec].set_index("year")
    for c in ("os_net", "cfc", "entrepreneurial_profit", "tax_accrued", "tax_current_paid", "dividend_declared", "explicit_dividend_paid", "retention_accrual", "after_tax_profit", "property_cash_received", "property_cash_paid", "capex", "noncash_in", "noncash_out"):
        d[f"{sec}_{c}"] = x[c]
l = sl[(sl.case == "JOINT") & (sl.sector == "FIN")].set_index("year")
for c in ("accrual_net", "cash_net", "AR", "AP", "NW", "closure_memo_net"): d["FINL_" + c] = l[c]
t = tr[tr.payer.eq("FIN") | tr.payee.eq("FIN")]
def f(p, q, it): return t[(t.payer.isin(p)) & (t.payee.isin(q)) & (t.item == it)].groupby("year").amount_nominal_trn.sum()
d["direct_loan_interest_hh"] = f(["HH"], ["FIN"], "direct_loan_interest"); d["direct_loan_interest_nfc"] = f(["NFC"], ["FIN"], "direct_loan_interest")
d["direct_deposit_interest_hh"] = f(["FIN"], ["HH"], "direct_deposit_interest"); d["direct_deposit_interest_nfc"] = f(["FIN"], ["NFC"], "direct_deposit_interest")
d["gross_os_fin_fisim_like"] = f(["NFC"], ["FIN"], "gross_os_fin"); d["fin_property_paid_clr"] = f(["FIN"], ["CLR"], "property_income_paid"); d["fin_property_received_clr"] = f(["CLR"], ["FIN"], "property_income_received")
d["gg_interest_to_fin"] = f(["GOV", "SS"], ["FIN"], "gg_interest_paid"); d["gg_interest_from_fin"] = f(["FIN"], ["GOV", "SS"], "gg_interest_received")
d["hh_property_received_clr"] = tr[(tr.payee == "HH") & (tr.item == "property_income_received")].groupby("year").amount_nominal_trn.sum()
d.fillna({c: 0.0 for c in d.columns if c.startswith("direct_")}, inplace=True)
d.to_csv(O + "/FIN_Annual_Inputs.csv", index_label="year")
# BOJ heterogeneity (2026/1Q stocks, 100m JPY -> trn)
b = pd.read_csv(S + "/sjlong.csv"); b = b[(b.period == "2026/1Q") & (b.account_kind == "STOCK")]
secs = {"BANK_預金取扱機関": "12 預金取扱機関<12>の金融資産・負債残高", "BOJ_中央銀行": "11 中央銀行<11>の金融資産・負債残高", "INS_PEN_保険年金": "14 保険・年金基金<14>の金融資産・負債残高",
        "OTHER_INT_その他金融仲介": "17 その他金融仲介機関<15>の金融資産・負債残高", "FUND_証券投資信託": "13 証券投資信託<13>の金融資産・負債残高", "FIN_ALL_金融機関計": "2 金融機関<1>の金融資産・負債残高"}
rows = []
for kk, s in secs.items():
    for r in b[b.sector == s].itertuples(): rows.append(dict(subsector=kk, item=r.item, cell=r.cell, value_trn=r.value / 1e4, source="sjlong 2026/1Q 残高 (億円→兆円)"))
pd.DataFrame(rows).to_csv(O + "/BOJ_Heterogeneity_2026Q1.csv", index=False)
# SNA FIN income FY2024 (i3) and HH receipts of other investment income (i5)
def cells(fn, sheet_has, cl):
    z = pd.read_csv(f"{S}/{fn}"); z = z[(z.period == 2024) & (z.period_basis == "FY") & z.sheet.str.contains(sheet_has)]
    return {c: float(z[z.cell == c].value.iloc[0]) / 1000.0 for c in cl}
i3 = cells("2024i3_jp.csv", "（１）", ["AF8", "AF9", "AF10", "AF11", "AF12", "AF13", "AF14", "AF15", "AF16", "AF17", "AF18", "AF25", "AF26", "AF28", "AF29", "AF30", "AF33", "AF34", "AF35", "AF36", "AF40", "AF41"])
i5 = cells("2024i5_jp.csv", "（１）", ["AF34", "AF35", "AF36", "AF37", "AF38", "AF39", "AF40", "AF41"])
nm3 = {"AF8": "prop_paid_total", "AF9": "interest_paid", "AF10": "distributed_income_paid", "AF11": "dividends_paid", "AF12": "quasi_withdrawals_paid", "AF13": "fdi_reinvested_paid", "AF14": "other_investment_income_paid", "AF15": "invest_inc_policyholders", "AF16": "invest_inc_pension", "AF17": "invest_inc_fund_investors", "AF18": "rent_paid",
       "AF25": "os_net", "AF26": "os_gross", "AF28": "prop_received_total", "AF29": "interest_received", "AF30": "distributed_income_received", "AF33": "fdi_reinvested_received", "AF34": "other_investment_income_received", "AF35": "policyholder_inc_received", "AF36": "fund_inc_received", "AF40": "interest_paid_before_FISIM", "AF41": "interest_received_before_FISIM"}
nm5 = {"AF34": "hh_prop_received_total", "AF35": "hh_interest_received", "AF36": "hh_dividends_received", "AF37": "hh_other_investment_income", "AF38": "hh_policyholders", "AF39": "hh_pension", "AF40": "hh_fund_investors", "AF41": "hh_rent"}
rows = [dict(source="2024i3_jp FIN FY2024", item=nm3[c], cell=c, value_trn=v) for c, v in i3.items()] + [dict(source="2024i5_jp HH FY2024", item=nm5[c], cell=c, value_trn=v) for c, v in i5.items()]
pd.DataFrame(rows).to_csv(O + "/SNA_FIN_Income_FY2024.csv", index=False)
print(d[["loans_fin_asset", "loans_hh", "loans_nfc", "loans_other_borrowers", "bonds_fin", "deposits_fin", "F_unfunded", "FIN_retention_accrual", "FINL_cash_net", "FINL_AR"]].round(2).iloc[[0, 1, 14, 29]].to_string())
