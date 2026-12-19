"""usage: python3 -I -B run_analysis.py <Data dir> <Results dir> <work_results_dir>"""
import sys, json, pandas as pd, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import profit_bridge as pb
D, O, R = sys.argv[1:4]
inp = pd.read_csv(D + "/Fixed_Annual_Corporate_Inputs.csv").set_index("year")
sna = pd.read_csv(D + "/SNA_FY2024_Corporate.csv").pivot(index="item", columns="sector", values="value_trn")
k = pd.read_csv(R + "/Kernel_ON_Annual.csv").set_index("year")
S = sna.sum(axis=1)
ent_sna = S.balance_net + S["div"] + S.withdraw           # bridge-consistent entrepreneurial income (FDI reinvested earnings stay deducted)
ratios = dict(entrepreneurial_income_trn=ent_sna, tax_income_trn=S.tax_income, tax_all_current_trn=S.tax_all, dividends_trn=S["div"] + S.withdraw,
              saving_net_trn=S.saving_net, os_net_trn=S.os_net, cfc_trn=S.cfc, os_gross_trn=S.os_gross,
              tau_income=S.tax_income / ent_sna, tau_all_current=S.tax_all / ent_sna,
              payout_after_income_tax=(S["div"] + S.withdraw) / (ent_sna - S.tax_income), payout_after_all_tax=(S["div"] + S.withdraw) / (ent_sna - S.tax_all),
              retention_rate_after_income_tax=1 - (S["div"] + S.withdraw) / (ent_sna - S.tax_income),
              tax_all_over_gdp_FY2024=S.tax_all / 642.4147, tax_income_over_gdp_FY2024=S.tax_income / 642.4147, os_net_over_gdp=S.os_net / 642.4147)
pd.Series(ratios).to_csv(O + "/SNA_FY2024_Ratios.csv", header=["value"], index_label="item")
# SNA identity: saving = balance - taxes + net other transfers (checked on the cells)
chk = []
for s, nm in (("NFC", "非金融法人"), ("FIN", "金融機関")):
    chk.append(dict(sector=s, entrepreneurial=sna.loc["balance_net", s] + sna.loc["div", s] + sna.loc["withdraw", s],
                    balance_net=sna.loc["balance_net", s], tax_all=sna.loc["tax_all", s], saving_net=sna.loc["saving_net", s]))
pd.DataFrame(chk).to_csv(O + "/SNA_FY2024_Sector_Check.csv", index=False)
# --- OS decline decomposition (2027 -> year) ---
dec = pd.DataFrame(index=range(2026, 2056))
dec["gdp"] = k.gdp_nominal; dec["comp"] = k.comp_total; dec["cfc"] = k.cfc_model_nominal; dec["os_total"] = k.os_total
dec["os_hh"] = k.os_hh; dec["os_corp"] = k.os_nfc + k.os_fin
dec["net_prod_tax_resid"] = dec.gdp - dec.comp - dec.cfc - dec.os_total
dec.loc[2026, "net_prod_tax_resid"] = k.tprod[2026] - k.subs[2026]
dec["cfc_over_gdp"] = dec.cfc / dec.gdp; dec["comp_over_gdp"] = dec.comp / dec.gdp; dec["os_corp_over_gdp"] = dec.os_corp / dec.gdp
dec["K_over_realGDP"] = k.capital_open / k.real_gdp; dec["deflator"] = k.defl; dec["dep_rate_implied"] = (k.depreciation_real / k.capital_open).where(k.depreciation_real > 0)
dec["tax_corp"] = inp.tax_existing; dec["tax_over_gdp"] = dec.tax_corp / dec.gdp; dec["tax_over_os_corp"] = dec.tax_corp / dec.os_corp
dec["tax_over_entrepreneurial"] = np.nan
dec.to_csv(O + "/OS_Tax_Divergence_Decomposition.csv", index_label="year")
# --- scenarios ---
tau_i = ratios["tau_income"]; tau_a = ratios["tau_all_current"]; pay = ratios["payout_after_income_tax"]
CASES = {"B0_existing": {}, "B1_profit_linked_distribution": dict(dist_mode="profit_linked", payout_cap=1.0),
         "B2_tax_base_diagnostic": dict(tax_mode="diagnostic", tau=tau_i), "B3_combined": dict(dist_mode="profit_linked", payout_cap=1.0, tax_mode="diagnostic", tau=tau_i),
         "S1_payout_SNA_ratio": dict(dist_mode="profit_linked", payout_cap=pay), "S2_tax_scope_all_current": dict(tax_mode="diagnostic", tau=tau_a),
         "S3_loss_cf_assumption_on_B2": dict(tax_mode="diagnostic", tau=tau_i, lcf=True, lcf_cap=0.5)}
