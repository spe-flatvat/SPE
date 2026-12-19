"""usage: python3 -I -B finalize.py <Data> <Results> <work_results_dir> <native_results_dir>"""
import sys, pandas as pd, numpy as np
D, O, R, N = sys.argv[1:5]
inp = pd.read_csv(D + "/Fixed_Annual_Corporate_Inputs.csv").set_index("year")
ra = pd.read_csv(O + "/SNA_FY2024_Ratios.csv").set_index("item").value
b = pd.read_csv(O + "/Scenarios_Annual.csv"); b = b[b.case == "B0_existing"].set_index("year")
gdp_sna = 642.4147
# level comparison model(2027) vs SNA FY2024 (ratio to GDP)
lv = []
def add(n, m, s, note=""): lv.append(dict(item=n, model_2027_over_gdp=m, sna_fy2024_over_gdp=s, ratio_model_to_sna=(m / s if s else np.nan), note=note))
y = 2027; g = inp.gdp_nominal[y]
add("net operating surplus (NFC+FIN)", inp.os_net[y] / g, ra.os_net_trn / gdp_sna, "model net of cfc_model; SNA net OS FY2024")
add("corporate tax (model fiscal frame) vs all current income/wealth taxes", inp.tax_existing[y] / g, ra.tax_all_current_trn / gdp_sna, "scope of model 6.198% not stated in source; SNA broad scope is closest")
add("corporate tax vs income taxes only", inp.tax_existing[y] / g, ra.tax_income_trn / gdp_sna)
add("dividends paid (bridge, SNA composition share)", inp.div_existing[y] / g, ra.dividends_trn / gdp_sna, "model aggregate property paid x SNA dividend share")
add("net saving (accrual retention, bridge)", b.retention_accrual[y] / g, ra.saving_net_trn / gdp_sna, "model retention excludes the unattributed residual")
add("entrepreneurial income", b.entrepreneurial_profit[y] / g, ra.entrepreneurial_income_trn / gdp_sna)
pd.DataFrame(lv).to_csv(O + "/Model_vs_SNA_Levels_2027.csv", index=False)
# asymmetry: Work cap (OS - all-firm corporate tax) vs bridge after-tax profit
c = pd.DataFrame(index=range(2027, 2056))
c["work_cap_os_minus_tax"] = inp.os_net - inp.tax_existing; c["bridge_after_tax_profit"] = b.after_tax_profit; c["bridge_retention_accrual"] = b.retention_accrual
c["bridge_minus_work_cap"] = c.bridge_after_tax_profit - c.work_cap_os_minus_tax; c["net_property_plus_div_addback"] = inp.prop_rec - inp.prop_paid_nondiv
c["work_cap_binding_zero_inward"] = c.work_cap_os_minus_tax <= 0
c["foreign_direct_ownership_share_BOJ_2026Q1"] = 35.91 / (1734.2 + 395.0)
c.to_csv(O + "/Domestic_Foreign_Profit_Asymmetry.csv", index_label="year")
# combined ON vs prior ON at sector level (Work 95002c9a Sector_Ledger)
s = pd.read_csv(N + "/Sector_Ledger.csv"); s = s[s.sector.isin(["NFC", "FIN"])]
p = s.pivot_table(index=["year", "sector"], columns="case", values=["accrual_net", "cash_net", "AP", "AR", "noncash_removed"])
rows = []
for (yy, sec), r in p.iterrows():
    for cs in ("CAP", "HOLDER", "JOINT", "LOW"):
        rows.append(dict(year=yy, sector=sec, case=cs, d_accrual_net=r[("accrual_net", cs)] - r[("accrual_net", "WORK")], d_cash_net=r[("cash_net", cs)] - r[("cash_net", "WORK")],
                         d_AP=r[("AP", cs)] - r[("AP", "WORK")], d_AR=r[("AR", cs)] - r[("AR", "WORK")], noncash_removed=r[("noncash_removed", cs)]))
pd.DataFrame(rows).to_csv(O + "/Combined_vs_Prior_Sector_Delta.csv", index=False)
# SNA relationship table for the report
fs = pd.read_csv(D + "/SNA_FY2024_Corporate.csv").pivot(index="item", columns="sector", values="value_trn"); fs["NFC+FIN"] = fs.NFC + fs.FIN; fs.to_csv(O + "/SNA_FY2024_Relationships.csv", index_label="item")
w = pd.read_csv(O + "/OS_Tax_Divergence_Decomposition.csv").set_index("year")
print(pd.DataFrame(lv).round(4).to_string()); print(c.round(2).iloc[[0, 20, 24, 25, 28]].to_string())
print(w[["gdp", "comp", "cfc", "os_total", "os_corp", "net_prod_tax_resid", "cfc_over_gdp", "K_over_realGDP", "dep_rate_implied", "tax_over_gdp", "tax_over_os_corp"]].round(3).iloc[[0, 1, 10, 20, 29]].to_string())
print(pd.read_csv(O + "/Combined_vs_Prior_Sector_Delta.csv").query("year==2055 and case=='JOINT'").round(3).to_string())