rows = []
for c, p in CASES.items():
    sess = pb.Session(p)
    for y in range(2027, 2056):
        x = inp.loc[y]
        xin = dict(os_net=x.os_net, prop_rec=x.prop_rec, prop_paid_nondiv=x.prop_paid_nondiv, div_existing=x.div_existing, tax_existing=x.tax_existing,
                   transfers_net=x.transfers_net, cfc_cash=x.cfc_cash, capex=x.capex, noncash_in=x.noncash_in, noncash_out=x.noncash_out, residual=x.residual)
        sess.trial(y, xin); o = sess.commit(); o.update(year=y, case=c, gdp_nominal=x.gdp_nominal, os_net=x.os_net, NL_corp_model=x.NL_corp); rows.append(o)
A = pd.DataFrame(rows); A.to_csv(O + "/Scenarios_Annual.csv", index=False)
b = A[A.case == "B0_existing"].set_index("year")
dl = []
for c in CASES:
    a = A[A.case == c].set_index("year")
    d = pd.DataFrame({"year": a.index, "case": c})
    for col in ("tax_accrued", "tax_paid", "after_tax_profit", "dividends_declared", "dividends_paid", "retention_accrual", "investable_funds", "funding_gap"):
        d["d_" + col] = (a[col] - b[col]).values
    d["fiscal_difference_fixed_input"] = d.d_tax_paid
    dl.append(d)
Dl = pd.concat(dl); Dl.to_csv(O + "/Scenarios_Delta_vs_B0.csv", index=False)
# non-additivity B3 vs B1+B2
j = Dl[Dl.case == "B3_combined"].set_index("year"); s1 = Dl[Dl.case == "B1_profit_linked_distribution"].set_index("year"); s2 = Dl[Dl.case == "B2_tax_base_diagnostic"].set_index("year")
na = pd.DataFrame({c: j["d_" + c] - s1["d_" + c] - s2["d_" + c] for c in ("tax_paid", "dividends_paid", "retention_accrual", "investable_funds")}); na.to_csv(O + "/NonAdditivity_B3.csv", index_label="year")
# summary
sm = []
for c in CASES:
    a = A[A.case == c].set_index("year"); d = Dl[Dl.case == c].set_index("year")
    sm.append(dict(case=c, cum_tax_paid_2027_2055=a.tax_paid.sum(), cum_dividends_paid=a.dividends_paid.sum(), cum_retention_accrual=a.retention_accrual.sum(), cum_investable=a.investable_funds.sum(),
                   first_year_negative_after_tax=next((y for y in a.index if a.after_tax_profit[y] < 0), None), first_year_negative_retention=next((y for y in a.index if a.retention_accrual[y] < 0), None),
                   first_year_dividend_binds=next((y for y in a.index if a.dividends_declared[y] < a.dividends_existing[y] - 1e-12), None), min_investable=a.investable_funds.min(),
                   cum_d_tax_paid=d.d_tax_paid.sum(), cum_d_dividends_paid=d.d_dividends_paid.sum(), cum_d_investable=d.d_investable_funds.sum(), end_div_payable=a.dividends_payable_close.iloc[-1], end_loss_cf=a.loss_cf_close.iloc[-1]))
pd.DataFrame(sm).to_csv(O + "/Scenarios_Summary.csv", index=False)
# model-implied ratios on bridge definition
mi = pd.DataFrame({"entrepreneurial": b.entrepreneurial_profit, "tax_existing": b.tax_existing, "tax_over_entrepreneurial": b.tax_existing / b.entrepreneurial_profit,
                   "after_tax": b.after_tax_profit, "dividends": b.dividends_existing, "payout_after_tax": b.dividends_existing / b.after_tax_profit, "retention_accrual": b.retention_accrual,
                   "retention_over_gdp": b.retention_accrual / b.gdp_nominal, "SNA_tau_income": tau_i, "SNA_tau_all": tau_a, "SNA_payout": pay})
mi.to_csv(O + "/Model_vs_SNA_Ratios.csv", index_label="year")
print(pd.DataFrame(sm).round(2).T.to_string()); print(mi.round(3).iloc[[0, 1, 10, 20, 28]].to_string()); print(json.dumps({k_: round(float(v), 4) for k_, v in ratios.items()}, ensure_ascii=False, indent=0))
